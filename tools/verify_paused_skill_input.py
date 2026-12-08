"""Check the ordinary V079 squad, operation queue and Ebenholz S3 fixed-update boundary."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.opening_scene import PackageTables, bundle_environment
from tools.v079_instructions import check_sites
from tools.verify_mystic_rounding import DIGEST, LIB


def verify():
    image = LIB.read_bytes()
    assert hashlib.sha256(image).hexdigest() == DIGEST
    tables = PackageTables()
    stages = tables.read("excel/stage_table.json")
    stage = "act28side_ex07"
    assert stages["stages"][stage]["code"] == "CV-EX-7" and stage not in stages["actCustomStageDatas"]
    raw, source = tables.verified_bundle("battle/prefabs/[uc]skills.ab")
    root = bundle_environment(raw).container["dyn/battle/prefabs/[uc]skills/skchr_ebnhlz_3.prefab"].deref()
    parts = [root.assets_file.objects[r["component"]["m_PathID"]].read_typetree()
             for r in root.read_typetree()["m_Component"]]
    ability, = (a for a in parts if "_waitForCasting" in a)
    controller, = (a for a in parts if "_playSkillBeginAnim" in a)
    fields = {k:ability[k] for k in ("_waitForCasting","_waitForAttackEvent","_interuptIfTargetDead","_preDelay")}
    assert tuple(fields.values()) == (1,0,0,0) and not controller["_playSkillBeginAnim"]
    assert [b["buffKey"] for b in ability["_buffs"]] == ["ebnhlz_s_3","ebnhlz_s_3[mode]"]

    sites = {
        "ordinary_squad_start": {
            0x385f938:"add x0, sp, #0x540", 0x385f93c:"mov w2, #0x2a8", 0x385f940:"mov w1, wzr",
            0x385f970:"bl #0x1de53c0", 0x38607b4:"bl #0x1de5c50", 0x38607cc:"bl #0x48ee240",
            0x38607d0:"tbz w0, #0, #0x38607dc", 0x38607d8:"strb w8, [sp, #0xa98]",
            0x48ee318:"ldr w8, [x8, #0x10]", 0x48ee324:"mov w8, #9", 0x3862164:"bl #0x47e28a8",
            0x47e297c:"bl #0x47e29e8", 0x47e2af8:"add x21, x21, #8", 0x47e2b08:"bl #0x1de5c50",
            0x47e2b98:"add x0, x8, #8", 0x47e2b9c:"bl #0x1de5c50"},
        "accepted_response_copies_metadata": {
            0x661a878:"ldr x21, [x1, #0x10]!", 0x661bbbc:"ldr x1, [x8, #0x268]",
            0x661bbc0:"ldr x2, [x8, #0x270]", 0x661bbd4:"bl #0x7cb966c",
            0x661bbf0:"stur q0, [x9, #0xff]", 0x661bbf4:"str x8, [sp, #0xf08]",
            0x661bdf4:"bl #0x1de5c50", 0x661be04:"cbz x8, #0x661bf8c", 0x661bfd4:"bl #0x262311c",
            0x26adba0:"add x0, x21, #0x290", 0x26adba8:"bl #0x7cb969c", 0x26adbdc:"bl #0x267eaa0",
            0x267eb30:"ubfx x0, x20, #8, #1", 0x267eb38:"bl #0x266a4cc",
            0x266a550:"strb w19, [x9, #0x10]", 0x266a4bc:"ldrb w0, [x9, #0x10]"},
        "operation_delivery": {
            0x2692b90:"mov w2, wzr", 0x2692b9c:"bl #0x26a734c", 0x2692ba8:"str x20, [x19, #0x118]",
            0x268faa8:"ldr x20, [x19, #0x118]", 0x268fab8:"bl #0x266a444", 0x268fac4:"strb w8, [x20, #0x10]",
            0x338873c:"bl #0x267fd3c", 0x3388888:"bl #0x267fd3c", 0x267ff4c:"bl #0x26a7908",
            0x26a79cc:"cbz w8, #0x26a7a24", 0x26a7a18:"bl #0x7f11ce4", 0x26a7a2c:"bl #0x26a7600",
            0x26a76fc:"b #0x2681f10", 0x2682090:"b #0x2ae21dc", 0x267e300:"bl #0x268f258",
            0x268f314:"b #0x26a7a50"},
        "pause_and_ability": {
            0x267562c:"fmov s0, wzr", 0x267564c:"bl #0x9b4c368", 0x26927f4:"b #0x2cf3b50",
            0x2cf3bec:"br x2", 0x267e270:"bl #0x29328c0", 0x267e4d8:"bl #0x2932b48",
            0x26886fc:"tbz w0, #0, #0x2688768", 0x268873c:"bl #0x26971a0", 0x2688778:"bl #0x9b42918",
            0x2fc5538:"cbz w8, #0x2fc5560", 0x2fc5540:"bl #0x2ff6ee8", 0x2ff7698:"tbz w0, #0, #0x2ff76c8",
            0x2ff76cc:"cbz w8, #0x2ff7758", 0x2ff7788:"bl #0x2695760", 0x26965f4:"csinc w8, w0, wzr, gt",
            0x26965fc:"b #0x269661c", 0x269663c:"ldr x1, [x8]", 0x2696640:"str x1, [x19, #0x18]!",
            0x2625528:"bl #0x9b47608", 0x2625538:"str x19, [x8]", 0x2fc4db8:"b #0x2fc4dbc",
            0x2fc4f88:"bl #0x2750434", 0x29ea0d0:"ldr x9, [x8, #0x3f0]", 0x2fc43e0:"bl #0x2750f3c"},
        "lin_begin_and_mode_wait_for_fixed_update": {
            0x29dc03c:"bl #0x2695428", 0x29dc070:"bl #0x29d8ff0", 0x2695c44:"ldp w9, w8, [x19, #0x24]",
            0x2695c54:"cmp w8, w9", 0x2695c5c:"b.lt #0x2695cc8", 0x2695ccc:"ldr x20, [x20, #0x5c0]",
            0x2695ce8:"ldr x1, [x8]", 0x2695cec:"str x1, [x19, #0x18]!", 0x2fc5564:"ldr x20, [x20, #0x5c0]",
            0x2fc5584:"ldr x1, [x8]", 0x2fc5588:"str x1, [x0, #0x18]!"},
    }
    slices = {0x3388000:0x10000,0x6618000:-0x30000,0x2668000:0x50000,0x2688000:0x10000,0x29e8000:0x50000}
    verified = check_sites(image, sites, slices)

    # The generic response handler is absent from the nongeneric module's list of method pointers.
    # RO sections use VA=file offset here. The data PT_LOAD containing both registrations uses VA=offset+4096.
    def data_word(va):
        return struct.unpack_from("<Q",image,va-4096)[0]
    assert data_word(0xc898c90) == 300839 and data_word(0xc898c98) == 0xa118124
    pos = 0xa118124 + 12*226895
    stored = pos + 0x30000  # V079 remaps this 16 KiB read-only block.
    spec = struct.unpack_from("<III",image,stored)
    assert tuple(v^0x18181818 for v in spec) == (34525,0xffffffff,75)
    assert data_word(0xc898c78) == 0xa4896f8
    assert struct.unpack_from("<IIII",image,0xa7b54b8) == (226895,207382,36791,0xffffffff)
    assert data_word(0xc516f10) == 0xc6f03b0 and data_word(0xc6f03b0+8*207382) == 0x661a510
    db_path = LIB.parents[3]/"native-index/symbols.sqlite"
    with sqlite3.connect(db_path.resolve().as_uri()+"?mode=ro",uri=True) as db:
        # For value types IL2CPP's field offsets include a 16-byte boxed object header.
        table = data_word(0xc898ca8)
        assert table == 0xcbe6800
        offsets = {}
        for typ, expected in ((5717,{"gameModeMeta":0x258}),(9950,{"gameModeMeta":0x290}),
                              (9947,{"modeType":0,"isDeterministic":1})):
            pointer = data_word(table+8*typ)
            names = db.execute("select name from fields where type_id=? order by id",(typ,))
            for i,(name,) in enumerate(names):
                if name not in expected:
                    continue
                address = pointer+4*i
                if typ==5717:
                    offset, = struct.unpack_from("<I",image,address-0x30000)
                    offset ^= 0x18181818
                else:
                    offset, = struct.unpack_from("<I",image,address)
                assert offset-16 == expected[name]
                offsets[f"{typ}.{name}"] = offset-16
        def method(i):
            return db.execute("select t.name||'.'||m.name from methods m join types t on t.id=m.type_id where m.id=?",
                              (i,)).fetchone()[0]
        assert method(34525) == "BattleStartController._ProcessStartBattleSucceed"
        for got, target in ((0xcb0fd30,"Nullable`1..ctor"),(0xca8adb0,"Nullable`1.get_Value")):
            tag = data_word(data_word(got))
            assert tag >> 29 == 6
            index = (tag & 0x1fffffff) >> 1
            mid, inst, args = struct.unpack_from("<iii", image, 0xa118124+12*index)
            assert (method(mid),inst,args) == (target,12601,-1)
        override = [r[0] for r in db.execute("select t.name from methods m join types t on t.id=m.type_id "
                                               "where m.name='OverrideInParams' order by t.name")]
        assert override == ["IPlugin","RoguelikeBattleStartControllerPlugin","SandboxV2BattleStartControllerPlugin",
                            "SandboxV2RacingBattleStartPlugin","SandboxV3BattleStartControllerPlugin"]
        assert method((data_word(data_word(0xcb3a6f0))&0x1fffffff)>>1) == "BattleController.OnTick"
    return dict(native_sha256=DIGEST, stage=stage, skill_resource=source, skill_fields=fields, instructions=verified,
                ordinary_squad=dict(game_mode_deterministic=False, stage_override_present=False,
                    unboxed_offsets=offsets, override_implementers=override, generic_response_method_spec=226895),
                unity_order_source="https://docs.unity3d.com/cn/2022.1/Manual/ExecutionOrder.html",
                boundary={"frozen_click":"普通编队的操作队列立即分派点击。部署、启动施放和增益附着拥有独立的时点。",
                    "activation":"启动需要一次 Unity 固定等待。若下一次 FixedUpdate 正常推进战斗，先完成该次物体更新，然后 OnSpellStart 附着加攻和切姿态。",
                    "lin_activation":"林的Skill_3_Begin等待8次固定恢复后扣除技力，ActiveBuffAbility再等待1次固定恢复后切姿态。前置动画长度及等待次数由verify_lin_skill.py读取资源并执行本版计数器。",
                    "stop":"持续技能的手动停止直接解除增益。下一次物体更新可读取普通攻击属性。",
                    "observation":"宏的解除暂停、选中、再次暂停会改变实际固定更新数。内部事件与原片首次可见姿态分别记录。"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    record = json.dumps(verify(),indent=2,ensure_ascii=False)+"\n"
    if args.out:
        args.out.write_text(record,encoding="utf-8")
    else:
        print(record,end="")
