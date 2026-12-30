"""核对 V079 炎爆同源灼伤的同优先级、实例换手及停止计时边界。"""
import hashlib
import json
from pathlib import Path

from arkengine.caster_prefabs import caster_prefab_evidence
from arkengine.caster_stage import run_caster_stage
from arkengine.fixed import ONE
from arkengine.ifrit_scorch import ScorchBurnGroup, scorch_definition
from arkengine.opening_scene import PinnedTables
from arkengine.volley_damage import _raw_f32
from tools.v079_instructions import check_sites
from tools.verify_mystic_rounding import DIGEST, LIB


def verify():
    image = LIB.read_bytes()
    assert hashlib.sha256(image).hexdigest() == DIGEST
    sites = check_sites(image, {
        "灼伤按触发时来源攻击力计算": {
            0x316da94:"bl #0x30e0768",0x316dcd0:"bl #0x9b4518c",0x316dcd8:"ldrb w8, [x20, #0x38]",
            0x316dcdc:"cbz w8, #0x316e040",0x316e050:"mov x0, x22",0x316e064:"bl #0x2b7ca08",
            0x2b7cafc:"bl #0x274cec8",0x2b7cb20:"bl #0x274cec8",0x316df90:"bl #0x275a25c"},
        "来源引用失效且没有缓存时跳过": {
            0x316db54:"bl #0x9b4518c",0x316db58:"tbz w0, #0, #0x316db94",0x316db60:"ldr x23, [x20, #0x68]",
            0x316db88:"bl #0x98a7bc0",0x316db90:"tbnz w0, #0, #0x316db10",0x316e4c0:"mov w0, #-1",
            0x316e4c8:"bl #0x98a7fd0",0x316e4cc:"str x0, [x19, #0x68]"},
        "灼伤触发重新解析 Buff 来源引用并填入动作上下文": {
            0x26dcd74:"mov w1, #2",0x26dcd80:"bl #0x26df51c",0x26df724:"bl #0x26e4efc",
            0x26e4ff0:"bl #0x26d8278",0x26e4ff4:"mov x1, x0",0x26e5000:"bl #0x271c038",
            0x26d82f4:"add x0, x19, #0x18",0x26d8304:"b #0x7e7b624",
            0x7e7b644:"bl #0x7e7b018",0x7e7b64c:"ldr x0, [x19]",
            0x7e7b210:"ldr w8, [x19, #8]",0x7e7b214:"cmp w0, w8"},
        "撤退分派与回收时清除编号": {
            0x26a76c4:"b #0x2681c10",0x2681d30:"ldr x6, [x8, #0xfd0]",0x2681d38:"mov w3, #1",
            0x2681d3c:"mov w1, wzr",0x2681d4c:"br x6",0x2ae2970:"mov w21, w3",0x2ae2978:"mov w22, w1",
            0x2ae2cb8:"mov w9, #6",0x2ae2cbc:"mov w10, #4",0x2ae2cc0:"csel w22, w10, w9, ne",
            0x2ae2cdc:"ldr x9, [x8, #0x890]",0x2ae2ce4:"blr x9",0x2ae6e50:"bl #0x275986c",
            0x2ae6e54:"tbz w0, #0, #0x2ae6f0c",0x2ae6f60:"b #0x27577a4",0x27578f0:"b #0x2cf68a0",
            0x2cf693c:"bl #0x275986c",0x27598d4:"cmp w19, #2",0x27598dc:"cmp w19, #5",0x27598ec:"cmp w19, #3",
            0x27598f4:"cmp w19, #8",0x2cf695c:"tbnz w8, #0, #0x2cf6970",0x2cf697c:"b #0x27579f0",
            0x2757a68:"b #0x26d70d8",0x26d712c:"b #0x49d2888",0x49d2934:"bl #0x8eab01c",
            0x49d296c:"b #0x49d25f0",0x8eab10c:"b #0x2aea9f0",0x2aeaaf4:"bl #0x2b52a20",
            0x2b52c40:"b #0x2759d1c",0x2759de4:"b #0x26d727c",
            0x26d72c8:"str wzr, [x19, #0x18]",0x26d8304:"b #0x7e7b624",0x7e7b214:"cmp w0, w8",
            0x7e7b644:"bl #0x7e7b018",0x7e7b654:"mov x0, xzr"},
        "队列撤退在对象更新后、协程前生效": {
            0x267e270:"bl #0x29328c0",0x267e300:"bl #0x268f258",0x268f314:"b #0x26a7a50",
            0x26a7ae8:"bl #0x26a7600",0x267e44c:"bl #0x2696c48"},
        "同源取键及加入覆盖组": {
            0x26daf74:"bl #0x2adc4b0", 0x26dafa0:"bl #0x98be2a0", 0x26dafac:"bl #0x26d7e7c",
            0x26e8a98:"bl #0x26e9920", 0x26e8aa4:"bl #0x26e7bf0",
            0x26e7b48:"ldr w8, [x8, #0x48]", 0x26e7b50:"str w8, [x19, #0x18]",
            0x26e7d4c:"ldr w9, [x20, #0x18]", 0x26e7d78:"ldrb w12, [x10, x9]",
            0x26e7e5c:"bl #0x7eef7f0", 0x26e7c84:"bl #0x26e8034"},
        "同优先级按递增实例编号排列，组内只启用首个未结束实例": {
            0x26df380:"add w1, w9, #1", 0x26df388:"bl #0x26d7f88", 0x26d9f70:"cmp w21, w0",
            0x26d9f74:"b.ne #0x26d9fa0", 0x26d9f7c:"bl #0x26d7f10", 0x26d9f88:"bl #0x26d7f10",
            0x26d9f98:"bl #0x9101520", 0x9101534:"cset w0, hi", 0x7eef91c:"blr x8",
            0x7eef924:"b.le #0x7eef9a8", 0x7eef92c:"add w21, w21, #1",
            0x26e80e4:"bl #0x26d98f4", 0x26e80ec:"mov w1, wzr", 0x26e80f4:"mov w1, #1",
            0x26e8100:"bl #0x26d95f8"},
        "同事件优先级的容器先到先更新，触发、扣持续、到期和接替顺序": {
            0x26e7798:"b.le #0x26e77e8", 0x26f3d88:"bl #0x26dfb60",
            0x26dfc50:"bl #0x26d9580", 0x26dfc54:"tbz w0, #0, #0x26dfce0",
            0x26dfca4:"ldp x9, x2, [x8, #0x190]", 0x26dfcd0:"ldp x9, x1, [x8, #0x1b0]",
            0x26dfcdc:"bl #0x26dccd8", 0x26dfd40:"bl #0x98a6e30", 0x26dfd48:"str x0, [x19, #0x88]",
            0x26dfd7c:"bl #0x26dd190", 0x26dd2e0:"b #0x26dce74", 0x26dcf28:"b #0x26dd0ec",
            0x26dd178:"bl #0x26e8034"}
    }, {0x26d8000:0, 0x26e8000:0x50000, 0x2758000:0, 0x7e78000:0x30000,
        0x2ae8000:0x50000, 0x8ea8000:-0x30000})
    tables = PinnedTables()
    evidence = caster_prefab_evidence(tables, "char_134_ifrit", 2)
    buff, board = scorch_definition(evidence)
    actions = evidence["templates"]["burn"]["eventToActions"]
    assert set(actions) == {"ON_BUFF_TRIGGER"}
    damage, = actions["ON_BUFF_TRIGGER"]
    assert (damage["_sourceType"], damage["_damageType"], damage["_atkScaleVar"], damage["_attackType"]) == (
        "SOURCE", "MAGICAL", "burn.atk_scale", "BUFF")
    assert not any(damage[key] for key in ("_baseOnHostAtk","_forceUseProjectileCachedAtk",
                                           "_getCachedAtkFromBlackboard","_noSource"))
    step = int(tables.fixed_timestep() * ONE)
    duration = (_raw_f32(board["duration"]) + step - 1) // step
    cases = []
    for attached, expected in (([100], [130,160,190]), ([100,187], [130,160,190,220,250]),
                               ([100,140], [130,160,190,220]), ([100,110,120], [130,160,190]),
                               ([100,191], [130,160,190,221,251,281])):
        group = ScorchBurnGroup(duration, _raw_f32(buff["triggerInterval"]))
        ticks = []
        for frame in range(100, max(attached) + duration + 1):
            ticks.extend([frame] * group.tick(frame, step))
            if frame in attached:
                group.attach(frame)
        assert ticks == expected and not group.expirations, (attached, ticks)
        cases.append(dict(attached=attached, ticks=ticks))
    request = json.loads((Path(__file__).resolve().parents[1]/"examples/SK-3-ifrit-s2-x.json").read_bytes())
    # The shared animation clock now repeats every 83 frames, not 81.
    # Keep the historical F741 input as the non-overlap control. At F743
    # the next attack has a charge and overlaps the first burn again.
    request["actions"][0].update(row=2, col=4, direction="UP")
    control = run_caster_stage(tables, request)
    target = "w0-f2-a3-n0"
    hits = [(e["frame"], e["kind"]) for e in control["events"]
            if e.get("target") == target and e["kind"] in {"attack_hit", "ordinary_attack", "burn_tick"}]
    assert hits == [(3841, "attack_hit"), (3871, "burn_tick"), (3897, "ordinary_attack"),
                    (3901, "burn_tick"), (3931, "burn_tick")], hits
    request["actions"][0]["frame"] = 743
    result = run_caster_stage(tables, request)
    key = "w0-f2-a3-n0"
    events = [e for e in result["events"] if e.get("target") == key]
    second = [e for e in events if e["frame"] == 3926]
    assert [e["kind"] for e in second] == ["burn_waiting","attack_hit"] and second[-1]["hp_after_q32"] == 0
    assert second[0]["active_expires"] == 3934
    assert [e["frame"] for e in events if e["kind"] == "defense_delta"] == [3843]
    assert [e["frame"] for e in events if e["kind"] == "burn_tick"] == [3873,3903]
    assert result["stop"] == "stage_defeat" and result["through_frame"] > 3926
    eyja=dict(operator="艾雅法拉",skill=2,module="Y")
    support=[dict(operator_id="char_180_amgoat",frame=3872,row=2,col=6,direction="RIGHT"),
             dict(operator_id="char_180_amgoat",kind="withdraw",phase="after_tick",frame=3880)]
    mixed=run_caster_stage(tables,dict(request,end_frame=3970,squad=[*request["squad"],eyja],
                                     actions=[*request["actions"],*support]))
    burn_attack=[(e["frame"],e["source_attack_q32"]) for e in mixed["events"] if e.get("target")==key and
                 e["kind"]=="burn_tick"]
    assert burn_attack==[(3873,5415610146176),(3903,4668629450752)]
    return dict(library_sha256=DIGEST, native_site_count=sum(map(len, sites.values())), clocks=cases,
                sk3=dict(target=key, non_overlap_control=hits, deployment=743, stop=result["stop"], events=events,ally_aura_burn_attack=burn_attack),
                native_limit="0x9d80b86 的受保护 DEFAULT 跳表项未独立解码；分组策略据资源枚举、组内代码及公开机制说明交叉判读。")


if __name__ == "__main__":
    print(json.dumps(verify(), ensure_ascii=False, indent=2))
