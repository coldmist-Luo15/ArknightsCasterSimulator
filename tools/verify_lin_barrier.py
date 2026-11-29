"""Exercise V079 Lin barrier edge comparisons and resolve the CV-EX-7 interval from its native wave queue."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
from unicorn import arm64_const as reg

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from arkengine.damage import HP_EPSILON
from arkengine.fixed import ONE, signed64
from arkengine.lin_interactions import EBENHOLZ, LIN, barrier_hit, inactive_window
from arkengine.opening_cards import resolve_card
from arkengine.opening_scene import PinnedTables, load_opening_scene
from arkengine.opening_spawns import first_wave_schedule
from verify_mystic_rounding import DIGEST, LIB
from verify_wang_queues import NativeCheck


def verify():
    image = LIB.read_bytes()
    if hashlib.sha256(image).hexdigest() != DIGEST:
        raise ValueError("V079 程序版本不符")
    windows = {0x2928000: -0x30000, 0x98a8000: -0x30000, 0x2758000: 0, 0x31f8000: 0x30000,
               0x26f8000: 0x30000}
    def read(addr, length):
        window = (addr & ~65535) + 0x8000
        if window <= addr < window + 0x4000:
            start = addr + windows[window]
            return bytes(x ^ 0x18 for x in image[start:start + length])
        return image[addr:addr + length]

    checks = {
        0x26e7758:"bl #0x26d9160",0x26e7790:"bl #0x26d9160",0x26e7794:"cmp w23, w0",
        0x26e7798:"b.le #0x26e77e8",0x26e77f8:"mov w1, w20",0x26e77fc:"bl #0x727c2e8",
        0x26fb444:"ldr x0, [x19, #0x18]",0x26fb588:"bl #0x26d9adc",0x26fb5ac:"bl #0x271c3ec",
        0x26fb5b8:"bl #0x26e15c0",0x317493c:"tbnz w0, #0, #0x3174b40",0x3174b40:"mov w0, wzr",
        0x3174938: "bl #0x292b48c", 0x3174958: "bl #0x292b7c4", 0x3174b38: "bl #0x292ca1c",
        0x3174a8c: "ldrb w8, [x20, #0x18]", 0x3174b7c: "ldrb w8, [x20, #0x1a]",
        0x3174bc0: "bl #0x431f254", 0x3174be8: "bl #0x98aa06c", 0x3174c14: "bl #0x3174fa4",
        0x3175070: "ldrb w8, [x23, #0x19]", 0x31750a8: "bl #0x292b594", 0x31750e0: "bl #0x98a6e30",
        0x317510c: "b #0x431dcfc", 0x3174c60: "bl #0x98a6e30", 0x3174cb0: "bl #0x98a2800",
        0x3174ccc: "tbz w23, #0, #0x3174f6c", 0x3174de0: "bl #0x292c910", 0x3174f58: "mov x24, x0",
        0x3174f78: "bl #0x292c678", 0x3255a78: "bl #0x98a34c4", 0x98a27e0: "bl #0x98a6e30",
        0x98a27fc: "b #0x98a7bc0", 0x292c9f0: "bl #0x292b3ec", 0x292c9fc: "bl #0x292c014",
        0x275e2e8: "bl #0x26fb378", 0x26e1664: "bl #0x26df51c", 0x31f8838: "ldrb w0, [x19, #0x58]",
        0x3170290: "bl #0x2b7cff8", 0x3170174: "bl #0x275a25c",
    }
    cs = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    for addr, expected in checks.items():
        ins, = cs.disasm(read(addr, 4), addr)
        if ins.mnemonic + " " + ins.op_str != expected:
            raise ValueError(f"{addr:#x} {ins.mnemonic} {ins.op_str}")
    vm = NativeCheck(None)
    for page in (0x3174000, 0x3175000, 0x98a2000, 0x98a6000, 0x98a7000, 0x98aa000):
        vm.write(page, read(page, 4096))
    vm.write(0xd383000, b"\1" * 4096)
    for index, slot in enumerate((0xcaf1350, 0xcad4290, 0xca92a08, 0xcae8050)):
        pointer, klass = 0x220000 + 8 * index, 0x221000 + 0x1000 * index
        vm.q(slot, pointer)
        vm.q(pointer, klass)
        vm.q(klass + 0xe0, 1)
        vm.q(klass + 0xb8, 0x226000)
    vm.q(0x226000, HP_EPSILON)
    stop = 0x100000
    def run(start, end, **registers):
        vm.cpu.reg_write(reg.UC_ARM64_REG_SP, 0x2ff000)
        vm.cpu.reg_write(reg.UC_ARM64_REG_LR, stop)
        for name, value in registers.items():
            vm.put(int(name[1:]), value & ((1 << 64) - 1))
        vm.cpu.emu_start(start, end, count=500)
        if vm.cpu.reg_read(reg.UC_ARM64_REG_PC) != end:
            raise ValueError(f"原生屏障边界未返回 {start:#x}")
        return signed64(vm.get(0))
    limit = 200 * ONE
    samples = []
    for damage in (0, 120 * ONE, limit - 1, limit, limit + 1, limit + HP_EPSILON - 1,
                   limit + HP_EPSILON, limit + HP_EPSILON + 1, 201 * ONE, 900 * ONE):
        run(0x3174bdc, 0x3174bf0, x23=damage, x24=limit)
        blocked = vm.get(23)
        dynamic = run(0x31750d4, 0x31750e4, x20=limit, x21=damage)
        run(0x3174c54, 0x3174ccc, x23=blocked, x24=damage, x25=0x220018, x26=0x220000, x27=0x220008)
        cancelled, residual = bool(vm.get(23)), vm.get(24)
        breaks = bool(run(0x98a2754, stop, x0=dynamic, x1=0))
        model = barrier_hit(damage, limit)
        if (blocked, 0 if cancelled else residual, cancelled, breaks) != (
                model["absorbed_q32"], model["modifier_q32"], model["cancelled"], model["breaks"]):
            raise ValueError("屏障单包吸收、取消或破裂比较不符")
        samples.append(dict(incoming_q32=damage, dynamic_q32=dynamic, **model))
    t = PinnedTables()
    scene = load_opening_scene(tables=t, stage_id="act28side_ex07")
    def born_delay(enemy):
        fields = t.enemy_birth(scene.enemies[enemy]["prefabKey"]["m_value"])
        return None if fields["_delayToBorn"] and fields["_onlyDelayToBornOnTileStart"] else fields["_delayToBorn"]
    wave = first_wave_schedule(scene.level, born_delay, t.fixed_timestep(), fragment_start_frame=0)
    places = [dict(operator_id=EBENHOLZ, frame=390, row=3, col=3, direction="RIGHT"),
              dict(operator_id=LIN, frame=1050, row=3, col=7, direction="LEFT")]
    card = resolve_card(t, LIN, elite=2, level=90, potential=2, module="PLX-X", module_level=3, skill=3, skill_level=10)
    sp = {LIN: dict(deployment_frame=1050, buttons=[])}
    def window(through=2800, schedule=wave):
        return inactive_window(t, scene, {LIN: card}, places, sp, {}, through, wave_schedule=schedule)
    baseline, partial, absent = window(), window(1120), window(schedule=None)
    # After every spawn has been admitted, surviving enemies can still act past the last fragment.
    last = wave["fragments"][-1]["complete_frame"]
    for schedule, expected in ((wave, last+20), (dict(wave, waves=[]), last)):
        late = inactive_window(t, scene, {LIN: card}, places, sp, {}, last+20, wave_schedule=schedule,
                               bomber_window=dict(through_frame=last+20))
        if late["reviewed_highland_environment_through"] != expected:
            raise ValueError("末片段后的高台覆盖与出怪调度完整性不符")
    sp[LIN]["buttons"].append(dict(frame=1500, outcome="rejected", reason="insufficient_sp"))
    attempted = window()
    if (baseline["pending"].get("enemy"), baseline["pending"]["frame"]) != ("enemy_1359_ekulsr_2", 2556):
        raise ValueError("尚未提供炮手攻击记录时，应在首名炮手出场前截断")
    if [r["through_frame"] for r in (baseline, partial, absent, attempted)] != [2555, 1120, 1049, 1499]:
        raise ValueError(f"林的无干预边界违背出生队列、输入或缺失事实 {baseline}, {attempted}")
    return dict(library_sha256=DIGEST, instructions={hex(a): v for a, v in checks.items()},
                combat_scope="unchanged accepted HP damage; no shield-ignore, external modifiers or reflected damage",
                native_block_cases=samples, default_window=baseline, truncated_window=partial,
                missing_wave=absent, attempted_button=attempted, source=t.source)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = json.dumps(verify(), indent=2, ensure_ascii=False) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(result, encoding="utf8")
    else:
        print(result)
