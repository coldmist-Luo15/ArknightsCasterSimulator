"""CN V079 action order, chain selector clock and mark-before-damage evidence."""
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from arkengine.caster_prefabs import caster_prefab_evidence
from arkengine.opening_scene import PinnedTables
from tools.v079_instructions import check_sites
from tools.verify_mystic_rounding import LIB, DIGEST


def verify():
    image=LIB.read_bytes()
    if hashlib.sha256(image).hexdigest()!=DIGEST:
        raise ValueError("国服V079原生库摘要不符")
    sites={
        "Character.OnTick 先更新 Buff 容器再更新 SP，最后 Tick 当前技能":{
            0x2aeaf90:"bl #0x2b52eac",0x2b52f34:"bl #0x275ce70",
            0x275cf54:"bl #0x26f3b70",0x275cfac:"bl #0x275d094",0x2aeb208:"b #0x29d7cf4"},
        "CastSkill.DoCast 无触发器时跳过目标引用检查":{
            0x29e4fa8:"ldrb w8, [x19, #0x12e]",0x29e4fb4:"ldr x21, [x19, #0x120]",
            0x29e4fd0:"bl #0x9b4115c",0x29e4fd4:"tbz w0, #0, #0x29e502c"},
        "CastSkill.get_canCastCheck 无触发器时取基类非吟唱分支":{
            0x29e447c:"ldr x20, [x19, #0x120]",0x29e44a0:"tbz w0, #0, #0x29e44e0",
            0x29e44d0:"ldr x9, [x8, #0x210]",0x29e44f0:"b #0x29d7a2c",0x29d7a88:"bl #0x29d5580"},
        "Projectile.OnTick 按组件数组下标更新":{
            0x2938a5c:"ldr x8, [x20, #0x150]",0x2938a80:"ldr x21, [x8, x25, lsl #3]",
            0x2938b10:"ldp x9, x2, [x8, #0x190]",0x2938b14:"blr x9",0x2938b1c:"add x25, x25, #1"},
        "来源引用失效时在雷暴组件更新前停止弹体":{
            0x29389f4:"ldr x9, [x8, #0x3e0]",0x2938a00:"tbz w0, #0, #0x2938a5c",
            0x2938a0c:"ldp x0, x1, [x20, #0x100]",0x2938a14:"bl #0x661d7b8",
            0x2938a18:"tbnz w0, #0, #0x2938a5c",0x2938a58:"b #0x29357f8"},
        "ChainLightningHitBehaviour 沿父类计时再选目标":{
            0x2e08c74:"bl #0x2e4992c",0x2e477bc:"ldrb w2, [x21, #0x38]",
            0x2e477cc:"bl #0x3e385a4",0x2e49b04:"ldrb w2, [x19, #0x44]",
            0x2e49b10:"bl #0x3e389a8",0x2e49b14:"tbz w0, #0, #0x2e49b94",
            0x2e49b30:"ldr x9, [x8, #0x250]",0x2e49b90:"blr x9",
            0x2e07ff8:"bl #0x2e47f50",0x2e08008:"bl #0x2e081cc"},
        "每目标先设置跳跃倍率，挂载天赋，再执行伤害动作":{
            0x2e08540:"bl #0x2945620",0x2e085e0:"blr x9",0x2e4a054:"b #0x29365ac",
            0x2939038:"bl #0x29499d8",0x2949adc:"bl #0x2949b38",0x2949b2c:"bl #0x262b8b0",
            0x2949b30:"b #0x2949a3c",0x2949a60:"b #0x294a1fc",0x294a348:"bl #0x32f5f78"},
        "技能首靶按当前生命再按敌人仇恨":{
            0x2a57614:"adrp x8, #0xcb27000",0x2a57618:"ldr x8, [x8, #0x3d0]",
            0x2a57634:"mov w1, #0xf",0x2a57640:"bl #0x8c3d3f8",
            0x2a5a4fc:"bl #0x27480cc",0x2a5a524:"str x0, [x21]",
            0x2a5a548:"ldr x9, [x8, #0x440]",0x2a5a550:"blr x9",0x2a5a560:"str x8, [x19]"},
        "释放时读取目标根格":{
            0x2fb57c4:"ldr w8, [x19, #0x238]",0x2fb57d8:"add x9, x9, #0xcdb",
            0x2fb57e8:"add x10, x10, x11, lsl #2",0x2fb58b4:"ldr x9, [x8, #0x480]",0x2fb58bc:"blr x9",
            0x2fb58d8:"bl #0x276568c",0x2afd7b0:"ldr x0, [x19, #0x360]",
            0x2b0203c:"bl #0x2b56b7c",0x2b02058:"bl #0x28ded20",0x2b56bec:"b #0x4123058",
            0x4123108:"tst x8, #1",0x412310c:"fcsel d10, d0, d1, eq"}}
    proof=check_sites(image,sites,{0x2ae8000:0x50000,0x2938000:0x10000,0x2948000:-0x40000,
                                  0x2e48000:-0x40000,0x2e08000:0x10000,0x2a58000:0})
    hp_desc_delegate,=struct.unpack_from("<Q",image,0xcb273d0-4096)
    assert struct.unpack_from("<Q",image,hp_desc_delegate-4096)==((3<<29)|(75956<<1)|1,)
    assert 0x2fb57f4 + 4*image[0x9d87cdb + (3-1)] == 0x2fb588c
    t=PinnedTables()
    ev=caster_prefab_evidence(t,"char_472_pasngr",3,module_id="uniequip_003_pasngr",module_level=3)
    ranged,=(c["fields"] for c in ev["skill"]["components"] if c["script"]=="RangedAttack")
    assert ranged["_projectileDestination"]==3 and ranged["_emitToInputPosWhenTargetIsInvalid"]
    sources=[]
    for p in ev["projectiles"]["projectile_chr_pasngr_s3"].values():
        picker,=[r for r in p["components"] if r["script"]=="RandomSelector"]
        selector,=[r["fields"] for r in p["components"] if r["script"]=="SequenceGroupSelector"]
        assert picker["id"]==selector["_firstOrderSelector"]["m_PathID"] and picker["fields"]["_selectNum"]==1
        parts=[c for c in p["components"] if not c["path"] and c["type"]=="MonoBehaviour"]
        classes=[c["script"] for c in parts]
        assert classes.index("AttachToTarget")<classes.index("ChainLightningHitBehaviour")
        timer=parts[classes.index("ChainLightningHitBehaviour")]["fields"]
        move=parts[classes.index("AttachToTarget")]["fields"]
        life=parts[classes.index("SimpleProjectile")]["fields"]
        assert timer["_waitFirstPeriod"] and timer["_firstPeriod"]==-1 and timer["_intervalBbKey"]=="interval"
        assert timer["_ignoreSmallEps"] and not timer["_selectTargetOnce"] and not timer["_onlyCheckHitWhenReachTarget"]
        assert move["_immediatelyReach"] and not move["_delayToStart"] and move["_delayTime"]==4.0
        assert life["_stopWhenSourceInvalid"]
        sources.append(p["source"])
    filt,create=ev["templates"]["pasngr_t_1"]["eventToActions"]["ON_BUFF_START"]
    assert filt["_condType"]=="GE" and create["_buff"]["templateKey"]=="pasngr_t_1[enhance]"
    assert ev["templates"]["pasngr_t_1[enhance]"]["eventToActions"]["ON_TAKE_DAMAGE"][-1]["$type"].split(",")[0].endswith("+DamageScale")
    x=caster_prefab_evidence(t,"char_472_pasngr",1,module_id="uniequip_002_pasngr",module_level=3)
    eq,=x["equipment"].values()
    talent,=[r["fields"] for r in eq["components"] if r["script"]=="Talent"]
    ability,=[r["fields"] for r in eq["components"] if r["script"]=="PassiveBuffAbility"]
    buff,=ability["_buffs"]
    assert not talent["_attachInDummy"] and buff["waitFirstTriggerInterval"] and buff["firstTriggerInterval"]==-1
    assert abs(buff["triggerInterval"]-.2)<1e-7 and buff["blackboard"][0]["valueStr"]=="x-5"
    switch,=x["templates"][buff["templateKey"]]["eventToActions"]["ON_BUFF_TRIGGER"]
    assert switch["_conditionNode"]["$type"].split(",")[0].endswith("+CheckHasEnemyInRange")
    remove,=switch["_succeedNodes"]
    assert remove["_buffKey"]==switch["_failNodes"][-1]["_buff"]["buffKey"]
    assert switch["_failNodes"][-1]["_buff"]["attributes"]["attributeModifiers"][0]["attributeType"]=="SP_RECOVERY_PER_SEC"
    return dict(lib_sha256=DIGEST,projectiles=sources,checked_instructions=proof)


if __name__=="__main__":
    print(json.dumps(verify(),ensure_ascii=False,indent=2))
