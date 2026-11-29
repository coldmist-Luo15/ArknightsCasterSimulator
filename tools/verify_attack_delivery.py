"""Read-only supplement: CN 78.0 event delivery/scheduling vs 2.7.91 shooter fields."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_projectile_gates import (Elf, MetadataIndex, NATIVE, ROOT, capstone, read_code, require, verified_entry,
                                     CompressionHelper, CompressionFlags, decompress_lz4ak)
from verify_egun_attack import load_bundle
from index_metadata import TYPE


def catalog_profiles():
    folder=ROOT/'runs/2026-11-17-H9-6-independent/official-assets'
    catalog_raw=(folder/'hot_update_list.json').read_bytes(); h=hashlib.sha256(catalog_raw).hexdigest()
    cat=json.loads(catalog_raw); ver=json.loads((folder/'version.json').read_bytes()); index={r['name']:r for r in cat['abInfos']}
    require(h=='fbcc848ed5900ee3e486d68e12d2ee788f37eb02f4e4af23a800afc71e163868' and ver['clientVersion']=='2.7.91' and cat['versionId']==ver['resVersion'],'Catalog identity')
    CompressionHelper.DECOMPRESSION_MAP[CompressionFlags.LZHAM]=decompress_lz4ak
    enemy=load_bundle('official-enemies-14','battle/enm_pfb_14.ab',index,ver,h)
    shots=load_bundle('official-projectiles','battle/prefabs/[uc]projectiles.ab',index,ver,h)
    rows={}
    expected={'_waitForAttackEvent':1,'_interuptIfTargetDead':0,'_ignoreIfOwnerDead':0,'_ignorePalsyInterrupt':0,
              '_selectTargetTiming':0,'_projectileDestination':0,'_allowNoTarget':0,'_damageType':1,'_useCachedAtkOnly':0,
              '_transferSource':0,'_fireCreateProjectileEvent':0,'_projectileKey':'projectile_enemy_egun','_animKey':'Attack'}
    for uid in ('enemy_1356_egun','enemy_1356_egun_2'):
        _,root=enemy.component('dyn/battle/prefabs/enemies/'+uid+'.prefab','_modes');ptr,=root['_modes'];mode=enemy.tree(ptr)
        require(mode['_attack']==mode['_combat'],'Combat override');atk=enemy.tree(mode['_attack']); actual={k:atk[k] for k in expected}
        require(actual==expected and atk['m_Enabled']==1,'Shooter profile');rows[uid]=dict(attack=mode['_attack'],fields=actual)
    key=expected['_projectileKey']; path='dyn/battle/prefabs/[uc]projectiles/'+key+'.prefab'; mid,motion=shots.component(path,'_moveType')
    pid,shot=shots.component(path,'_stopWhenSourceInvalid'); require(motion['m_Enabled'] and shot['m_Enabled'],'Disabled components')
    ms={k:motion[k] for k in ('_moveType','_speed','_delayToStart','_delayAfterReached','_onlyReachedInTime','_distance')}
    ps={k:shot[k] for k in ('_stopWhenSourceInvalid','_managedBySource','_alwaysHitTraceTargetInTheEnd','_alwaysHitTraceTargetWhenReached','_alwaysReachInTheEnd')}
    require(list(ms.values())==[1,10,0,0,0,0] and list(ps.values())==[0,0,1,0,0],'Projectile profile')
    return dict(version=ver,catalog_sha256=h,enemy_sha256=enemy.sha,shots_sha256=shots.sha,enemies=rows,
                movement_component=mid,movement=ms,projectile_component=pid,projectile=ps,
                catalog_bundle_containers=[k for k in shots.env.container.keys() if k.rsplit('/',1)[-1].startswith(key)],
                runtime_equivalence_verified=False)


OPS={0x25832c4:'bl #0x979eefc',0x25832d0:'bl #0x97a0ab8',0x25832d4:'tbz w0, #0, #0x2583320',
     0x2583304:'bl #0x8b7f768',0x2583318:'bl #0x25c3990',0x258331c:'tbz w0, #0, #0x2583370',
     0x258338c:'mov w1, #0x13',0x25833a0:'b #0x69f8250',0x2583368:'mov w1, #0x14',
     0x25c4de0:'cbnz w11, #0x25c4e78',0x25c4e04:'fcmp s0, s1',0x25c4e08:'b.le #0x25c4e78',
     0x25c4e24:'bl #0x8b7f768',0x25c4e28:'tbz w0, #0, #0x25c4e78',0x25c4e50:'mov w1, #0x13',
     0x25c4e58:'bl #0x69f8250',0x25c4e74:'strb w23, [x8, #0x20]',0x2582398:'bl #0x8f1f378',
     0x25823e0:'b #0x8f1f2dc',0x25a3c94:'bl #0x284508c',0x2845184:'bl #0x25d85dc',
     0x2845188:'tbz w0, #0, #0x2845224',0x284522c:'b.ne #0x2845168',0x2845238:'ldr w23, [x0, #0x18]',
     0x2845288:'ldr x9, [x8, #0x2f0]',0x25a3e5c:'bl #0x2590f1c',0x25a3e60:'tbz w0, #0, #0x25a3e74',
     0x25a3e70:'bl #0x25bc060',0x25a3ef8:'bl #0x28452c4',0x25bc15c:'bl #0x25bc1b8',
     0x25bc668:'bl #0x25bc1b8',0x25bc384:'tbz w22, #0, #0x25bc3f4',0x25bc3f8:'cbnz x0, #0x25bc288',
     0x25bbbd0:'bl #0x950cf40',0x25bbbd8:'csinc w8, w0, wzr, gt',0x25bbc04:'str x1, [x19, #0x18]!',
     0x25bbc38:'blr x9',0x25bbc3c:'tbz w0, #0, #0x25bbc54',0x25bbc50:'b.lt #0x25bbbe0'}


def check_base():
    e=Elf(verified_entry(NATIVE,'lib/arm64-v8a/libil2cpp.so')); m=MetadataIndex(verified_entry(NATIVE,'assets/bin/Data/Managed/Metadata/global-metadata.dat'))
    dis=capstone.Cs(capstone.CS_ARCH_ARM64,capstone.CS_MODE_ARM)
    for va,want in OPS.items():
        code,_=read_code(e,va,4);i,=dis.disasm(code,va);require(i.mnemonic+' '+i.op_str==want,hex(va))
    literals={}
    for va,want in [(0xc729e38,'OnAttack'),(0xc6913c0,'OnAttackFinished')]:
        w=e.pointer(e.pointer(va));require(w>>29==5,'not a string');idx=(w&0x1fffffff)>>1
        n,j=struct.unpack_from('<II',m.section(2),8*idx);name=bytes(m.section(4)[j:j+n]).decode();require(name==want,'Literal mismatch');literals[hex(va)]=name
    refs={}
    for va,want in [(0xc728588,'SpineAnimator._OnEvent'),(0xc6a9098,'EventPool`1.Emit'),(0xc600748,'Stack`1.Pop'),(0xc68e760,'Stack`1.Push')]:
        w=e.pointer(e.pointer(va));i=(w&0x1fffffff)>>1;require(w>>29 in (3,6),'Not a method')
        if w>>29==6:
            require(i<e.pointer(0xc40bb18),'Method spec bounds');i,=struct.unpack_from('<i',e.data,e.offset(e.pointer(0xc40bb20)+12*i,12))
        a=m.methods[i];s=m.types[a['type_id']]['name']+'.'+a['name'];require(s==want,'Wrong generic/method');refs[hex(va)]=s
    # These pinned module pointers are checked against their method row counts and actual targets.
    entries={}
    for table,count,checks in [(0xce678c0,4043,[(272694,0x979eefc),(272802,0x97a0ab8)]),
                              (0xcde7bb0,13553,[(239042,0x8b7f768)]),(0xce0f810,1982,[(280171,0x8f1f2dc),(280172,0x8f1f378)]),
                              (209919296,219726,[(64138,0x25bac08),(64190,0x25bbadc),(71349,0x284b3b0)])]:
        require(any(c['methods_pointer']==table for c in e.module_candidates(count)),'Module table mismatch')
        for mid,addr in checks:
            a=m.methods[mid]; actual=e.pointer(table+8*((a['token']&0xffffff)-1));require(actual==addr,f'Method entry {mid}: {actual:#x}')
            entries[hex(addr)]=m.types[a['type_id']]['name']+'.'+a['name']
    t,=[t for t in m.types if t['name']=='SimpleProjectile' and t['namespace']=='Torappu.Battle'];tr=TYPE.unpack_from(m.data,t['offset'])
    for slot,mid in [(27,71349),(28,65042)]:require(struct.unpack_from('<I',m.section(36),4*(tr[14]+slot))[0]==0x60000001+2*mid,'SimpleProjectile tick override')
    return dict(literals=literals,methods=refs,entry_points=entries,instructions={hex(k):v for k,v in OPS.items()},
                ordinary_object_pass='before deterministic SimulateTick; late object pass follows',
                exact_launch_frame=None, scope='static base path, not a 2.7.91/historical runtime')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group();g.add_argument('--out',type=Path);g.add_argument('--compare',type=Path);a=p.parse_args()
    data=(json.dumps(dict(base=check_base(),official=catalog_profiles()),ensure_ascii=False,indent=2)+'\n').encode()
    if a.out:
        with a.out.open('xb') as f:f.write(data)
    if a.compare:require(a.compare.read_bytes()==data,'Saved evidence differs')
    print('PASS: live/baked dispatch, deterministic phase order, separate 2.7.91 resource profiles')
