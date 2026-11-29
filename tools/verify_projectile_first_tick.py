"""CN 78.0 normal deterministic object pass: registration, Born, movement start.

A conditional lower bound for an instance newly created by a resumed coroutine;
not an assertion about every way to create projectiles or an absolute game frame.
"""
import argparse
import json
from pathlib import Path
import struct
import sys

TOOLS=Path(__file__).resolve().parent
sys.path.insert(0,str(TOOLS))
from verify_crossbow_family import Native, check_sequences, need, virtual
from verify_projectile_gates import Bundle, CompressionHelper, CompressionFlags, RUN, verified_entry, decompress_lz4ak


SEQUENCES={
    71335:{0x2852ec8:'bl #0x25d8e40'},65039:{0x25d8ecc:'b #0x25a4588'},64675:{0x25a4628:'b #0x2844d34'},
    71336:{0x28532b8:'bl #0x25d88cc',0x28532c8:'bl #0x2853a00'},
    71339:{0x2853cd0:'ldr s8, [x19, #0x38]',0x2853ce8:'bl #0x950e388;fmov s8, wzr;tbnz w0, #0, #0x2853da4',
           0x2853db4:'fmov s1, wzr;mov v0.16b, v8.16b;mov x0, xzr;bl #0x950dac8;tbz w0, #0, #0x2853e30',
           0x2853e2c:'b #0x25bad60',0x2853e50:'ldr x2, [x8, #0x480];ldr x1, [x8, #0x488]',0x2853e6c:'br x2'},
    71365:{0x284b7e4:'bl #0x285bd8c',0x284b844:'bl #0x267ce10',0x284b8ac:'ldp x9, x1, [x8, #0x1a0];blr x9',
           0x284b8dc:'ldr x9, [x8, #0x2c0];ldr x1, [x8, #0x2c8];blr x9'},
    65031:{0x25d8804:'ldr x9, [x8, #0x340];ldr x1, [x8, #0x348];blr x9;mov w8, #1;strb w8, [x19, #0x25]'},
    65024:{0x25d85dc:'ldrb w8, [x0, #0x25];cbz w8, #0x25d85f4;ldr w8, [x0, #0x18];cmp w8, #0;cset w0, ne'},
    71082:{0x2845184:'bl #0x25d85dc;tbz w0, #0, #0x2845224',0x284522c:'b.ne #0x2845168',0x2845238:'ldr w23, [x0, #0x18]',
           0x2845288:'ldr x9, [x8, #0x2f0];ldr x2, [x8, #0x2f8];blr x9;add w21, w21, #1;cmp w23, w21;b.eq #0x28452ac'},
    71349:{0x284b444:'ldrb w8, [x20, #0xa4];cbnz w8, #0x284b674',0x284b61c:'bl #0x9510260',0x284b65c:'ldp x9, x2, [x8, #0x190];blr x9'},
    65042:{0x25d8f38:'ret'},86738:{0x2cf41d8:'ldr w9, [x19, #0xc8]',0x2cf41ec:'str w9, [x19, #0xfc]'},
    86739:{0x2cf45dc:'bl #0x2cf4f0c'},86751:{0x2cf4fc8:'ldr s9, [x19, #0xfc]',0x2cf4fe8:'bl #0x950dac8;tbz w0, #0, #0x2cf5004',
           0x2cf4ff0:'ldr s0, [x19, #0xfc];mov w0, wzr;fsub s0, s0, s8;str s0, [x19, #0xfc]',0x2cf5004:'mov w0, #1'},
}


def collect():
    v=Native();m=v.meta;refs={};offsets={}
    CompressionHelper.DECOMPRESSION_MAP[CompressionFlags.LZHAM]=decompress_lz4ak
    shots=Bundle(verified_entry(RUN/'base-apk','assets/AB/Android/battle/prefabs/[uc]projectiles.ab'))
    for name in ('projectile_crossbow','projectile_amgoat'):
        for suffix in ('','_logic'):
            key=name+suffix;path='dyn/battle/prefabs/[uc]projectiles/'+key+'.prefab'
            pid,root=shots.component(path,'_randomDelayToBorn');mid,mover=shots.component(path,'_moveType')
            need(root['m_Enabled']==mover['m_Enabled']==mover['_moveType']==1,'Wrong movement branch')
            need(root['_randomDelayToBorn']==mover['_delayToStart']==0,'Nonzero delay')
            refs[key]=dict(projectile=pid,random_delay_to_born=root['_randomDelayToBorn'],movement=mid,delay_to_start=mover['_delayToStart'])
    for tid,want in [(10774,{'_randomDelayToBorn':0x38}), (12612,{'_delayToStart':0xc8,'m_delayToStart':0xfc})]:
        t=m.types[tid]; fs=m.fields[t['field_start']:t['field_start']+t['field_count']];off=v.offset(v.ptr(v.ptr(0xc40bb30)+8*tid),4*len(fs))
        got={f['name']:struct.unpack_from('<i',v.data,off+4*i)[0] for i,f in enumerate(fs) if f['name'] in want}
        need(got==want,'Field binding');offsets.update(got)
    slots=[virtual(v,10775,s,i) for s,i in ((52,71365),(24,65031),(32,65046),(27,71349),(28,65042))]
    slots.append(virtual(v,12612,5,86739))
    return dict(scope='new instance created in deterministic coroutine pass f, after ordinary object pass; no pooled alias, reentry, hotfix, custom ticking, early hit or time manipulation',
                profiles=refs,projectiles_sha256=shots.sha,field_offsets=offsets,slots=slots,checks=check_sequences(v,SEQUENCES),
                earliest_normal_object_tick_relative_to_creation=1,guaranteed_first_effective_step_frame=None,
                conditions_for_f_plus_1='still registered, valid uid and Born when collected; not stopped or expired, movement active and CheckStartTick permits, positive effective delta; normal object ticking only',
                late_phase='SimpleProjectile late slot resolves to BObject.OnLateTick, just ret in the frozen implementation',
                startup_delay='if GT(remaining,0) on entry, subtract this delta and return false even if the subtraction consumes the delay',
                phase_evidence='attack-delivery.json: ObjectManager.OnFixedUpdate, deterministic SimulateTick, ObjectManager.OnLateFixedUpdate')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--out',type=Path);g.add_argument('--compare',type=Path);a=p.parse_args();data=(json.dumps(collect(),indent=2)+'\n').encode()
    if a.out:
        with a.out.open('xb') as f:f.write(data)
    else:need(a.compare.read_bytes()==data,'First tick evidence changed')
    print('PASS: registration != Born != first normal tick; post-object-pass creation has no same-frame normal move')
