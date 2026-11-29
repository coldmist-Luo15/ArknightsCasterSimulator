"""核对 V079 黑钢过载的单体属性、到期回调、夺能顺序和路线等待时钟。"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.blacksteel_threats import _energy_rules
from arkengine.fixed import ONE
from arkengine.lin_interactions import AXE
from arkengine.opening_scene import PinnedTables, load_opening_scene
from arkengine.vent_motion import _overload
from tools.verify_mystic_rounding import LIB, DIGEST
from tools.v079_instructions import check_sites


def verify():
    tables = PinnedTables()
    scene = load_opening_scene(tables=tables, stage_id="act28side_ex07")
    stats = {r["key"]:r["value"] for r in scene.enemies[AXE]["talentBlackboard"]}
    assert _energy_rules(tables, AXE)
    at_zero = _overload(tables, AXE, stats, 0, int(tables.fixed_timestep()*ONE), object_trigger=True)
    image = LIB.read_bytes()
    assert hashlib.sha256(image).hexdigest() == DIGEST
    groups = {
        "energy_gain_clamps_and_starts_single_overload_ability": {
            0x3017a2c:"bl #0x301724c", 0x3017a30:"tbnz w0, #0, #0x3017d18", 0x3017a70:"bl #0x30170a0",
            0x3017a78:"csel w8, w0, w20, gt", 0x3017ab0:"bl #0x431d988", 0x3017b60:"bl #0x2750434",
            0x3017be0:"bl #0x26d9b74", 0x3017bf0:"cmp w20, w0", 0x3017bf4:"b.ne #0x3017d18",
            0x3017c38:"ldr x5, [x8, #0x370]", 0x3017c60:"br x5"},
        "ordered_buffs_and_lifetime": {
            0x26e869c:"bl #0x26e7820", 0x26e86a4:"str x21, [x0, #0x18]!", 0x26e8988:"ldr x21, [x19, #0x18]",
            0x26e89cc:"ldp x9, x3, [x8, #0x1a0]", 0x26e7728:"sub w22, w20, #1",
            0x26e7758:"bl #0x26d9160", 0x26e7790:"bl #0x26d9160", 0x26e7798:"b.le #0x26e77e8",
            0x26e77f8:"mov w1, w20", 0x26e77fc:"bl #0x727c2e8", 0x26f3c40:"bl #0x8b56668",
            0x26f3d88:"bl #0x26dfb60", 0x26eeb28:"bl #0x26d9580", 0x26dfd40:"bl #0x98a6e30",
            0x26dfd64:"bl #0x98a7bd8", 0x26dfd7c:"bl #0x26dd190", 0x275cf54:"bl #0x26f3b70"},
        "ability_end_clears_stacks": {
            0x30780a0:"ldrb w8, [x19, #0x28]", 0x30780d0:"bl #0x2633b18", 0x30780fc:"ldr x9, [x8, #0x280]",
            0x3078104:"blr x9", 0x3078108:"tbnz w0, #0, #0x30780a8", 0x30781b4:"bl #0x2750434"},
        "stun_preserves_wait_cursor": {
            0x2b10324:"bl #0x2b52eac", 0x2b103a8:"bl #0x274a27c", 0x2b103ac:"tbnz w0, #0, #0x2b103cc",
            0x2b103dc:"bl #0x2b354fc", 0x2b10444:"mov w1, wzr", 0x2b10448:"bl #0x2b0d3c0",
            0x2b10460:"bl #0x2901748", 0x2b0d440:"bl #0x274e2f8", 0x2b0d458:"bl #0x274e43c",
            0x2901864:"blr x9", 0x2901880:"b #0x28fbcb4"}
    }
    return dict(stage="act28side_ex07", enemy=AXE, prts="https://prts.wiki/w/匪帮斧手头目", native_sha256=DIGEST,
                board=stats, object_trigger_relative=at_zero, instructions=check_sites(image, groups, {
                    0x26e8000:0x50000, 0x3078000:0x30000}), resources=tables.source,
                timing=["过载持续20秒，攻速加120、防御最终乘2、法抗加30。夺能与热束可以分别充满。",
                        "永久夺能与后来附着的过载Buff模板优先级均为0。同优先级后来的Buff排在已有Buff之后。"
                        "在最早可能到期的那个对象帧，前面的夺能事件仍能读到过载。",
                        "结束后BuffAfterAffecting生产的动作先把能量黑板赋零，再触发刷新叠层。实际清理帧"
                        "留有一次对象轮询的余量。未阻挡的普通WAIT仍按Q32游标更新时间推进。",
                        "普通编队OBJECTS触发的一次Unity固定等待可在本帧或下一帧固定更新末恢复，保留两端。"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    data = json.dumps(verify(), ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(data, encoding="utf8")
    else:
        print(data, end="")
