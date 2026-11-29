"""Read-only CN 78.0 crossbow: cache population and first ordinary HP write.

Stdlib and the previous project's hit verifier only. Do not run game/native code.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from verify_crossbow_hit import Native, RUN, config, decode, native, need, read_code, sha

PRIOR = RUN/'crossbow-hit-independent'
PINS = {'verifier': 'c192074f7c1e90856a334206867406a05ca618e83b3e02e121bba26f971e68a4',
        'evidence.json': 'e8445e0fab4eb6e786ce0fc40c2316e8a90225a7e455b193cd93d0ad8bc0584e',
        'branches.txt': '7dd549ad37ac7fe72150ad9aeb80edb142b00749ca37d17400bcae166caa8938'}

# [start,end), selected for argument/return flow. No tick timing or flight model.
WINDOWS = {
    'ordinary creation and initialization': [
        (90830,0x2e52ca8,0x2e52cec),(64714,0x25a98c8,0x25a98e4),
        (64714,0x25a9af8,0x25a9b60),(64714,0x25a9ba4,0x25a9bd0),
        (71336,0x2853050,0x285309c),(71336,0x285318c,0x28531a0),
        (71441,0x285392c,0x2853950),(71441,0x2853984,0x28539c0)],
    'same ApplyDamage object, construction / preprocess / AddRange': [
        (96830,0x30088f4,0x3008904),(90314,0x2e3dc44,0x2e3dca8),(90314,0x2e3dcc8,0x2e3dcec),
        (90822,0x2e519fc,0x2e51a50),(63106,0x25529c0,0x25529cc),
        (63106,0x2552a48,0x2552ad4),(63106,0x2552b34,0x2552b58),
        (63106,0x2552bb0,0x2552c20),(63106,0x2552fbc,0x2552fe4),
        (96835,0x3008d44,0x3008dc4),(66463,0x266e94c,0x266e970),
        (71443,0x2855c28,0x2855c38),(71443,0x2855c80,0x2855ce4),
        (71443,0x2855d68,0x2855dac),(96836,0x3008e2c,0x3008e48)],
    'missing source at hit and physical HP modifier': [
        (96828,0x3008498,0x3008534),(96831,0x3008a3c,0x3008a50),(96831,0x3008a88,0x3008b18),
        (78248,0x2a79ab4,0x2a79acc),(78248,0x2a79b48,0x2a79bf4),
        (71007,0x283f32c,0x283f348),(71007,0x283f3d0,0x283f424),
        (71006,0x283f274,0x283f298),(71005,0x283f098,0x283f0bc),
        (70984,0x283de78,0x283deac),(70984,0x283dec4,0x283df48),
        (96828,0x3008608,0x3008620)],
    'receiver gates, ordinary HP path and first store': [
        (66670,0x267bae8,0x267bb28),(66670,0x267bb40,0x267bc60),
        (66672,0x267c220,0x267c25c),(77698,0x2a53090,0x2a530dc),(66714,0x267fa2c,0x267fa60),(66713,0x267f7b4,0x267f800),
        (66670,0x267bc74,0x267bd00),(66670,0x267be0c,0x267be28),
        (82236,0x2bbf018,0x2bbf02c),(66688,0x267d444,0x267d4dc),
        (66688,0x267d5dc,0x267d63c),(66688,0x267d6f8,0x267d71c),
        (66688,0x267d81c,0x267d85c),(66440,0x266d5f4,0x266d624),
        (66630,0x2677f40,0x2677f54),(66630,0x2678008,0x267802c),
        (66630,0x267803c,0x26780b8),(66630,0x26781b8,0x26781cc),
        (66630,0x2678504,0x267857c),(66439,0x2669b50,0x2669b60)]}


def prior(v):
    need(sha((TOOLS/'verify_crossbow_hit.py').read_bytes())==PINS['verifier'], 'previous verifier changed')
    for name in ('branches.txt','evidence.json'):
        need(sha((PRIOR/name).read_bytes())==PINS[name], 'previous evidence changed: '+name)
    old=json.loads((PRIOR/'evidence.json').read_bytes())
    need(config(v.meta)==old['assets'], 'frozen configuration does not reproduce')
    facts,branches=native(v)
    need(facts==old['native'] and sha(branches.encode())==PINS['branches.txt'], 'previous native evidence does not reproduce')
    return old['assets']['entries']


def type_row(m, tid):
    return struct.unpack_from('<17I8H2I', m.data, m.types[tid]['offset'])


def virtual(v, tid, slot, mid):
    m=v.meta; t=type_row(m,tid); off=m.header[36]+4*(t[14]+slot)
    encoded=struct.unpack_from('<I',m.data,off)[0]
    need(slot<t[22] and encoded==0x60000001+mid*2, 'wrong virtual entry')
    need(struct.unpack_from('<H',m.data,m.methods[mid]['offset']+28)[0]==slot,'wrong declaring slot')
    return dict(concrete=m.types[tid]['name'],slot=slot,id=mid,method=v.rows[mid][1],va=hex(v.rows[mid][0]),metadata_offset=off)


def enum(m, tid, name, value):
    t=m.types[tid]; f,=[f for f in m.fields[t['field_start']:t['field_start']+t['field_count']] if f['name']==name]
    off=m.defaults[f['id']]['offset']; need(value<64 and m.data[off]==2*value,'enum value mismatch')
    return dict(name=t['name']+'.'+name,value=value,encoded_at=off,encoded_byte=hex(m.data[off]))


def generic_list(v):
    # The two load slots hold METHOD_REF usages: methodspec -> definition and
    # declaring generic instantiation -> Il2CppType for the ActionNode class.
    m=v.meta; result=[]
    for got,mid,name in ((0xc68b990,251569,'Add'),(0xc621798,251572,'AddRange')):
        cell=v.ptr(got); tag=v.ptr(cell); ix=(tag & 0x1fffffff)>>1
        need(tag>>29==6 and tag&1 and ix<v.ptr(0xc40bb18),'method usage')
        va=v.ptr(0xc40bb20)+ix*12
        got_mid,inst_idx,method_inst=struct.unpack_from('<iii',v.data,v.offset(va,12))
        q=m.methods[mid]; typ=m.types[q['type_id']]
        need((got_mid,inst_idx,method_inst)==(mid,6964,-1) and typ['namespace']=='System.Collections.Generic' and typ['name']=='List`1' and q['name']==name,'List method spec')
        inst=v.ptr(v.ptr(0xc40baf0)+inst_idx*8); arg=v.ptr(v.ptr(inst+8))
        need(v.ptr(inst)==1 and arg==v.ptr(v.ptr(0xc40bb10)+m.types[13553]['type_index']*8) and v.ptr(arg)==13553 and v.data[v.offset(arg+10,1)]==0x12,'list element is not ActionNode reference class')
        result.append(dict(got=hex(got),usage_cell=hex(cell),usage=hex(tag),spec_index=ix,spec_va=hex(va),class_inst=inst_idx,method_id=mid,resolved='List<ActionNode>.'+name))
    return result


def preprocess_table(v):
    m=v.meta; t=type_row(m,14077); iface=m.types[13547]; got=0xc642960; tag=v.ptr(v.ptr(got))
    need(tag==0x20000001+2*iface['type_index'] and t[23]==1 and struct.unpack_from('<I',m.data,m.header[34]+4*t[13])[0]==iface['type_index'],'ApplyDamage not bound to tested damage/heal source interface')
    # Pair every declared preprocess method in the local switch with the branch
    # encoded at its landing pad. This checks the unknown metadata word as a
    # dispatch discriminator in this switch, not as a general layout rule.
    cases={}
    for typ in m.types:
        ix=typ['unknown_word_64']-0xa0b
        if not 0<=ix<=32: continue
        matches=[q for q in m.methods[typ['method_start']:typ['method_start']+typ['method_count']] if q['name']=='PreprocessForProjectile']
        if not matches: continue  # inherited implementation (no new case)
        q,=matches; expect=v.rows[q['id']][0]; at=0x99dbc01+ix; byte=v.data[v.offset(at,1)]
        dest=0x2552c0c+byte*4; pc=dest+12; word,=struct.unpack('<I',read_code(v,pc,4)[0]); disp=(word&0x3ffffff);disp=(disp^0x2000000)-0x2000000
        need(ix not in cases and word>>26==37 and pc+4*disp==expect,'preprocess switch target mismatch')
        cases[ix]=dict(tag=hex(ix+0xa0b),byte=byte,landing=hex(dest),bl=hex(pc),method_id=q['id'],callee=v.rows[q['id']][1])
    need(sorted(cases)==list(range(33)) and cases[0]['method_id']==96835,'missing ApplyDamage case')
    return dict(interface=iface['name'],interface_type_index=iface['type_index'],cast_token=hex(tag),table='0x99dbc01',coherent_cases=len(cases),crossbow=cases[0],table_sha256=sha(v.data[v.offset(0x99dbc01,33):v.offset(0x99dbc01,33)+33]))


def excerpt(v):
    records=[]; lines=['; virtual address, A64 uint32, static operand view; register 31 = SP/ZR as encoded; .word = not decoded.']; h=hashlib.sha256()
    extra={0x10000089:'adr x9, PC+16',0x38686baa:'ldrb w10, [x29, x8]',0x8b0a0929:'add x9, x9, x10, lsl #2',0x5a9f0013:'csinv w19, w0, wzr, eq',0x520002d7:'eor w23, w22, #1',0x2a000328:'orr w8, w25, w0',0x2a170108:'orr w8, w8, w23',0x12000117:'and w23, w8, #1'}
    for topic,windows in WINDOWS.items():
        for mid,lo,hi in windows:
            a,e,label=v.span(mid);need(a<=lo<hi<=e,'window outside method '+label)
            data,src=read_code(v,lo,hi-lo);h.update(struct.pack('<III',mid,lo,hi)+data)
            records.append(dict(topic=topic,id=mid,method=label,lo=hex(lo),end_exclusive=hex(hi),sha256=sha(data),source=src));lines.append(f'\n; {topic}: {mid} {label} [{lo:#x}, {hi:#x})')
            for j,(w,) in enumerate(struct.iter_unpack('<I',data)):
                pc=lo+4*j; asm=extra.get(w,decode(w,pc,v.symbols).strip());lines.append(f'{pc:08x} {w:08x}  {asm if asm!="." else ".word"}')
    return records,h.hexdigest(),'\n'.join(lines)+'\n'


def fixtures():
    # Hand-supplied attributes / computed modifier value. No game/formula simulation.
    # Missing owner OUTSIDE the node skips preprocessing; it does not reset an old cache.
    def populate(old,owner_at_preprocess): return old if owner_at_preprocess is None else owner_at_preprocess
    def calculate_route(cache,source_at_hit):
        if source_at_hit is not None: return ('source',source_at_hit)
        return ('no-attempt',None) if cache<0 else ('no-source',cache)
    for old,owner,hit,want in [(-1,120,None,('no-source',120)),(-1,0,None,('no-source',0)),(-1,None,None,('no-attempt',None)),(75,None,None,('no-source',75)),(-1,120,160,('source',160))]:
        need(calculate_route(populate(old,owner),hit)==want,'cache fixture')
    # Two event lists copying references model only the identified AddRange relation.
    node={'cache':populate(-1,120)}; registered=list([node]);node['cache']=populate(node['cache'],180)
    need(registered[0]['cache']==180,'not a per-projectile deep copy')
    def store(hp,maximum,modifier_value,alive=True,cancelled=False):
        if not alive or cancelled:return None
        return min(maximum,max(0,hp-max(0,modifier_value)))
    need(store(100,100,25)==75 and store(100,100,0)==100 and store(100,100,25,False) is None and store(100,100,25,cancelled=True) is None,'ordinary target fixture')
    return {'cache':['fresh -1, owner ATK=120, then source null -> no-source using 120','owner ATK=0 -> cache=0 passes negative sentinel check','fresh -1 + no owner at outer check -> -1 remains; no attempt','previous cache=75 + no owner at outer check -> remains 75, not unconditionally reset','owner ATK=120, hit-time source ATK=160 -> source path, not cached 120','same action reference sampled again with 180 -> earlier list sees 180'],
            'hp':['synthetic independent input, NOT an ATK-to-damage calculation: hp=maxHp=100, modifier.value=25, hp target, MINUS, no ES/flags/cancellation, nonlethal -> first HP store 75','same with value=0 -> store can leave HP unchanged','target not alive, or already cancelled -> no store through this path']}


def main():
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group();g.add_argument('--out',type=Path);g.add_argument('--compare',type=Path);args=p.parse_args()
    v=Native(); assets=prior(v);m=v.meta
    atktype,=[t for t in m.types if t['type_index']==39927]; enums=[enum(m,atktype['id'],'ATK',1),enum(m,10735,'HP',0),enum(m,10733,'MINUS',2)]
    virt=[virtual(v,t,s,i) for t,s,i in [(13118,46,90822),(13118,66,63106),(14077,8,96835),(11347,40,75827),(11347,131,77698),(11347,124,66688),(11347,111,66630),(12014,208,82236)]]
    records,digest,asm=excerpt(v)
    need(digest=='7a4f857ebe4a23dc027f4cb8acaf31b22baafc023cd70c913c75e5adbf84ed6d', 'reviewed cache/HP windows changed')
    # Ordinary mode has a metadata binding and a candidate default-handler block;
    # do not use protected raw table data to claim which path a real level ran.
    table=0x99ddebb; raw=v.data[v.offset(table,8):v.offset(table,8)+8]
    need(m.types[12014]['unknown_word_64']==0x9a5 and raw.hex()=='2354c8990029f9ab','default mode table changed')
    report=dict(scope='冻结 CN 78.0；已创建的普通弩手弩弹，默认动作无替换、无热更覆盖。接前证据，只读；非实机记录。',
        conclusion='是缓存，不是“_useCachedAtkOnly=0 所以没有缓存”。在有有效 owner 的普通弹初始化中，ApplyDamage 构造时 FP(-1) 已被该 owner 此时的 Entity.get_atk 写回覆盖。之后 source 变为 Unity null 不会在 Execute 重新采样或把字段清为 -1；目标有效且命中时缓存非负就走 CalculateDamageByAtkNoSource。若缓存<0 则拒绝。',
        timing='RangedAttack.CreateProjectile 取 ability.owner -> BattleController.CreateProjectile -> Projectile.Init（共同入口 0x2852edc；普通与逻辑/图形分支不同），在初始化内部 0x285319c 调 ActionController.Init；ev=0 经 RangedAttack.GetProjectileActions 先把当前 m_actions(+0x200) 交给槽66 Ability.PreprocessActionsForProjectile，再返回该列表供 RegisterActions。不是碰撞、到达或 Execute 才填。图形分身不作为伤害凭据。',
        sample='Ability.PreprocessActionsForProjectile 再取传入能力的 owner(0x2552a54)，通过 Unity != null、列表非空、IDamageOrHealSourceNode 类型筛选后，以 owner 作 x1(0x2552c10) 调 ApplyDamage.PreprocessForProjectile。后者调 Entity.get_atk(0x3008d7c) -> Attributes.GetValue(ATK=1)，0x3008db0 写入该节点+0x28。采的是当时的实体属性，不是配置表裸 ATK、目标防御后的伤害或扣血值。',
        sentinel='新节点 0x3008900 初始化 FP(-1)。外层 owner 已为 Unity null 时 0x2552a80 跳过整个预处理，保留原字段（新节点仍 -1；旧节点不能武断判 -1）。若单独给节点的内层方法空来源，则其 0x3008da0..db0 写 -1。这两条不是同一分支。命中时先检目标，再检来源与缓存，绝不把“来源死亡”直接等同于 Unity-null。',
        lifetime='List<ActionNode>.AddRange 从能力列表复制引用至各弹 event list，不是深复制 ApplyDamage。普通配置没有给每弹创建新的缓存槽；单次采样后无重采/替换时就是发射初始化时的 ATK；若同一能力又预处理同一节点，较早弹也可能读到更新的字段。DeliverPreprocessPara 也有显式写点，不能外推任何情形都保留同一数值。',
        modifier='无来源构造仍以 target 和 AttackInfo 进 BattleFormula.CalculateDamage。其结果进 Modifier.NewDamageModifierAfterCalculate：targetType=HP(0)，deltaType=MINUS(2)，source=null。默认 finalDelta 将非负 modifier.value 乘 -1；不要把 cacheAtk 直接当 finalDelta。',
        null_source_hooks='Entity.ApplyModifier 读 modifier.source；为空时 0x267bbe4/0x267bc48 跳过来源上的 OnOutputModifier、OnBeforeTargetApplyModifier，不跳过受方 _OnApplyingModifier。Character 的 131 槽落到 Unit.OnTakeDamage -> Entity.OnTakeDamage。其 _VerifyAbilityDamageMiss 对 Unity-null modifier.source 在 0x267f7e8..7fc 返回 false，不因“无来源”本身触发 0x267fa5c 的 miss 取消；不排除其他取消原因。',
        hp_write='给普通 Character、非致死、ES=0、无取消/保护/处理器改值，且游戏模式许可的 HP/MINUS 判例：Entity.ApplyModifier 的 0x267bafc 先拒绝 !alive；0x267bb24/0x267bc24 等可拒绝取消。成功经槽124 Entity.DoApplyModifier；targetType=0，负 finalDelta 且 ES=0，shared flag 8 未置位，0x267d848 加当前 HP，0x267d854 调 Entity.set_hp。槽111 Entity.SetHpInternal(value,false,false,false) 在 0x267801c..28 可再次拒绝非 alive；maxMinusHp=0、非不死、0<新HP<=maxHp 时，0x2678574 Clamp 后 0x2678578 STR X0,[X19,#0x40] 才是这个判例首个 HP 字段实写。Entity.get_hp 的 0x2669b50 独立从同一偏移读取。字段写入和数值下降不同。',
        gap='要判具体一箭：先缺该发注册时 owner 的实际 ATK、命中前同一节点是否被重采/替换、命中时 source/target 解析值；没有战斗实例输入。对给定这些值的静态 HP 正路径，普通局实际 gameMode、回调/取消值并未从关卡绑定。另有明确静态缺口：ApplyModifier 的 default-mode 快速分派依赖 0x99ddebb；冻结文件原字节不能作为可信跳表（按 0x9a5 的首字节直译会落入另一调用的参数块）。已核实 DefaultGameMode 的元数据实现、其返回 true 的基线体、许可出口和之后的 HP 存储，但不把这些说成已还原该跳表或某关必走。',
        previous_sha256=PINS,apk_entries=assets,virtual_dispatch=virt,enums=enums,generic_methods=generic_list(v),preprocess_dispatch=preprocess_table(v),
        unresolved_mode_table=dict(va=hex(table),raw_file_bytes=raw.hex(),raw_first_destination=hex(0x267bcb8+4*raw[0]),candidate_default_block='0x267bcb8'),
        fixtures=fixtures(),window_count=len(records),windows_sha256=digest,windows=records,
        reproduce='从项目根运行 python -I -S -B tools/verify_crossbow_cache_hp.py --compare runs/2026-11-18-projectiles/crossbow-cache-hp；--out 只允许创建新目录。')
    output={'evidence.json':(json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode(),'branches.txt':asm.encode()}
    if args.out:
        args.out.mkdir(parents=True,exist_ok=False)
        for name,data in output.items(): (args.out/name).write_bytes(data)
    if args.compare:
        for name,data in output.items():need((args.compare/name).read_bytes()==data,'mismatch: '+name)
    print(f'PASS: {len(records)} spans; 33 switch targets; Add/AddRange bound; cache and HP fixtures; {digest}')


if __name__=='__main__': main()
