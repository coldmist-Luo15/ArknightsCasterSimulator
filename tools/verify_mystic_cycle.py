"""Check the V079 normal battle clock, charge event and actor timer against local ARM64 code."""
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import struct
import sys

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM
from unicorn.arm64_const import UC_ARM64_REG_S0, UC_ARM64_REG_S9, UC_ARM64_REG_S10

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine.mystic_cycle import baked_key_sample
from arkengine.opening_scene import PinnedTables
from tools.verify_mystic_rounding import DIGEST, LIB


def verify():
    raw = LIB.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError("V079 原生库不符")
    # Ordinary game tick, BORN timer, storage, and captured duration at cast start.
    expected = {
        0x9896518: "bl #0x9b4c1f8", 0x9896538: "bl #0x98a6c6c", 0x9896548: "str x0, [x9, #0x40]",
        0x2675cac: "ldr x9, [x9, #0x40]", 0x2675cb0: "str x9, [x8, #0x48]",
        0x26746a8: "ldr x0, [x9, #0x48]", 0x267e05c: "bl #0x2674630",
        0x267e270: "bl #0x29328c0", 0x267e300: "bl #0x268f258", 0x267e44c: "bl #0x2696c48",
        0x2af2d1c: "b #0x2ae0408", 0x2ae0598: "str x0, [x21]",
        0x2af2e90: "bl #0x98a6e30", 0x2af2eb4: "bl #0x98a7bd8", 0x98a7bdc: "cset w0, le",
        0x2af2ed0: "b #0x2af2eec", 0x2af3000: "b #0x82b2558",
        0x2af335c: "bl #0x2ae9cbc", 0x2af3368: "mov w1, #2", 0x2af6440: "bl #0x2af6494",
        0x2fb530c: "bl #0x2fb54d8", 0x2fb5324: "bl #0x2fb53f8",
        0x2fb5670: "bl #0x2fac1ec", 0x2fb569c: "ldr x9, [x8, #0x9c0]",
        0x2fafee0: "add w1, w0, #1", 0x2fafef0: "b #0x2fab654",
        0x2ff3db8: "str x0, [x19, #0x120]", 0x2ff768c: "str x0, [x20, #0x130]",
        0x2ff76a0: "mov w1, #0x13", 0x2ff76a8: "bl #0x2ff6df0",
        0x2ff6b58: "ldr x21, [x19, #0x120]", 0x2ff6b78: "ldr x1, [x19, #0x130]",
        0x2ff6b80: "bl #0x98a6e30", 0x2ff6b90: "bl #0x98a6e30",
        0x2ff7860: "bl #0x2695760", 0x2af7100: "b #0x2af6a08", 0x2af6abc: "bl #0x2af6494",
        0x269f2d0: "fmul s0, s9, s0", 0x269f2d4: "fadd s0, s10, s0",
        0x269f2d8: "str s0, [x19, #0x24]", 0x269f368: "bl #0x269f900",
        0x269f9e4: "ldr s0, [x19, #0x24]", 0x269f9ec: "fcmp s0, s1", 0x269f9f0: "b.le #0x269fa60",
    }
    decoder = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    for address, instruction in expected.items():
        line, = decoder.disasm(raw[address:address + 4], address)
        if line.mnemonic + " " + line.op_str != instruction:
            raise ValueError(f"原生指令不符 {address:#x} {instruction}")
    tables = PinnedTables()
    dt = tables.fixed_timestep()
    vm = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
    page = 0x269f000
    vm.mem_map(page, 4096)
    vm.mem_write(page, raw[page:page + 4096])
    bits = lambda n: int.from_bytes(struct.pack("<f", n), "little")
    rows = []
    for key, speed in [(0.666667, 1), (0.666667, 1.3), (0.4, 1), (0.4, 1.3)]:
        previous = bits(0)
        for ticks in range(1, 100):
            vm.reg_write(UC_ARM64_REG_S0, bits(dt))
            vm.reg_write(UC_ARM64_REG_S9, bits(speed))
            vm.reg_write(UC_ARM64_REG_S10, previous)
            vm.emu_start(0x269f2d0, 0x269f2d8, count=2)
            current = vm.reg_read(UC_ARM64_REG_S0)
            if current > bits(key):  # Ordered positive finite binary32 values.
                break
            previous = current
        count, elapsed = baked_key_sample(key, speed, dt)
        if ticks != count or current != bits(elapsed):
            raise AssertionError("动画键计算与 ARM64 样本不一致")
        rows.append(dict(seconds=key, playback_speed=speed, bake_updates=ticks))
    delta = Fraction(dt)
    return dict(native_sha256=DIGEST, time_manager=tables.source["time_manager"], timestep_seconds=dt,
                timestep_q32=int(delta * 2**32), timer_one_second_after_30_ticks_q32=int((1 - 30*delta)*2**32),
                baked_samples=rows, instructions={hex(k): v for k, v in expected.items()})


if __name__ == "__main__":
    print(json.dumps(verify(), ensure_ascii=False, indent=2))
