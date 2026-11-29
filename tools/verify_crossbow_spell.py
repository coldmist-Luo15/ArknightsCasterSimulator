"""Static CN 78.0 ordinary crossbow: attack clip, event wait, spell permission and target dispatch.

Reads project-owned parsers and frozen data only. No game process, emulation or video.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_projectile_gates import (Bundle, CompressionFlags, CompressionHelper, Elf, MetadataIndex,
                                     NATIVE, OLD, RUN, capstone, decompress_lz4ak, read_code, require, verified_entry)
from verify_egun_attack import Reader, clip
from index_metadata import TYPE, METHOD


CLIPS = ('Attack', 'Combat', 'Default', 'Die', 'Idle', 'Move_Loop')
SKEL_SHA = '2511a928f53fc61cff4023b23e4b012a78b9c144ae05d958a7c023974d5c687d'


def skeleton(raw):
    require(hashlib.sha256(raw).hexdigest() == SKEL_SHA, 'Unexpected crossbow skeleton')
    r = Reader(raw); r.string(); require(r.string() == '3.8.99', 'Spine version'); r.take(16)
    require(r.take(1) == b'\1', 'Expected optional header'); fps = r.time(); r.string(); r.string()
    strings = [r.string() for _ in range(r.uint())]; require(strings.count('OnAttack') == 1, 'OnAttack name')
    marker = bytes((1, strings.index('OnAttack')+1, 0)) + bytes(4) + b'\x01\x00\x06\x07Attack'
    require(raw.count(marker) == 1, 'Ambiguous event table'); r.pos = raw.index(marker)+len(marker)-7
    clips = {}
    # The source has three backward attachment keys. Do not sort them, relax other timelines,
    # or treat a visual attachment as the event. Offsets are specific to the hash above.
    resets = {'Attack': 8760, 'Combat': 14654, 'Move_Loop': 33409}
    for name in CLIPS:
        require(r.string() == name, 'Unexpected clip: '+name)
        clips[name] = clip(r, attachment_resets=((resets[name], 1., 0.),) if name in resets else ())
    require(r.pos == len(raw) and fps == 30, 'Skeleton boundary or export fps')
    require(clips['Attack']['events'] == [{'name':'OnAttack','seconds':0.5333333611488342,'time_offset':14341}]
            and clips['Combat']['events'] == [{'name':'OnAttack','seconds':0.5,'time_offset':20915}], 'Clip key mismatch')
    return clips


def resources():
    CompressionHelper.DECOMPRESSION_MAP[CompressionFlags.LZHAM] = decompress_lz4ak
    base = 'assets/AB/Android/'
    b = Bundle(verified_entry(OLD, base+'battle/enm_pfb_base_0.ab'))
    arts = Bundle(verified_entry(RUN/'base-enemy-arts', base+'refs/arts/enm_art_base_0.ab'))
    _, root = b.component('dyn/battle/prefabs/enemies/enemy_1003_ncbow.prefab','_modes')
    ptr, = root['_modes']; mode = b.tree(ptr); atk = b.tree(mode['_attack']); anim = b.tree(root['_animator'])
    require(mode['_attack']['m_PathID'] == 1607977390229740109 and mode['_attack'] != mode['_combat'], 'Attack identity')
    require(b.tree(mode['_combat'])['_animKey']=='Combat', 'Combat binding')
    fields = {k: atk[k] for k in ('_animKey','_projectileKey','_waitForAttackEvent','_interuptIfTargetDead',
                                   '_ignoreIfOwnerDead','_ignorePalsyInterrupt','_projectileDestination','_allowNoTarget')}
    require(list(fields.values()) == ['Attack','projectile_crossbow',1,0,0,0,0,0] and atk['m_Enabled']==1, 'Attack profile')
    binding, = [a for a in anim['_animations'] if a['animKey']==fields['_animKey']]
    require(binding['animName']=='Attack' and binding['speed']==1 and not binding['loop'], 'Animation binding')
    sk = anim['_skeleton']; p = b.tree(sk)['skeletonDataAsset']; ext = b.objects[sk['m_PathID']].assets_file.externals
    require(0 < p['m_FileID'] <= len(ext), 'External index'); cab = ext[p['m_FileID']-1].path.rsplit('/',1)[-1]
    obj = arts.objects[p['m_PathID']]; require(obj.assets_file.name==cab, 'Skeleton CAB mismatch')
    text = arts.tree(obj.read_typetree()['skeletonJSON']); require(text['m_Name']=='enemy_1003_ncbow.skel','Skeleton identity')
    return dict(bundles=[b.sha, arts.sha], attack=mode['_attack'], combat=mode['_combat'], script=atk['m_Script'],
                clip_binding=binding, fields=fields, skeleton_cab=cab, skeleton_sha256=SKEL_SHA,
                clips=skeleton(text['m_Script'].encode('utf-8','surrogateescape')))


# Selected operands are checked against source bytes, not against the text listings.
OPS = {
    0x2eaa298:'mov w1, #0x13', 0x2eaa2a0:'bl #0x2ea99e8', 0x2eaa0d0:'bl #0x69f81f4',
    0x2eaa0e8:'cbz w22, #0x2eaa130', 0x2eaa158:'bl #0x25bac08', 0x2eaa040:'bl #0x69f8348',
    0x2eaa04c:'strb wzr, [x20, #0x128]', 0x2ea9cf4:'strb w8, [x19, #0x128]',
    0x255cb0c:'ldr x9, [x8, #0x620]', 0x255cb28:'stur w21, [x20, #-8]',
    0x255c71c:'bl #0x267e444', 0x255c9cc:'ldr x9, [x8, #0x650]', 0x255c9d4:'blr x9',
    0x255c9e0:'bl #0x2550070', 0x2558604:'ldr x0, [x20, #0x50]!', 0x2558610:'ldrb w2, [x20, #0x80]',
    0x2558618:'bl #0x6381a18', 0x2558624:'tbz w0, #0, #0x255890c', 0x6381b24:'bl #0x7af5d34',
    0x6381b28:'tbz w0, #0, #0x6381b78', 0x6381b64:'ldr x9, [x8, #0x3c0]',
    0x6381b70:'orr w8, w0, w19', 0x6381b78:'mov w8, wzr', 0x2669784:'bl #0x44d0288',
    0x2669788:'tbz w0, #0, #0x26697ec', 0x2669798:'ldr x19, [x19, #0x40]',
    0x2669b50:'ldr x0, [x19, #0x40]', 0x26697e8:'b #0x950c944', 0x2558920:'mov w1, #2',
    0x2558664:'ldr x9, [x8, #0x9c0]', 0x2558670:'tbz w0, #0, #0x255892c',
    0x2a13ee0:'tbz w0, #0, #0x2a13f60', 0x2a13f08:'ldr x9, [x8, #0x2e0]',
    0x2a13f14:'tbnz w0, #0, #0x2a13f60', 0x2a13f20:'bl #0x254f6a0', 0x2a13f24:'mov w1, #3',
    0x2a13f2c:'bl #0x953bccc', 0x953bcd0:'lsl w8, w8, w0', 0x953bcd4:'tst w8, w1',
    0x2a13f30:'tbz w0, #0, #0x2a13f60', 0x2a13f3c:'bl #0x266fdcc',
    0x2a13f40:'tbz w0, #0, #0x2a13f60', 0x2a13f44:'mov w8, #4', 0x2a13f48:'str w8, [x19]',
    0x2a13f7c:'b #0x26803c4', 0x2680444:'str wzr, [x19]', 0x2680450:'mov w0, #1',
    0x255894c:'ldr x9, [x8, #0x530]', 0x2558958:'blr x9', 0x2558960:'b #0x25589e0',
    0x255884c:'ldr x9, [x8, #0x6c0]', 0x2e4f88c:'bl #0x2559c3c', 0x2559d4c:'bl #0x63818c4',
    0x2559d50:'tbz w0, #0, #0x2559e50', 0x2559da8:'ldr x9, [x8, #0x600]',
    0x2e4ef98:'b.hi #0x2e4f214', 0x2e4f224:'bl #0x266c9e8', 0x2e4f254:'ldr x9, [x8, #0x890]',
    0x2e52ce8:'bl #0x25a989c', 0x2a19a98:'ldr x9, [x8, #0x380]', 0x2a1c134:'ldr x2, [x8, #0x380]',
    0x2551438:'ldr x4, [x8, #0x530]', 0x25525dc:'bl #0x2550070', 0x25525e0:'tbz w0, #0, #0x255269c',
    0x2552608:'ldr x9, [x8, #0x3f0]', 0x2552630:'ldr x9, [x8, #0x490]', 0x25551d8:'bl #0x2551d0c',
    0x2551d94:'bl #0x25ae2a0', 0x2551da8:'sturb wzr, [x19, #-8]', 0x25500c8:'ldrb w0, [x19, #0x60]',
}


def native():
    e = Elf(verified_entry(NATIVE,'lib/arm64-v8a/libil2cpp.so'))
    m = MetadataIndex(verified_entry(NATIVE,'assets/bin/Data/Managed/Metadata/global-metadata.dat'))
    cs = capstone.Cs(capstone.CS_ARCH_ARM64,capstone.CS_MODE_ARM)
    for addr,want in OPS.items():
        raw,_ = read_code(e,addr,4); i, = cs.disasm(raw,addr)
        require(i.mnemonic+' '+i.op_str==want,f'Branch mismatch at {addr:#x}')
    vtable = m.section(36); slots = {}
    for tid,targets in [(13118,{26:91786,36:63072,43:63152,53:90827,63:63103,76:90819,78:91854,81:63165,88:90818,102:91802,117:90830}),
                        (10202,{40:66354}), (m.methods[76542]['type_id'],{40:66354,136:76542})]:
        t=m.types[tid]; tr=TYPE.unpack_from(m.data,t['offset']); resolved={}
        for s,mid in targets.items():
            w,=struct.unpack_from('<I',vtable,4*(tr[14]+s)); a=m.methods[mid]
            require(w==0x60000001+2*mid and METHOD.unpack_from(m.data,a['offset'])[8]==s,'Virtual override')
            resolved[s]=m.types[a['type_id']]['name']+'.'+a['name']
        slots[t['name']]=resolved
    defs={}
    for tid,name,want in [(10194,'ON_ATTACK_EVENT',19),(9893,'OWNER_DEAD',2),(9893,'PALSY',4),(9893,'INTERRUPTED',1)]:
        f,=[f for f in m.fields if f['type_id']==tid and f['name']==name]; b=m.data[m.defaults[f['id']]['offset']]
        require(b==want*2 and b<128,'Enum default'); defs[name]=want
    specs=e.pointer(0xc40bb20); count=e.pointer(0xc40bb18); callbacks={}
    for va,mid in [(0xc70a190,91858),(0xc5da688,91859),(0xc724950,91860),(0xc740c78,220954),
                   (0xc6d5400,220957),(0xc6dacc8,78235),(0xc6ad4c8,78232),(0xc730d58,22918)]:
        w=e.pointer(e.pointer(va)); idx=(w&0x1fffffff)>>1
        if w>>29==6:
            require(idx<count,'Method spec bounds'); idx,=struct.unpack_from('<i',e.data,e.offset(specs+12*idx,12))
        else: require(w>>29==3,'Expected method definition')
        require(idx==mid,'Method metadata operand'); a=m.methods[mid];callbacks[hex(va)]=m.types[a['type_id']]['name']+'.'+a['name']
    jumps=[0x255c688+4*v for v in struct.unpack_from('<4H',e.data,e.offset(0x99dc326,8))]
    require(jumps==[0x255c688,0x255c6ec,0x255c724,0x255ca68],'Cast state jump table')
    return dict(virtual_slots=slots,method_operands=callbacks,enums=defs,cast_resume_addresses=list(map(hex,jumps)),
                instructions={hex(k):v for k,v in OPS.items()})


def main():
    p=argparse.ArgumentParser(description=__doc__); g=p.add_mutually_exclusive_group()
    g.add_argument('--out',type=Path); g.add_argument('--compare',type=Path); args=p.parse_args()
    result=dict(version='CN 78.0 frozen APK; static base implementations only',resources=resources(),native=native(),
                verified_launch_logic_frame=None, first_move_logic_frame=None, actual_hp_loss=None)
    data=(json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode()
    if args.out:
        with args.out.open('xb') as f:f.write(data)
    if args.compare: require(args.compare.read_bytes()==data,'Saved evidence differs')
    print('PASS: crossbow Attack/Combat clips, event wait, owner and PALSY gates, pre-create dispatch;',len(OPS),'instructions')


if __name__=='__main__': main()
