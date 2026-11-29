"""Verify the V079 common selector cadence, animation scale, and saved 5-9 caster replays."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.opening_replay import run_opening
from arkengine.opening_scene import PinnedTables
from tools.verify_mystic_rounding import DIGEST, LIB


def verify():
    image = LIB.read_bytes()
    if hashlib.sha256(image).hexdigest() != DIGEST:
        raise ValueError("术师攻击核验证据的 V079 库指纹不符")
    decoder = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    instructions = {
        "idle_and_selector": {
            0x2af335c:"bl #0x2ae9cbc", 0x2ae9dd4:"bl #0x2a030fc", 0x2ae9e14:"bl #0x29f158c",
            0x2ae9e60:"mov w1, wzr", 0x2ae9e64:"ldr x9, [x8, #0x210]", 0x2ae9e6c:"blr x9",
            0x2ac44c0:"bl #0x2929cf0", 0x2ac44c4:"tbnz w0, #0, #0x2ac44d4",
            0x2ac44e8:"bl #0x292a344", 0x2ac4524:"bl #0x2a79ae4"},
        "three_frame_ticker": {
            0x2ac48e4:"mov w1, #3", 0x2ac48e8:"mov w2, wzr", 0x2ac48f4:"bl #0x2929dd0",
            0x2ac42a0:"tbnz w21, #0x1f, #0x2ac42d0", 0x2ac42e8:"mov w2, wzr",
            0x2ac42f4:"b #0x292a13c", 0x2929c58:"mov w8, wzr", 0x2929c5c:"str w8, [x19, #0x14]",
            0x2929b08:"bl #0x266d684", 0x2929b18:"cset w0, hs",
            0x2929cc4:"bl #0x266d684", 0x2929ccc:"add w8, w8, w0", 0x2929cd4:"str w8, [x19, #0x14]",
            0x3e38234:"ldr w8, [x0, #0x10]", 0x3e38238:"str w8, [x0, #0x14]"},
        "playback_and_baked_event": {
            0x2ff4d9c:"bl #0x98a6a98", 0x2ff4db0:"fdiv s0, s0, s9", 0x2ff4db4:"fmaxnm s10, s0, s1",
            0x2ff4dc0:"b.lt #0x2ff4e24", 0x2ff4e18:"fcmp s10, s8", 0x2ff4e1c:"fcsel s10, s10, s8, mi",
            0x2ff4ec0:"fdiv s0, s2, s0", 0x2ff4ec4:"fmul s0, s0, s1",
            0x269f2d0:"fmul s0, s9, s0", 0x269f2d4:"fadd s0, s10, s0", 0x269f9f0:"b.le #0x269fa60"},
        "ready_and_repeat": {
            0x2af6898:"ldr x9, [x8, #0x270]", 0x2af68a4:"tbz w0, #0, #0x2af6790",
            0x2af68b8:"b #0x2af6a08", 0x2af6aac:"bl #0x2ae9cbc", 0x2af6abc:"bl #0x2af6494",
            0x3e38334:"b #0x98a2e68", 0x3e38a6c:"bl #0x98a2800"}}
    windows = {0x2928000: -0x30000, 0x2ae8000: 0x50000, 0x3e38000: 0x10000}
    for group in instructions.values():
        for address, expected in group.items():
            base = (address & ~0xffff) + 0x8000
            start = address + windows.get(base, 0) if base <= address < base + 0x4000 else address
            word = image[start:start+4]
            if start != address:
                word = bytes(b ^ 0x18 for b in word)
            op, = decoder.disasm(word, address)
            if op.mnemonic + " " + op.op_str != expected:
                raise ValueError(f"术师首发原生指令不符 {address:#x}")
    minimum_scale, = struct.unpack_from("<f",image,0x9d7e6cc)
    if not 0.1 <= minimum_scale < 0.10000001:
        raise ValueError("普通攻击播放倍率下限不符")
    tables = PinnedTables()
    sample = ROOT / "runs/2026-11-19-caster-runtime/5-9-releases.json"
    results = []
    for case in json.loads(sample.read_bytes()):
        replay = run_opening(case["request"], tables=tables)
        key = case["request"]["squad"][0]["operator_id"]
        if (case["first_attack"] != replay["ordinary_attack"] or case["deployment"] != replay["final"]["first_deployment"]
                or case["range"] != replay["attack_ranges_by_operator"][key]["first_contact"]):
            raise ValueError(f"{key} 的已归档 5-9 首发发生变化")
        results.append(dict(operator=key,status=replay["ordinary_attack"]["status"],
            launches=sorted({s["launch_frame"] for s in replay["ordinary_attack"].get("scenarios",()) if "launch_frame" in s})))
    damage_cases = []
    for case in json.loads(sample.with_name("5-9-caster-damage.json").read_bytes()):
        replay = run_opening(case["request"],tables=tables)
        for name, field in (("first_damage","volley_damage"),("projectiles","ordinary_projectiles"),("repeat","caster_repeat")):
            if case[name] != json.loads(json.dumps(replay[field])):
                raise ValueError(f"{case['request']['squad'][0]['operator_id']} {field} 的弹道或生命记录变化")
        repeat = replay["caster_repeat"]
        damage_cases.append(dict(operator=case["request"]["squad"][0]["operator_id"],
            first_attack_q32=replay["volley_damage"]["attack_q32"], repeat_ready_frame=repeat["first_ready_frame"],
            arrivals_and_target_hp=repeat["hp_intervals"]))
    return dict(native_sha256=DIGEST, minimum_animation_scale=minimum_scale, stage_cases=results, damage_cases=damage_cases,
                mechanics_references=["https://prts.wiki/w/史都华德","https://prts.wiki/w/特米米","https://prts.wiki/w/杜林"],
                instructions={k:{hex(a):s for a,s in g.items()} for k,g in instructions.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path)
    args = parser.parse_args()
    payload = json.dumps(verify(),ensure_ascii=False,indent=2) + "\n"
    if args.output:
        args.output.write_text(payload, encoding="utf-8")
    else:
        print(payload, end="")
