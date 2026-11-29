"""Frozen Eyjafjalla Default vs S3: bind both movers; verify spatial reach vs stop."""
import argparse
import json
from pathlib import Path
import struct
import sys

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from verify_crossbow_family import Native, check_sequences, need, small_enum, virtual
from verify_projectile_gates import Bundle, CompressionHelper, CompressionFlags, RUN, decompress_lz4ak, verified_entry


# Frozen paths only. S3 uses slot 30 (not the AdvancedMovement slot 20).
CHECKS = {
    86746: {0x2cf5b54:'ldr s8, [x19, #0xcc]', 0x2cf5b74:'bl #0x950ffe8', 0x2cf5b80:'ldr x8, [x8, #0x598];mov x2, x0',
            0x2cf5b98:'bl #0x41f4a78;ldrb w8, [x19, #0x110];cbz w8, #0x2cf5bc0', 0x2cf5bc0:'str x0, [x19, #0x108]'},
    86740: {0x2cf5618:'bl #0x284e804;tbz w0, #0, #0x2cf56d8',0x2cf5648:'ldr x20, [x19, #0x108]',
            0x2cf5690:'bl #0x950c944;tbz w0, #0, #0x2cf56e4',0x2cf56f4:'b #0x285b348'},
    71427: {0x285b3a4:'bl #0x2845db4;cbz x0, #0x285b3b8', 0x285b3b4:'b #0x2848210'},
    71428: {0x284e7ec:'bl #0x2845db4;cbz x0, #0x284e800',0x284e7fc:'b #0x28590b4'},
    87129: {0x2d12404:'bl #0x2d11dcc',0x2d12410:'bl #0x284c23c',0x2d1244c:'bl #0x284e044',0x2d12470:'ldr x9, [x8, #0x320];ldr x1, [x8, #0x328];blr x9'},
    87130: {0x2d12514:'bl #0x284e804'},
    87133: {0x2d12c18:'ldp s8, s9, [x19, #0x5c]',0x2d12c28:'bl #0x284c134',0x2d12c44:'adrp x8, #0x99db000;ldr s4, [x8, #0x49c]',
            0x2d12c60:'bl #0x950f14c;tbz w0, #0, #0x2d12c9c',0x2d12c88:'ldr x9, [x8, #0x2a0];ldr x1, [x8, #0x2a8];blr x9;mov w0, #1'},
    220443: {0x950f14c:'fsub s0, s0, s2;fsub s1, s1, s3;fmul s0, s0, s0;fmul s1, s1, s1;fadd s0, s0, s1;fmul s1, s4, s4;fcmp s0, s1;cset w0, ls;ret'},
}


def collect():
    v = Native(); m = v.meta
    CompressionHelper.DECOMPRESSION_MAP[CompressionFlags.LZHAM] = decompress_lz4ak
    def bundle(name): return Bundle(verified_entry(RUN/'base-apk', 'assets/AB/Android/'+name))
    character = bundle('charpack/char_180_amgoat.ab'); shots = bundle('battle/prefabs/[uc]projectiles.ab')
    _, root = character.component('dyn/battle/prefabs/characters/char_180_amgoat.prefab', '_modes')
    ref = json.loads((RUN/'motion-crossbow/evidence.json').read_bytes()); need(ref['entry_sha256']['assets/AB/Android/battle/prefabs/[uc]projectiles.ab']==shots.sha,'Different shot bundle')
    magic = small_enum(m,9853)['MAGICAL']; attacks = {}; movers = {}
    for ptr in root['_modes']:
        mode = character.tree(ptr); name = character.tree(mode['m_GameObject'])['m_Name']; atk = character.tree(mode['_attack'])
        fields = {k: atk[k] for k in ('_projectileKey','_animKey','_waitForAttackEvent','_damageType','_projectileDestination','_useCachedAtkOnly')}
        need(atk['m_Enabled']==1 and fields['_damageType']==magic['value'] and name not in attacks, 'Attack binding')
        attacks[name] = dict(mode=ptr, ability=mode['_attack'], fields=fields)
        for suffix in ('','_logic'):
            key = fields['_projectileKey']+suffix; path = 'dyn/battle/prefabs/[uc]projectiles/'+key+'.prefab'
            mid, move = shots.component(path,'_rotateToTarget'); pid, shot = shots.component(path,'_stopWhenSourceInvalid'); obj=shots.objects[mid]
            need(move['m_Enabled']==shot['m_Enabled']==1, 'Disabled projectile/mover')
            movers[key]=dict(root=shots.env.container[path].path_id, movement=mid, script=move['m_Script'], script_id=obj.serialized_type.script_id.hex(),
                             external=obj.assets_file.externals[move['m_Script']['m_FileID']-1].path,profile={k:v for k,v in move.items() if k.startswith('_')},
                             projectile=pid,stop={k:shot[k] for k in ('_alwaysHitTraceTargetWhenReached','_alwaysHitTraceTargetInTheEnd','_alwaysReachInTheEnd','_stopWhenSourceInvalid')})
    need({k:(r['ability']['m_PathID'],r['fields']['_projectileKey']) for k,r in attacks.items()}=={'Default':(8315418237007152099,'projectile_amgoat'),'S3':(-4554450963658849309,'projectile_amgoat_s3')},'Mode mismatch')
    for k in ('projectile_amgoat','projectile_amgoat_s3'):
        a,b=movers[k],movers[k+'_logic']; need(all(a[f]==b[f] for f in ('external','script','script_id','profile','stop')), k)
        need(list(a['stop'].values())==[0,1,0,0], 'Stop profile')
    ordinary=movers['projectile_amgoat']; cross=next(iter(ref['assets']['projectiles'].values()))
    need(ordinary['profile']==ref['assets']['profile'] and all(ordinary[k]==cross[k] for k in ('external','script','script_id')), 'Not the same AdvancedMovement')
    s3=movers['projectile_amgoat_s3']['profile']; declared=lambda tid:[f['name'] for f in m.fields if f['type_id']==tid and f['name'].startswith('_') and not f['name'].startswith(('__','_c__'))]
    need(list(s3)==declared(10758)+declared(12651) and s3['_speed']==6 and '_moveType' not in s3, 'Not ParacurveMovement signature')
    slots=[virtual(v,12651,s,i) for s,i in [(5,87129),(30,87130),(23,87133),(22,71225)]]
    word=v.ptr(v.ptr(0xc6e1598)); need(word>>29==5,'Literal kind'); size,offset=struct.unpack_from('<II',m.section(2),8*((word&0x1fffffff)>>1))
    key=bytes(m.section(4)[offset:offset+size]).decode();need(key=='projectile_delay_time','Delay override key')
    radius,=struct.unpack_from('<f',v.data,v.offset(0x99db49c,4));need(radius==0.10000000149011612,'Reach radius')
    return dict(scope='CN 78.0 frozen base path, not a runtime trace',character_sha256=character.sha,projectiles_sha256=shots.sha,
                attacks=attacks,movers=movers,s3_slots=slots,s3_spatial_dimensions=2,radius=radius,damage_enum=magic,ordinary_delay_override=key,
                checks=check_sequences(v,CHECKS),verified_first_move_frame=None,verified_damage_frame=None)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--out',type=Path);g.add_argument('--compare',type=Path);a=p.parse_args();data=(json.dumps(collect(),ensure_ascii=False,indent=2)+'\n').encode()
    if a.out:
        with a.out.open('xb') as f:f.write(data)
    else:need(a.compare.read_bytes()==data,'Eyja evidence changed')
    print('PASS: Default matches crossbow movement; S3 uses ParacurveMovement and 2D reach; stop is a separate call')
