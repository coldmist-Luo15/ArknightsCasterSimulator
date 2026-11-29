"""Verify the V079 heat vent AUTO, targeting and channel countdown instructions and compare the native predicate."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import struct
import sys
import sqlite3

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
from unicorn import UC_HOOK_CODE, arm64_const as reg

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from arkengine.device_timeline import channel_offsets, vent_timeline
from arkengine.baked_mount import single
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables, load_opening_scene
from verify_mystic_rounding import LIB, DIGEST
from verify_wang_queues import NativeCheck


def verify():
    binary = LIB.read_bytes()
    if hashlib.sha256(binary).hexdigest() != DIGEST:
        raise ValueError("喷口原生验证程序版本不符")
    windows = {0x2628000: -0x30000, 0x2ae8000: 0x50000, 0x44f8000: 0x30000,
               0x26e8000: 0x50000, 0x26d8000: 0, 0x2698000: -0x30000, 0x2b08000: 0x10000,
               0x3148000:-0x40000, 0x3e38000:0x10000, 0x9898000:-0x30000, 0x2928000:-0x30000,
               0x2b18000:-0x30000}
    def code(addr, size):
        base = (addr & ~65535) + 0x8000
        if base <= addr < base + 0x4000:
            begin = addr + windows[base]
            return bytes(v ^ 0x18 for v in binary[begin:begin + size])
        return binary[addr:addr + size]
    checks = {
        0x267e870: "bl #0x268027c", 0x267e978: "bl #0x268027c", 0x2680588: "bl #0x2ae1608",
        0x266d79c: "bl #0x266a444", 0x266d834: "ldr x0, [x8, #0x18]", 0x267e098: "bl #0x98a6d98",
        0x267e0a4: "str x0, [x9, #0x18]", 0x267e270: "bl #0x29328c0", 0x267e44c: "bl #0x2696c48",
        0x2aeaf90: "bl #0x2b52eac", 0x2aeb208: "b #0x29d7cf4", 0x29e58e4: "cmp w8, #2",
        0x29e5908: "ldr x9, [x8, #0x270]", 0x29e5930: "ldr x9, [x8, #0x440]",
        0x29e5974: "ldr x3, [x8, #0x4a0]", 0x29e54d8: "bl #0x2ae2788", 0x2af7780: "bl #0x29d0088",
        0x29e50c4: "bl #0x29d31d8", 0x2b44b94: "ldrb w8, [x19, #0x59c]", 0x2b44d58: "b #0x27570ac",
        0x44faed0: "bl #0x431d988", 0x2fa3798: "bl #0x431ed78", 0x2fa37a4: "str x8, [x19, #0x228]",
        0x2fa3800: "str x0, [x19, #0x230]", 0x2fa3d14: "str x0, [x19, #0x238]",
        0x2ff7698: "tbz w0, #0, #0x2ff76c8", 0x2ff76cc: "cbz w8, #0x2ff7758",
        0x2ff7788: "bl #0x2695760", 0x2697250: "bl #0x2696da0", 0x26965ec: "bl #0x98a2ae4",
        0x26965f4: "csinc w8, w0, wzr, gt", 0x2696618: "b.ge #0x2696658",
        0x26347c0: "cmp w0, #1", 0x26347e4: "ldr x9, [x8, #0x700]", 0x2fa4574: "bl #0x2631ff0",
        0x2634a38: "ldr x9, [x8, #0x670]", 0x2630914: "ldr x9, [x8, #0x6f0]", 0x263007c: "bl #0x2750314",
        0x2634a88: "ldr x9, [x8, #0x710]", 0x2fa3a44: "b #0x98a7bb4", 0x2fa3fb0: "bl #0x2695760",
        0x2634ca8: "ldr x9, [x8, #0x650]", 0x2ff6b80: "bl #0x98a6e30", 0x2ff6b90: "bl #0x98a6e30",
        0x2ff7860: "bl #0x2695760", 0x3170290: "bl #0x2b7cff8",
        0x275042c: "b #0x26e8778", 0x26d694c: "ldrb w0, [x0, #0x24]",
        0x26e8a0c: "ldrb w8, [x0, #0x24]", 0x26e8a18: "bl #0x26df92c",
        0x26df9d4: "bl #0x26df51c", 0x26e8aa4: "bl #0x26e7bf0", 0x26e7c84: "bl #0x26e8034",
        0x26e8100: "bl #0x26d95f8", 0x26df4c0: "bl #0x26994b8", 0x26dfd40: "bl #0x98a6e30",
        0x26dfd64: "bl #0x98a7bd8", 0x274d460: "mov w1, #6", 0x274d468: "bl #0x2698f08",
        0x2698f84: "b #0x269c078", 0x269c3ac: "bl #0x98a6d98", 0x269c3e8: "bl #0x98aa008",
        0x269c3f8: "bl #0x98a6ee4", 0x269c404: "bl #0x98a6d98", 0x269c410: "bl #0x98a6ee4",
        0x274d4d8: "bl #0x98a6ee4", 0x292fc00: "b #0x274d3b4", 0x2930888: "fmul s3, s11, s0",
        0x2930890: "fsub s0, s3, s1", 0x29303c4: "bl #0x2930560", 0x293042c: "fcmp s12, s0",
        0x2930460: "stp s11, s10, [x19, #0x38]", 0x2930464: "fmul s0, s11, s8",
        0x3017814: "b #0x3017818", 0x30178b0: "ldr x8, [x8, #0x5a8]", 0x30178b8: "mov w2, wzr", 0x30178c4: "bl #0x431f3b0",
        0x30178fc: "ldr x8, [x8, #0x9d0]", 0x301790c: "bl #0x431d988",
        0x26e7c78: "bl #0x26e7d00", 0x26e7f40: "bl #0x26e59a0",
        0x26e5ac8: "bl #0x98aa008", 0x26e5ae0: "str x21, [x20, #0x88]",
        0x3017be0: "bl #0x26d9b74", 0x3017bec: "bl #0x30170a0", 0x3017bf4: "b.ne #0x3017d18",
        0x3017c38: "ldr x5, [x8, #0x370]", 0x262c688: "bl #0x262aefc", 0x262c6b8: "bl #0x2688634",
        0x2fc5534: "ldrb w8, [x0, #0x140]", 0x2fc5538: "cbz w8, #0x2fc5560",
        0x2fc5584: "ldr x1, [x8]", 0x2625538: "str x19, [x8]",
        0x2696cf4: "ldr x1, [x19, #0x20]", 0x2696cfc: "bl #0x7517990",
        0x2696d00: "ldr x0, [x19, #0x28]", 0x2696d44: "bl #0x2696da0",
        0x2fc4db8: "b #0x2fc4dbc", 0x2fc4f88: "bl #0x2750434",
        0x275cf3c: "bl #0x45f975c", 0x275cf54: "bl #0x26f3b70",
        0x2b15c54: "ldr x9, [x8, #0x1020]", 0x2b0bfdc: "b #0x2b0bfe0",
        0x26f3d88: "bl #0x26dfb60", 0x26dfd7c: "bl #0x26dd190", 0x26dd2e0: "b #0x26dce74",
        0x26dcefc: "bl #0x26d95f8", 0x26dfaf8: "bl #0x269adbc",
        0x2b0fa40:"bl #0x29f966c", 0x2b0fa54:"bl #0x29f9094", 0x29f7484:"b #0x2628a7c",
        0x2628e58:"ldr x9, [x8, #0x560]", 0x262a594:"ldr x9, [x8, #0x420]", 0x262a700:"bl #0x2750434",
        0x26da15c:"bl #0x3e38bc8", 0x26dab14:"bl #0x431f254", 0x26dab58:"ldrb w2, [x8, #0xa0]",
        0x26dab64:"bl #0x3e385a4", 0x26dfca4:"ldp x9, x2, [x8, #0x190]",
        0x26dfcd0:"ldp x9, x1, [x8, #0x1b0]", 0x26dfcdc:"bl #0x26dccd8", 0x3e38bc4:"b #0x98a2800",
        0x3e38c88:"bl #0x98a6e30", 0x3e38d44:"bl #0x98a6d98", 0x314914c:"bl #0x431f1ac",
        0x3149168:"bl #0x2b5b284", 0x31491f4:"bl #0x2a2f8fc", 0x2a2fa6c:"bl #0x2b5b284",
        0x2a2faa8:"fmul s0, s11, s11", 0x2a2fab0:"fadd s0, s0, s1", 0x2a2fab8:"fsqrt s11, s0",
        0x2a2fad0:"bl #0x9899888", 0x9899890:"fadd s1, s1, s2", 0x9899898:"cset w0, ge",
        0x2b15ae0:"bl #0x2b0cee4", 0x2b15ae4:"tbz w0, #0, #0x2b15af4", 0x2b15aec:"mov w1, #2",
        0x2b0cf74:"b #0x2b22064", 0x2b22180:"ldr x9, [x8, #0x270]", 0x2b221b8:"mov w1, wzr",
        0x2b221bc:"ldr x9, [x8, #0x210]", 0x2ac48e4:"mov w1, #3", 0x2ac48f4:"bl #0x2929dd0",
        0x2ac429c:"bl #0x266a444", 0x2ac42a0:"tbnz w21, #0x1f, #0x2ac42d0",
        0x2ac42f4:"b #0x292a13c", 0x2ac44c0:"bl #0x2929cf0", 0x2ac44e8:"bl #0x292a344",
        0x2ac4524:"bl #0x2a79ae4", 0x2929b08:"bl #0x266d684", 0x2929b18:"cset w0, hs",
        0x2929cc4:"bl #0x266d684", 0x2929ccc:"add w8, w8, w0", 0x2929cd4:"str w8, [x19, #0x14]",
        0x2a63f0c:"bl #0x2a34c74", 0x2a26b3c:"bl #0x2a1b548",
        0x2b163d0:"bl #0x2b0cee4", 0x2b1644c:"bl #0x2b164a0",
        0x2b169b8:"bl #0x2afc3cc", 0x2b169c4:"bl #0x2627d58", 0x2b169c8:"tbz w0, #0, #0x2b169dc",
        0x2b169e0:"mov w1, #1", 0x2b169f4:"b #0x82b2558", 0x2b157fc:"bl #0x2b05464",
        0x2b22188:"blr x9", 0x2b2218c:"tbz w0, #0, #0x2b2225c", 0x2b22194:"bl #0x2b21d74",
        0x2b16940:"bl #0x274a27c", 0x2b1694c:"mov w1, #4", 0x2b16ae4:"bl #0x2afc3cc",
        0x2b16b10:"ldr x9, [x8, #0x3a0]", 0x2b16b18:"blr x9", 0x2629254:"mov w1, #1",
        0x2629260:"mov w2, wzr", 0x262a46c:"bl #0x2629800", 0x2629894:"cmp w20, #3",
        0x2629898:"b.ne #0x26298dc", 0x2fb607c:"ldrb w8, [x19, #0x22c]", 0x2fb6080:"cbz w8, #0x2fb60b8",
    }
    disasm = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    for addr, expected in checks.items():
        instr, = disasm.disasm(code(addr, 4), addr)
        if f"{instr.mnemonic} {instr.op_str}" != expected:
            raise ValueError(f"喷口指令不符 {addr:#x}")
    vm = NativeCheck(None)
    for page in [0x2fa3000, 0x98a6000, 0x98a7000, 0x2696000]:
        vm.write(page, code(page, 4096))
    vm.write(0xd355000, b"\1" * 4096)
    for i, slot in enumerate([0xcb26728, 0xcbc38d8, 0xcaf1350]):
        pointer, klass = 0x221000 + 8 * i, 0x222000 + 4096 * i
        vm.q(slot, pointer)
        vm.q(pointer, klass)
        vm.q(klass + 0xb8, 0x227000)
        vm.q(klass + 0xe0, 1)
    ability, stop = 0x230000, 0x100000
    for pc in (0x262c130, 0x266d70c):
        vm.map(pc, 4)
    # A still-casting source and the explicitly supplied fixed play time are the only calls stubbed.
    now, origin = 0, 125 * ONE
    def hook(cpu, pc, size, user):
        if pc == 0x262c130:
            vm.returned(0)
        elif pc == 0x266d70c:
            vm.returned(origin + now)
    vm.cpu.hook_add(UC_HOOK_CODE, hook)
    vm.q(ability + 0x228, 10 * ONE)
    vm.q(ability + 0x238, origin)
    vm.write(ability + 0x220, struct.pack("<f", 1))
    t = PinnedTables()
    step = int(t.fixed_timestep() * ONE)
    offsets, end = channel_offsets(step, 10 * ONE, ONE, ONE)
    cases = []
    for now in [f * step for f in offsets] + [9 * ONE - 1, 9 * ONE, 9 * ONE + 1]:
        vm.cpu.reg_write(reg.UC_ARM64_REG_SP, 0x2ff000)
        vm.cpu.reg_write(reg.UC_ARM64_REG_LR, stop)
        vm.put(0, ability)
        vm.cpu.emu_start(0x2fa3910, stop, count=160)
        actual = bool(vm.get(0))
        if vm.cpu.reg_read(reg.UC_ARM64_REG_PC) != stop or actual != (10 * ONE - now > ONE):
            raise ValueError("原生继续喷射条件与模型不符")
        cases.append(dict(elapsed_q32=now, native_continue=actual))
    waits = []
    for duration in (0, ONE, 10 * ONE - offsets[-1] * step):
        computed = max(1, round(Fraction(duration, step)))
        # Native initialization selects max(1, rounded). Each shared-wait resumption increments the exact counter.
        vm.put(0, round(Fraction(duration, step)))
        vm.put(19, ability)
        vm.cpu.emu_start(0x26965f0, 0x26965fc, count=5)
        for n in range(1, computed + 1):
            vm.cpu.emu_start(0x2696600, 0, count=7)
            if (vm.cpu.reg_read(reg.UC_ARM64_REG_PC) == 0x2696658) != (n == computed):
                raise ValueError("原生每跳/首尾等待与模型不符")
        waits.append(dict(duration_q32=duration, resumed_frames=computed))
    stage = load_opening_scene(tables=t, stage_id="act28side_ex07")
    trace = vent_timeline(t, stage, 3605)
    vm.write(0x2930000, code(0x2930000, 4096))
    vm.q(0xcae0240, 0x221008)
    def fbits(value):
        return struct.unpack("<I", struct.pack("<f", value))[0]
    speed = single(single(.9) * single(1 + single(-.7)) * .5)
    clamp_cases = []
    for proposed in (-.45, -.135, -.08, 0, .45):
        vm.put(19, ability)
        for idx, value in ((8, t.fixed_timestep()), (9, speed), (10, 0), (11, proposed)):
            vm.cpu.reg_write(getattr(reg, f"UC_ARM64_REG_S{idx}"), fbits(value))
        vm.cpu.emu_start(0x293041c, 0x293046c, count=90)
        actual, = struct.unpack("<f", vm.cpu.mem_read(ability + 0x38, 4))
        expected = min(speed, max(-speed, single(proposed)))
        if actual != expected or vm.cpu.reg_read(reg.UC_ARM64_REG_S0) != fbits(single(actual*t.fixed_timestep())):
            raise ValueError("原生单轴实际速度钳位与位移不符")
        clamp_cases.append(dict(proposed=proposed, cap=speed, velocity=actual, delta=single(actual*t.fixed_timestep())))
    base = LIB.parents[3]
    meta = bytearray((base / "extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat").read_bytes())
    assert hashlib.sha256(meta).hexdigest() == "cfb33cca91580e3aa19372b965fad93e184cb8e3bb3c2fef1a61c3100c89d0c0"
    with sqlite3.connect((base/"native-index/symbols.sqlite").resolve().as_uri()+"?mode=ro", uri=True) as db:
        enum_names = dict(db.execute("select f.id,f.name from fields f join types t on t.id=f.type_id "
                                     "where t.name='OverrideType' and f.name!='value__'"))
    xor = bytes(n ^ 102 for n in range(256))
    meta[:4096] = meta[:4096].translate(xor)
    for i in range(4096, len(meta), 65536):
        meta[i:i+16384] = meta[i:i+16384].translate(xor)
    header = struct.unpack_from("<68I", meta)
    values = {enum_names[idx]:meta[header[18]+offset]//2
              for idx, _, offset in struct.iter_unpack("<3I", meta[header[16]:header[16]+header[17]])
              if idx in enum_names}
    assert values == dict(DEFAULT=0, STACK=1, UNIQUE=2, EXTEND=3, EXTEND_TIME=4)
    slots = {}
    with sqlite3.connect((base/"native-index/symbols.sqlite").resolve().as_uri()+"?mode=ro", uri=True) as db:
        for owner, offset, wanted in (("RangedAttack",0x3a0,"Ability.InterruptIfNot"),
                ("PassiveBuffAbility",0x420,"PassiveBuffAbility.GetPassiveBuffs"),
                ("PassiveBuffAbility",0x560,"Ability.AddPassiveBuffs"),
                ("PrecisePeriodicTimer",0x190,"PrecisePeriodicTimer.Update"), ("PrecisePeriodicTimer",0x1b0,"PrecisePeriodicTimer.Next"),
                ("ActiveBuffAbility",0x370,"AbilityStandard.CastToTarget"),
                ("ActiveBuffAbility",0x640,"ActiveBuffAbility.OnWaitForPreDelay"),
                ("ActiveBuffAbility",0x670,"ActiveBuffAbility.OnSpellStart"), ("Enemy",0x1020,"Enemy._MoveByRoute")):
            row, = db.execute("select source_offset from types where name=? and "
                              "(namespace like 'Torappu.Battle%' or name='PrecisePeriodicTimer')", (owner,)).fetchone()
            typ = struct.unpack_from("<17I8H2I",meta,row)
            token, = struct.unpack_from("<I",meta,header[36]+4*(typ[14]+(offset-0x140)//16))
            result, = db.execute("select t.name||'.'||m.name from types t join methods m on m.type_id=t.id where m.id=?",
                                 ((token & 0x1fffffff)//2,)).fetchone()
            assert result == wanted, (owner, offset, result, wanted)
            slots[f"{owner}/{offset:#x}"] = result
    return dict(library_sha256=DIGEST, native_predicates=cases, waiter_counter=waits, channel_offsets=offsets,
                vtable=slots, overload_and_expiry=dict(activation="next_COROUTINES_after_vent_trigger",
                    expiry="same_OBJECTS_MOVE_before_BuffContainer_tick_removes_modifier",
                    slow_move_ticks=(ONE+step-1)//step),
                override_type=values, refresh_rule_reference="https://prts.wiki/w/BUFF",
                finish_offset=end, step_q32=step, native_cardinal_velocity_cases=clamp_cases,
                blackboard_literals={"0xcbe45a8":"init_stack_cnt","0xcae29d0":"blacksteel_energy",
                                     "0xcb5f2e0":"duration", "0xcac0de8":"interval"},
                instructions={hex(k): v for k, v in checks.items()},
                conditions=["no_hotfix_or_interrupt", "first_object_tick_1_after_opening_empty_bar",
                            "all_three_well_separated_ordinary_predefines_without_external_hits"],
                devices={k: {n: row[n] for n in ("skill_level", "initial_sp", "cost", "cells", "casts", "ends")}
                         for k, row in trace["devices"].items()}, source=t.source)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path)
    p.add_argument("--opening-request", type=Path)
    p.add_argument("--opening-out", type=Path)
    p.add_argument("--effect-out", type=Path)
    args = p.parse_args()
    result = json.dumps(verify(), indent=2, ensure_ascii=False) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(result, encoding="utf8")
    else:
        print(result)
    if bool(args.opening_request) != bool(args.opening_out):
        p.error("开局输入与设备报告路径必须同时提供")
    if args.opening_request:
        from arkengine.opening_replay import run_opening
        req = json.loads(args.opening_request.read_bytes())
        replay = run_opening(req)
        device = replay["device_timeline"]
        key = device["first_enemy_effect"]["instance_id"]
        branches = [dict(stop=s["replay"]["stop"], last_frame=s["replay"]["last_frame"],
                         target_hp=s["replay"]["hp_intervals"].get(key)) for s in replay["mode_replay"]["scenarios"]]
        device.update(opening_request=args.opening_request.name, operator_attack_coverage=replay["attack_coverage"],
                      branch_combat_prefixes=branches)
        args.opening_out.parent.mkdir(parents=True, exist_ok=True)
        args.opening_out.write_text(json.dumps(device, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
        if args.effect_out:
            summary = {k:device[k] for k in ("opening_request", "operator_attack_coverage", "first_enemy_effect",
                                            "next_unresolved_enemy_interaction", "branch_combat_prefixes")}
            args.effect_out.write_text(json.dumps(summary, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
