"""Rebuild CV-4 receiver evidence from two version-separated offline sources."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

import capstone

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from verify_crossbow_hit import Native, need, read_code
from verify_crossbow_family import check_sequences, virtual, small_enum
from verify_cv_shooters import (CASES, COMMIT, CV, DATA, ROOT, corpus, game_objects,
                                load_bundle, load_table, next_component, official_enemies)

TEMPLATE = 'enemy_esabr_add_energy'
MARK = 'blacksteel_energy[mark]'
OVER = 'act28side_over_energy_buff'
ENERGY = 'blacksteel_energy'

# All addresses are anchored in a checked named method in the frozen base image.
SEQUENCES = {
    65148: {0x25e152c: 'ldrb w8, [x19, #0x1f9];cbz w8, #0x25e1548',
            0x25e154c: 'mov w2, #1;mov x0, x19;mov w1, wzr;mov w20, #1;bl #0x25e1088'},
    65256: {0x25e10b0: 'mov w22, w2;mov w21, w1;mov x20, x0',
            0x25e1190: 'tbz w22, #0, #0x25e11ac;mov x0, x20;bl #0x25d9de8;mov x1, x0;add x0, sp, #0x2d8;mov x2, xzr;bl #0x2640138',
            0x25e12ac: 'ldr x2, [x20, #0xb8];add x3, sp, #0x1e8;mov w1, #1;mov x0, x21;mov x4, xzr;bl #0x316a5d4'},
    100613: {0x316a600: 'mov x19, x3;mov x21, x2;mov w20, w1;mov x22, x0',
             0x316a6f0: 'mov w23, wzr;mov w24, #1', 0x316a764: 'cmp w23, w0;b.ge #0x316a8f8',
             0x316a7fc: 'ldp x9, x1, [x8, #0x180];blr x9;bics wzr, w20, w0;b.ne #0x316a854;and w1, w24, #1;mov x0, x25;bl #0x316a500;tbz w0, #0, #0x316a8f4',
             0x316a834: 'mov x1, x21;mov w2, w20;ldp x9, x4, [x8, #0x1a0];mov x3, x19;blr x9;mov w24, w0;add w23, w23, #1;b #0x316a6f8',
             0x316a8f4: 'mov w24, wzr;and w0, w24, #1', 0x316a914: 'add sp, sp, #0x70;ret'},
    100612: {0x316a51c: 'mov w19, w1;mov x20, x0',
             0x316a58c: 'ldp x9, x1, [x8, #0x190];blr x9;cmp w0, #2;b.eq #0x316a5b0;cmp w0, #1;b.eq #0x316a5bc;cbnz w0, #0x316a5b8;mov w19, #1;b #0x316a5bc;eor w19, w19, #1;b #0x316a5bc;mov w19, wzr;and w0, w19, #1'},
    95120: {0x2f647b4: 'mov w0, #1;ldp x21, x20, [sp], #0x20;ret'}, 99322: {0x3102e90: 'mov w0, #2;ldp x21, x20, [sp], #0x20;ret'},
    99323: {0x3102f28: 'mov w0, #1;ldr x24, [sp], #0x40;ret'},
    99106: {0x30f5d0c: 'bl #0x2f648d8', 0x30f5d34: 'bl #0x97a4508;tbz w0, #0, #0x30f5d44;mov w0, wzr;b #0x30f5ecc',
            0x30f5d74: 'ldrb w8, [x19, #0x21];mov x21, x0;cbz w8, #0x30f5dd8',
            0x30f5de4: 'cbz w9, #0x30f5e58;mov w9, #1;strb w9, [x19, #0x29]',
            0x30f5e38: 'bl #0x30f5ee8;and w8, w0, w24;add x22, x22, #1;and w24, w8, #1;cmp x23, x22;strb w24, [x19, #0x29];b.ne #0x30f5e10;b #0x30f5ec0',
            0x30f5ec0: 'ldrb w8, [x19, #0x29];cmp w8, #0;cset w0, ne'},
    99107: {0x30f5f80: 'ldrb w8, [x22, #0x22];cbz w8, #0x30f5fcc', 0x30f5fcc: 'cbz x20, #0x30f60d4;mov x0, x20;mov x1, x19', 0x30f5fec: 'b #0x26732bc'},
    99649: {0x3118df0: 'mov x21, x3;mov w22, w2;mov x20, x1;mov x19, x0',
            0x3118f1c: 'mov w0, wzr', 0x3118f54: 'bl #0x2674c10',
            0x3118f90: 'bl #0x97a4508;tbnz w0, #0, #0x3118f1c',
            0x3118fa4: 'bl #0x254edc8;cbz x0, #0x3118f20',
            0x3118fd4: 'bl #0x41f49d0;ldr x1, [x19, #0x18];mov v9.16b, v0.16b',
            0x3118ff0: 'bl #0x41f49d0;ldrb w8, [x19, #0x20];cbz w8, #0x3119018;cbz x20, #0x311911c;ldr x1, [x19, #0x18];fmov s0, #1.00000000;mov x0, x20;mov w2, wzr;mov x3, xzr;bl #0x41f49d0',
            0x3119018: 'ldrb w8, [x19, #0x45];mov v8.16b, v0.16b;cbnz w8, #0x31190cc',
            0x3119030: 'cbz w8, #0x3119080', 0x3119080: 'ldrb w8, [x19, #0x22];fadd s8, s9, s8;cbz w8, #0x31190cc',
            0x31190cc: 'ldr x1, [x19, #0x10];mov x0, x21;mov v0.16b, v8.16b;mov x2, xzr;bl #0x41f31ac;ldrb w8, [x19, #0x44];cbz w8, #0x3119114',
            0x3119114: 'mov w0, #1;b #0x3118f20'},
    30814: {0x41f3294: 'str s8, [sp, #0x10]', 0x41f32e4: 'bl #0x8b8e5d8;cbz w0, #0x41f33c0',
            0x41f33c0: 'ldur q0, [sp, #8];ldr x8, [sp, #0x18];ldr x3, [x22];add x2, sp, #0x60;mov x0, x19;mov w1, w21;str q0, [sp, #0x60];str x8, [sp, #0x70];bl #0x741eebc;b #0x41f3250'},
    99744: {0x3122a00: 'bl #0x41f4c7c', 0x3122a34: 'bl #0x2674c10;mov w8, w0;mov w0, wzr;tbz w8, #0, #0x3122a80',
            0x3122b1c: 'ldrb w8, [x19, #0x22];cbz w8, #0x3122bb4', 0x3122b78: 'cmp x8, x1;csel x20, x20, xzr, eq',
            0x3122b9c: 'bl #0x97a04d8;tbz w0, #0, #0x3122bb4;cbz x20, #0x3122c54;mov x0, x20;mov x1, xzr;bl #0x2ec9764;ldrb w8, [x19, #0x23];cbz w8, #0x3122c4c',
            0x3122c4c: 'mov w0, #1;b #0x3122a80'},
    92382: {0x2ec9824: 'bl #0x2ec9044;tbnz w0, #0, #0x2ec9b10;ldr x8, [x19, #0x118];cbz x8, #0x2ec9b10',
            0x2ec99d8: 'bl #0x25db7cc;mov w20, w0;mov x0, x19;bl #0x2ec8e98;cmp w20, w0;b.ne #0x2ec9b10',
            0x2ec9b28: 'add sp, sp, #0x70;ret'},
}
for mid, addr in ((99104,0x30f5bd4),(99321,0x3102e28),(99648,0x3118dc0),(99743,0x3122858)):
    SEQUENCES[mid] = {addr: 'mov w0, #0x3f;ldp x21, x20, [sp], #0x20;ret'}


def resources():
    enemies, version = official_enemies()
    raw = (ROOT/'runs/2026-11-17-H9-6-independent/official-assets/hot_update_list.json').read_bytes()
    catalog = {r['name']:r for r in json.loads(raw)['abInfos']}
    holder = load_bundle(CV/'official-buff-holder', 'config/buff_template_holder.ab', catalog,
                         version, hashlib.sha256(raw).hexdigest())
    (pid, obj), = [(pid, obj) for pid, obj in holder.objects.items() if obj.type.name == 'MonoBehaviour']
    templates = obj.read_typetree()['_templates']
    (idx, tpl), = [(i, t) for i,t in enumerate(templates) if t['templateKey'] == TEMPLATE]
    event, = tpl['eventToActions']['_items']
    need(event['key'] == 0 and not event['value']['SerializedObjectReferences'], 'Unsupported event encoding')
    nodes = json.loads(event['value']['SerializedState'])
    table, source = load_table(DATA,'buff')
    need(source['commit'] == COMMIT, 'Buff table version')
    expected = [dict(n, **{'$type':n['$type'].split(',')[0]}) for n in table[TEMPLATE]['eventToActions']['ON_BUFF_START']]
    need(nodes == expected and [n['$type'].split('+')[-1] for n in nodes] == ['CheckContainsBuff','CheckContainsBuff','IfNot','AddAbilityBlackboard','TriggerSpecifiedAbility'], 'Template disagreement')
    need([n['_buffKeys'] for n in nodes[:2]] == [[MARK],[OVER]] and all(n['isAND'] and n['_targetType']=='TARGET' and not n['_loadFromBlackboard'] and not n['_checkBuffSource'] for n in nodes[:2]), 'Unsupported buff checks')
    add, trig = nodes[3:]
    need(add['_blackboardKeys']==add['_abilityName']==trig['_abilityName']==ENERGY and add['_addBlackboardKey']=='add_count' and add['_fromOwnerBlackBoard'] and not any(add[k] for k in ('_isMinus','_isLimitValue','_isUpdateSelector','_overwrite')), 'Unsupported add')
    need(add['_abilityOwnerType']==trig['_targetType']==trig['_ownerType']=='BUFF_OWNER' and trig['_triggerEnergyBuffAbility'] and not any(trig[k] for k in ('_checkCanUseAblityFlag','_triggerStealAttrAbility','_triggerProjectileToTileOnceAbilityBySubSelector')), 'Unsupported trigger')
    key='act28side_04'
    level=corpus(CV/key,'level.json','levels/activities/act28side/level_'+key+'.json',CASES[key][3])
    rows, enemy_source=load_table(DATA,'enemy'); need(enemy_source['commit']==COMMIT,'Enemy table version')
    candidates=[]
    for ref in level['enemyDbRefs']:
        uid=ref['id']; need(ref==dict(id=uid,level=0,useDb=True,overwrittenData=None),'Enemy override')
        row,=[r for r in rows['enemies'] if r['Key']==uid]; lv,=[l for l in row['Value'] if l['level']==0]
        need(lv['enemyData']['prefabKey']=={'m_defined':True,'m_value':uid},'Enemy prefab key')
        _, root=enemies.component('dyn/battle/prefabs/enemies/'+uid+'.prefab','_modes'); top=enemies.tree(root['m_GameObject'])
        m, marker=next_component(game_objects(enemies,top,'CommonAbilities/Ability0'),'_buffs'); buff,=marker['_buffs']
        a, energy=next_component(game_objects(enemies,top,'Talents/'+ENERGY),'_castAbility')
        (o, over),=[(i,t) for i,t in game_objects(enemies,top,'Talents/'+energy['_castAbility']) if any(x['buffKey']==OVER for x in t.get('_buffs',[]))]
        over_ref,=[x for x in over['_buffs'] if x['buffKey']==OVER]; energy_ref=energy['_buff']
        need(buff['buffKey']==MARK and buff['loadFromDB']==0 and energy['_castAbility']=='over_energy' and energy_ref['buffKey']=='act28side_energy_buff' and all(x['loadFromDB']==1 for x in (over_ref,energy_ref)), 'Candidate binding')
        candidates.append(dict(prefab=uid,marker_component=m,energy_component=a,overload_component=o,attached_at_charge_time=None))
    return dict(client_resources=version,holder_sha256=holder.sha,holder_object=pid,template_index=idx,template_count=len(templates),
                template=TEMPLATE,event_key=event['key'],nodes=nodes,enemy_bundle_sha256=enemies.sha,cv4_level_sha256=CASES[key][3],
                table_commit=COMMIT,buff_table_sha256=source['sha256'],enemy_table_sha256=enemy_source['sha256'],cv4_candidates=candidates)


def collect():
    config=resources(); v=Native(); m=v.meta
    slots=[virtual(v,t,s,i) for t,ids in ((14749,(99104,95120,99106)),(14822,(99321,99322,99323)),(14930,(99648,95120,99649)),(14961,(99743,95120,99744))) for s,i in enumerate(ids,4)]
    enums=small_enum(m,13552); need([enums[k]['value'] for k in ('ALWAYS','PREVIOUS_SUCCEED','PREVIOUS_FAILED')]==[0,1,2], 'Execute condition enum')
    offsets={}
    for tid,want in ((14749,[16,24,32,33,34,36,40,41]),(14930,[16,24,32,33,34,40,48,56,64,68,69]),(14961,[16,20,24,32,33,34,35])):
        t=m.types[tid]; base=v.ptr(v.ptr(0xc40bb30)+8*tid); offsets[t['name']]={}
        for j,off in enumerate(want):
            need(struct.unpack_from('<i',v.data,v.offset(base+4*j,4))[0]==off, 'Action field offset')
            offsets[t['name']][m.fields[t['field_start']+j]['name']]=off
    windows=check_sequences(v,SEQUENCES)
    # This generic helper is the direct branch target, not an exported metadata method.
    cs=capstone.Cs(capstone.CS_ARCH_ARM64,capstone.CS_MODE_ARM); helper=[]
    for addr,seq in ((0x741eed0,'mov w20, w1;mov x21, x2;cmp w8, w1;b.hi #0x741eee8'),
                     (0x741eee8,'ldr x8, [x19, #0x10];ldr x9, [x21, #0x10];ldr q0, [x21];str x9, [sp, #0x30];str q0, [sp, #0x20]'),
                     (0x741ef00,'ldr q0, [sp, #0x20];ldr x9, [sp, #0x30];str q0, [sp];str x9, [sp, #0x10]'),
                     (0x741ef14,'cmp w9, w20;b.ls #0x741ef64;ldr x11, [sp, #0x10];ldr q0, [sp];sxtw x9, w20;mov w10, #0x18;madd x8, x9, x10, x8;add x0, x8, #0x20;mov x1, xzr;str x11, [x8, #0x30];str q0, [x8, #0x20]')):
        raw,_=read_code(v,addr,4*len(seq.split(';'))); got=';'.join(i.mnemonic+' '+i.op_str for i in cs.disasm(raw,addr));need(got==seq,'Generic replacement helper')
        helper.append(dict(address=hex(addr),operands=got))
    return dict(scope='2.7.91 asset and pinned config; CN 78.0 non-hotfix receiver path, not verified as the 2.7.91 runtime',config=config,
                native_sha256=hashlib.sha256(v.data).hexdigest(),metadata_sha256=m.sha256,normalized_metadata_sha256=hashlib.sha256(m.data).hexdigest(),slots=slots,condition_enum=enums,offsets=offsets,
                method_windows=windows,existing_entry_store_windows=helper,actual_receivers=None,actual_energy_trajectory=None,overload_applied=None)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--out',type=Path);g.add_argument('--compare',type=Path);a=p.parse_args(); evidence=collect()
    raw=(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n').encode()
    if a.out:
        with a.out.open('xb') as f:f.write(raw)
    else:need(a.compare.read_bytes()==raw,'Energy receive evidence changed')
    print(f"PASS: five nodes, {len(evidence['slots'])} slots, {len(evidence['method_windows'])} named windows, four generic-store windows, three CV-4 candidate prefabs")
