"""Run the V079 FP.Round arithmetic block on positive Q32.32 frame counts."""
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM
from unicorn.arm64_const import UC_ARM64_REG_X0, UC_ARM64_REG_X20, UC_ARM64_REG_X21

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "runs/2026-11-18-cn2791-base-index/extracted/lib/arm64-v8a/libil2cpp.so"
DIGEST = "8cc0ab1328afd3c9d0d5674f4be300c5f2368a8a36d02fc293e9345e153b973e"
ONE = 1 << 32


def verify():
    image = LIB.read_bytes()
    if hashlib.sha256(image).hexdigest() != DIGEST:
        raise ValueError("基础包原生库哈希不匹配")
    branches = {
        0x274cac0: (0x26ac594, "Entity attack time to BattleFormula"),
        0x2ff44a8: (0x2ff6bc8, "ordinary cast end checks remaining cooldown"),
        0x2ff6cd4: (0x2627868, "strategy 1 reads ability remaining time"),
        0x2ff6d04: (0x98a3334, "strategy 1 tests IsInHalfFrame"),
        0x98a33bc: (0x98a2754, "remaining time compared with MathUtil.LT"),
        0x2ff44cc: (0x3e3852c, "successful cast-end correction resets timer"),
        0x2ff3780: (0x3e38724, "attack-time change keeps period progress"),
        0x26965ec: (0x98a2ae4, "fixed wait rounds frame budget"),
        0x98a2b38: (0x98a77d8, "MathUtil.RoundToInt calls FP.Round"),
    }
    for address, (destination, label) in branches.items():
        word, = struct.unpack_from("<I", image, address)
        displacement = ((word & 0x3ffffff) ^ 0x2000000) - 0x2000000
        if word >> 26 not in (5, 37) or address + 4 * displacement != destination:
            raise ValueError(f"原生普通分支不匹配 {label}")
    # This file's executable PT_LOAD maps these virtual addresses at equal file offsets.
    # Supply the initialized FP class's static One and bypass metadata initialization.
    page = 0x98A7000
    vm = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
    vm.mem_map(page, 4096)
    vm.mem_write(page, image[page:page + 4096])
    data = 0x100000
    klass, statics = data + 0x100, data + 0x400
    vm.mem_map(data, 4096)
    vm.mem_write(data, klass.to_bytes(8, "little"))
    vm.mem_write(klass + 0xe0, (1).to_bytes(4, "little"))
    vm.mem_write(klass + 0xb8, statics.to_bytes(8, "little"))
    vm.mem_write(statics + 0x20, ONE.to_bytes(8, "little"))
    rows = []
    for ratio in map(Fraction, ["90", "900/13", "68.5", "69.5"]):
        raw = int(ratio * ONE)
        vm.reg_write(UC_ARM64_REG_X0, klass)
        vm.reg_write(UC_ARM64_REG_X20, raw)
        vm.reg_write(UC_ARM64_REG_X21, data)
        vm.emu_start(0x98A7814, 0x98A7864, count=32)
        result = vm.reg_read(UC_ARM64_REG_X0)
        if result != round(Fraction(raw, ONE)) * ONE:
            raise ArithmeticError("整数帧结果与原生舍入不符")
        rows.append(dict(input_ratio=str(ratio), input_q32=raw, rounded_frames=result // ONE))
    return dict(native_sha256=DIGEST, function="FP.Round", first_instruction="0x98a7814",
                end_exclusive="0x98a7864", samples=rows, checked_branches=[
                    dict(address=hex(a), destination=hex(dest), meaning=label) for a, (dest, label) in branches.items()],
                scope="positive Q32.32 rounding block with initialized FP.One")


if __name__ == "__main__":
    print(json.dumps(verify(), ensure_ascii=False, indent=2))
