"""Exercise the pinned CN V079 natural SP timer instructions in a small ARM64 fixture."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
from unicorn import arm64_const as reg

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables
from arkengine.skill_recovery import READY_EPSILON, RecoveryTimer
from verify_mystic_rounding import DIGEST, LIB
from verify_wang_queues import NativeCheck


def verify(*, buff_trigger=False, buff_period_seconds=0.3):
    image = LIB.read_bytes()
    if hashlib.sha256(image).hexdigest() != DIGEST:
        raise ValueError("V079 基础包程序哈希不符")
    # Local static code slices, located by the neighbouring release's
    # method signatures and checked here against this release's call targets.
    slices = [(0x3e38000, 0x3e39000, 0x10000), (0x989b000, 0x989c000, -0x30000),
              (0x98a9000, 0x98ab000, -0x30000), (0x29d8000, 0x29dc000, 0),
              (0x29e8000, 0x29ec000, 0x50000), (0x2ae8000, 0x2aec000, 0x50000),
              (0x2688000, 0x268c000, 0x10000), (0x2628000, 0x262c000, -0x30000),
              (0x26d8000, 0x26dc000, 0), (0x44f8000, 0x44fc000, 0x30000)]
    def code(start, size):
        for lo, hi, offset in slices:
            if lo <= start and start + size <= hi:
                return bytes(b ^ 0x18 for b in image[start + offset:start + offset + size])
        return image[start:start + size]

    expected = {
        # SpData.maxSp takes maxChargeTime at 0x20 and spCost at 0x34.
        0x44fa578: "ldur q0, [x20, #0x34]", 0x44fa5b0: "ldr q0, [x20, #0x20]",
        0x44fa5d0: "mul w0, w0, w21",
        0x2756168: "bl #0x44fa4e4", 0x27561a8: "ldur q0, [x23, #0x48]",
        0x27561cc: "csel w8, w24, w0, lt", 0x2756204: "stp q1, q0, [x19, #0x50]",
        0x275cf78: "ldr x9, [x8, #0x3c0]", 0x275cfac: "bl #0x275d094",
        0x2756758: "bl #0x2749f74", 0x2756768: "bl #0x98a6fa4", 0x275678c: "b #0x3e385a4",
        0x275d12c: "bl #0x274dee0", 0x275d138: "bl #0x275ee14", 0x275d150: "bl #0x3e38d64",
        0x275d178: "bl #0x3e38e78", 0x275d194: "bl #0x98a7fd0", 0x275d1b0: "b #0x275f8bc",
        0x275f998: "bl #0x98a6d98", 0x275f9b0: "b #0x274c06c",
        0x275f234: "bl #0x3e38348", 0x275f280: "bl #0x98a6d98", 0x275f2bc: "bl #0x98a6fa4",
        0x3e38dcc: "bl #0x98a6e30", 0x3e38bc4: "b #0x98a2800", 0x98a28a8: "b #0x98a7bc0",
        0x3e38e30: "bl #0x98a6fa4", 0x3e38e54: "bl #0x989b3ec",
        0x3e38e58: "bic w8, w0, w0, asr #31", 0x3e38f1c: "bl #0x98a6d98",
        0x275d8d0: "b #0x3e38658", 0x3e3870c: "bl #0x98aa008", 0x3e38710: "stp x19, x0, [x20, #0x10]",
        0x29d385c: "bl #0x29d482c", 0x29d386c: "bl #0x29d704c",
        0x29d481c: "mov w8, #2", 0x274df58: "mov w1, #1", 0x274df64: "b #0x269c6b0",
        0x29d7108: "b #0x26994b8", 0x29d7118: "b #0x269adbc",
        0x29d6ea4: "bl #0x274bfd0", 0x29d6ebc: "bl #0x44fac5c", 0x29d6f14: "b #0x98a26a8",
        0x29e50b4: "bl #0x44fac5c", 0x29e50c4: "bl #0x29d31d8",
        0x29ea0d0: "ldr x9, [x8, #0x3f0]", 0x29ea0d8: "blr x9",
        0x2fc43e0: "bl #0x2750f3c", 0x29ea180: "b #0x29e5394",
        0x2aeaf90: "bl #0x2b52eac", 0x2b52f34: "bl #0x275ce70", 0x2aeb208: "b #0x29d7cf4",
        0x29d3d5c: "ldr x9, [x8, #0x620]", 0x29d9c6c: "ldr x9, [x8, #0x2e0]",
        0x29d9c88: "b #0x29d704c",
        # Normal no-target cast, deterministic scheduler, captured start time.
        0x29e5484: "b #0x29d0088", 0x262ca5c: "bl #0x262aefc", 0x262ca64: "bl #0x262c6e8",
        0x262ca8c: "bl #0x2688634", 0x26886f8: "bl #0x266a444", 0x268873c: "bl #0x26971a0",
        0x2697250: "bl #0x2696da0", 0x267e270: "bl #0x29328c0", 0x267e300: "bl #0x268f258",
        0x267e44c: "bl #0x2696c48", 0x2696d44: "bl #0x2696da0", 0x2fc5540: "bl #0x2ff6ee8",
        0x2ff7684: "bl #0x266d70c", 0x2ff768c: "str x0, [x20, #0x130]",
        0x2ff7788: "bl #0x2695760", 0x2ff779c: "mov w0, #1",
        0x26965f4: "csinc w8, w0, wzr, gt", 0x269664c: "mov w0, #1",
        0x2697258: "ldr x22, [x19, #0x20]", 0x269729c: "str x21, [x0, #0x20]!",
        # ActiveBuffAbility waits out duration minus elapsed; early-finish flag is off.
        0x2fc4ab8: "str x0, [x19, #0x160]", 0x2fc4b38: "bl #0x26dea38", 0x2fc4b9c: "bl #0x98aa008",
        0x2fc3f7c: "ldr x0, [x19, #0x160]", 0x2ff3db8: "str x0, [x19, #0x120]",
        0x2fc56b4: "ldrb w8, [x20, #0x140]", 0x2fc56c0: "cbz w8, #0x2fc5800",
        0x2fc5808: "bl #0x2ff6fbc", 0x2ff6b80: "bl #0x98a6e30", 0x2ff6b90: "bl #0x98a6e30",
        0x2ff7860: "bl #0x2695760", 0x26965c8: "bl #0x98a6fa4", 0x26965ec: "bl #0x98a2ae4",
        # Affecting is casting OR cooldown pending. Strategy 1 clears the
        # sub-half-frame cooldown on successful ordinary cast completion.
        0x2fc415c: "bl #0x2627cf0", 0x2fc416c: "ldr x19, [x19, #0x70]",
        0x2fc419c: "eor w8, w0, #1", 0x2fc5048: "bl #0x26293a8", 0x2fc5100: "bl #0x2631b30",
        0x2629fc4: "ldr x20, [x20, #0x70]", 0x2ff44a8: "bl #0x2ff6bc8",
        0x2ff6d04: "b #0x98a3334", 0x2ff44c0: "mov w1, wzr", 0x2ff44cc: "b #0x3e3852c",
    }
    if buff_trigger:
        expected = {
            0x2aeb7cc: "bl #0x29f966c", 0x2aeb7dc: "bl #0x2b496fc", 0x2aeb814: "bl #0x29f9094",
            0x2b4ed8c: "bl #0x29f9094", 0x2b4eee8: "bl #0x29f9164", 0x29f7484: "b #0x2628a7c",
            0x262a700: "bl #0x2750434", 0x26da15c: "bl #0x3e38bc8", 0x26da164: "str x20, [x0, #0xa8]!",
            0x26dab14: "bl #0x431f254", 0x26dab58: "ldrb w2, [x8, #0xa0]",
            0x26dab64: "bl #0x3e385a4", 0x26dabe0: "bl #0x98a26a8", 0x26dabf8: "bl #0x3e38870",
            0x275cf54: "bl #0x26f3b70", 0x26f3d88: "bl #0x26dfb60", 0x26dfc00: "bl #0x26df92c",
            0x26dfc18: "bl #0x26dfdc0", 0x26dfc50: "bl #0x26d9580", 0x26dfca4: "ldp x9, x2, [x8, #0x190]",
            0x26dfca8: "blr x9", 0x26dfcd0: "ldp x9, x1, [x8, #0x1b0]", 0x26dfcd4: "blr x9",
            0x26dfcdc: "bl #0x26dccd8", 0x3e38c88: "bl #0x98a6e30", 0x3e38cb8: "ldp x2, x1, [x8, #0x180]",
            0x3e38d10: "ldp x9, x1, [x8, #0x180]", 0x3e38bc4: "b #0x98a2800",
            0x98a28a8: "b #0x98a7bc0", 0x3e38d44: "bl #0x98a6d98", 0x3e38d48: "str x0, [x19, #0x18]",
        }
    decoder = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    for address, target in expected.items():
        i, = decoder.disasm(code(address, 4), address)
        if f"{i.mnemonic} {i.op_str}" != target:
            raise ValueError(f"原生指令不符 {address:#x} {i.mnemonic} {i.op_str}")

    vm = NativeCheck(None)
    for page in (0x3e38000, 0x989b000, 0x98a2000, 0x98a3000, 0x98a5000, 0x98a6000,
                 0x98a7000, 0x98a9000, 0x98aa000, 0x2696000):
        vm.write(page, code(page, 4096))
    for page in (0xd360000, 0xd383000):
        vm.write(page, b'\1' * 4096)  # Managed method metadata is already initialized.
    for index, slot in enumerate((0xcaf1350, 0xcad4290, 0xca92a08, 0xcacbb48)):
        pointer = 0x220000 + 8 * index
        klass = 0x221000 + 0x1000 * index
        vm.q(slot, pointer)
        vm.q(pointer, klass)
        vm.q(klass + 0xe0, 1)
        vm.q(klass + 0xb8, klass + 0x400)
    timer, stop = 0x230000, 0x100000
    vm.q(0xcb10d68, 0x220080)
    vm.q(timer, 0x225000)
    vm.q(0x225180, 0x3e38b30)
    vm.q(0x221420, ONE)

    def execute(start, end, **registers):
        vm.cpu.reg_write(reg.UC_ARM64_REG_SP, 0x2ff000)
        vm.cpu.reg_write(reg.UC_ARM64_REG_LR, stop)
        for name, value in registers.items():
            vm.put(int(name[1:]), value)
        vm.cpu.emu_start(start, end, count=3500)
        if vm.cpu.reg_read(reg.UC_ARM64_REG_PC) != end:
            raise ValueError(f"原生方法没有返回预期地址 {start:#x}")
        return vm.get(0)

    def read64(addr):
        return struct.unpack("<q", vm.cpu.mem_read(addr, 8))[0]

    # FP initializes EN5 = One / 100000, then MathUtil copies it into its threshold.
    execute(0x98a9d58, 0x98a9d88, x8=0x221000, x21=0x220000)
    execute(0x98a5710, 0x98a5724, x0=0x221000, x20=0x220008)
    epsilon = read64(0x222400)
    if epsilon != READY_EPSILON:
        raise ValueError("原生容差与模型不一致")
    dt = int(PinnedTables().fixed_timestep() * ONE)
    if buff_trigger:
        period = int(struct.unpack("<f", struct.pack("<f", buff_period_seconds))[0] * ONE)
        checks = []
        for label, steps in [("ordinary_340_ticks", [dt] * 340),
                             ("strict_epsilon_boundary", [period - epsilon, 1]),
                             ("multi_period_delta_then_zero", [3 * period, 0, 0])]:
            execute(0x3e385a4, stop, x0=timer, x1=period, x2=1)
            remaining = period
            fired = []
            for tick, delta in enumerate(steps, 1):
                remaining -= delta
                ready = remaining < epsilon
                if execute(0x3e38c2c, stop, x0=timer, x1=delta) != ready:
                    raise ValueError(f"单次 Update 就绪边界不一致 {label=} {tick=}")
                if ready:
                    if not execute(0x3e38cc4, stop, x0=timer):
                        raise ValueError("到期后单次 Next 没有续期")
                    remaining += period
                    fired.append(tick)
                if read64(timer + 0x18) != remaining:
                    raise ValueError(f"单次更新没有保留正确周期余量 {label=} {tick=}")
            checks.append(dict(case=label, updates=len(steps), trigger_ticks=fired, last_remaining_q32=remaining))
        return dict(build="CN V079 / 2.7.91", native_sha256=DIGEST, period_q32=period, step_q32=dt,
                    epsilon_q32=epsilon, checks=checks,
                    instructions={hex(a): ins for a, ins in expected.items()},
                    scope="relative_enabled_buff_updates_from_reset_without_blackboard_overrides")
    # The post-delay is allowed to start several frames after cast start.
    # Run V079 division, nearest-even round, and each iterator counter step.
    waits = []
    waiter = 0x231000
    for elapsed in (0, 1, 2, 5):
        ratio = execute(0x98a6fa4, stop, x0=30 * ONE - elapsed * dt, x1=dt)
        budget = execute(0x98a7814, 0x98a7864, x0=0x221000, x20=ratio, x21=0x220000) // ONE
        if budget != 900 - elapsed:
            raise ValueError("黑键三技能的自然结束等待帧与同版定点除法及取整不符")
        execute(0x26965f0, 0x269661c, x0=budget, x19=waiter)
        for tick in range(1, budget + 1):
            execute(0x2696600, 0x2696658 if tick == budget else 0x269661c, x19=waiter)
        waits.append(dict(elapsed_before_post_delay=elapsed, iterator_resumes=budget,
                          final_counter=struct.unpack("<I", vm.cpu.mem_read(waiter + 0x2c, 4))[0]))
    remaining = 30 * ONE - 900 * dt
    vm.q(0x224448, dt // 2)  # GlobalConsts half-frame for this fixed-step battle.
    half_frame = [execute(0x98a3334, stop, x0=value) for value in (remaining + dt, remaining)]
    vm.q(timer + 0x10, 30 * ONE)
    vm.q(timer + 0x18, remaining)
    execute(0x3e3852c, stop, x0=timer, x1=0)
    if read64(timer + 0x18) or half_frame != [0, 1]:
        raise ValueError("三十秒末帧余量或半帧校正清零结果不符")
    checks = []
    for period, ticks in [(ONE, [dt] * 900), (ONE, [ONE - epsilon, 0, 1, 3 * ONE + 479]),
                          (ONE // 2, [2 * ONE, dt, 3 * ONE]), (2 * ONE, [dt] * 150)]:
        timer_model = RecoveryTimer(period)
        vm.q(timer + 0x10, period)
        vm.q(timer + 0x18, period)
        credits = []
        for tick, delta in enumerate(ticks, 1):
            count = execute(0x3e38d64, stop, x0=timer, x1=delta)
            if count:
                if execute(0x3e38e78, stop, x0=timer, x1=count) != 1:
                    raise ValueError("原生计时器到期后未能续期")
                credits.append([tick, count])
            expected_count = timer_model.advance(delta)
            if count != expected_count or read64(timer + 0x18) != timer_model.remaining:
                raise ValueError(f"原生计时余量或入账次数不符 {period=} {tick=}")
            if execute(0x3e38348, stop, x0=timer) != timer_model.progress:
                raise ValueError(f"原生计时器进度与技力条小数部分不符 {period=} {tick=}")
        checks.append(dict(period_q32=period, updates=len(ticks), progress_checks=len(ticks),
                           credits=credits, mismatches=0))
    timer_model.change_period(3 * ONE)
    execute(0x3e38658, stop, x0=timer, x1=3 * ONE)
    if (read64(timer + 0x10), read64(timer + 0x18)) != (timer_model.period, timer_model.remaining):
        raise ValueError("改变回复速度后原生计时器保留的时间不符")
    return dict(build="CN V079 / 2.7.91", native_sha256=DIGEST, step_q32=dt, epsilon_q32=epsilon,
                native_methods=["PrecisePeriodicTimer.get_isReady", "PrecisePeriodicTimer.UpdateMultiple",
                                "PrecisePeriodicTimer.NextMultiple", "PeriodicTimer.get_progress",
                                "PeriodicTimer.ResetButKeepPastTime"],
                instruction_checks=len(expected), timer_checks=checks,
                suspendable_post_delay=dict(duration_seconds=30, waits=waits,
                                            half_frame_checks_at_899_and_900=half_frame,
                                            before_correction_q32=remaining, after_correction_q32=0),
                instructions={hex(a): instruction for a, instruction in expected.items()},
                scope="static_normal_path_with_initialized_classes_and_real_FP_arithmetic")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--buff-trigger", action="store_true", help="验证 Buff 的单次 Update / Next 周期")
    args = parser.parse_args()
    result = json.dumps(verify(buff_trigger=args.buff_trigger), ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(result, encoding="utf8")
    else:
        print(result, end="")
