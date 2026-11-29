"""Compare the V079 magic-resistance block and ordinary HP boundary with the model."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

from unicorn import UC_HOOK_CODE, arm64_const as reg

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.damage import HP_EPSILON, MINIMUM_RATIO, ordinary_arts_hit
from arkengine.fixed import ONE
from verify_mystic_rounding import DIGEST, LIB
from verify_wang_queues import NativeCheck


def verify():
    data = LIB.read_bytes()
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError("不支持该客户端版本")
    vm = NativeCheck(None)
    for page in (0x26ab000, 0x26ac000, 0x274c000, 0x2756000, 0x275c000, 0x98a2000, 0x98a5000,
                 0x98a6000, 0x98a7000, 0x98a9000, 0x98aa000, 0x9d7e000, 0x9d7f000):
        if page in (0x26ab000, 0x98a9000, 0x98aa000):
            block = bytes(b ^ 0x18 for b in data[page-0x30000:page-0x30000+4096])
        else:
            block = data[page:page+4096]
        vm.write(page, block)

    stop, stack, enemy = 0x100000, 0x2fe000, 0x240000
    for page in (0xd350000, 0xd383000):
        vm.write(page, b'\1' * 4096)  # managed metadata has already been initialized
    slots = {}
    for index, (name, address) in enumerate([("formula", 0xca7c990), ("fp", 0xcaf1350),
                                               ("tsmath", 0xca92a08), ("mathutil", 0xcad4290)]):
        slot = 0x220000 + 8 * index
        klass = 0x221000 + 0x1000 * index
        slots[name] = slot
        vm.q(address, slot)
        vm.q(slot, klass)
        vm.q(klass + 0xe0, 1)
        vm.q(klass + 0xb8, klass + 0x400)

    def read64(address):
        return struct.unpack("<q", vm.cpu.mem_read(address, 8))[0]

    def run(start, end, **registers):
        for name, value in registers.items():
            vm.put(int(name[1:]), value)
        vm.cpu.ctl_flush_tb()  # Successive partial runs stop at different basic-block boundaries.
        vm.cpu.emu_start(start, end, count=2500)
        if vm.cpu.reg_read(reg.UC_ARM64_REG_PC) != end:
            raise ValueError(f"原生片段未到达结束位置 {start:#x}")
        return vm.get(0)

    # Execute BattleFormula's static minimum-factor initialization and the
    # existing V079 FP.EN5 -> MathUtil tolerance initialization.
    vm.cpu.reg_write(reg.UC_ARM64_REG_SP, stack)
    run(0x26accbc, 0x26accdc, x19=slots["formula"])
    factor = read64(0x221400)
    vm.q(0x222420, ONE)  # FP.One initialized earlier in the same static constructor.
    run(0x98a9d58, 0x98a9d88, x8=0x222000, x21=slots["fp"])
    run(0x98a5710, 0x98a5724, x0=0x222000, x20=slots["mathutil"])
    if (factor, read64(0x224400)) != (MINIMUM_RATIO, HP_EPSILON):
        raise ArithmeticError("原生初始化常量不符")

    resistance = 0

    def supply_resistance(cpu, address, size, user):
        if vm.get(0) != enemy:
            raise ArithmeticError("传入法抗读取器的实体不符")
        vm.returned(resistance)

    vm.cpu.hook_add(UC_HOOK_CODE, supply_resistance, begin=0x274cfe0, end=0x274cfe0)
    checked = 0
    boundaries = []
    for attack in (0, 1, ONE // 2, ONE, 1731 * ONE + 75, 2550 * ONE):
        for resistance in (-ONE, 0, ONE // 2, 25 * ONE, 95 * ONE - 1, 95 * ONE, 150 * ONE):
            vm.cpu.reg_write(reg.UC_ARM64_REG_SP, stack)
            vm.q(stack + 0x78, stop)  # LR restored by the formula's epilogue
            raw = run(0x26abbc4, stop, x19=attack, x20=0, x21=enemy, x22=0,
                      x23=slots["formula"], x24=slots["fp"], x27=slots["tsmath"])
            for remaining in (-1, 0, HP_EPSILON-1, HP_EPSILON, HP_EPSILON+1, ONE):
                hp = raw + remaining
                if hp <= HP_EPSILON:
                    continue
                predicted = ordinary_arts_hit(attack_raw=attack, resistance_raw=resistance, hp_raw=hp)
                vm.cpu.reg_write(reg.UC_ARM64_REG_SP, stack)
                vm.cpu.reg_write(reg.UC_ARM64_REG_LR, stop)
                run(0x275c07c, 0x275c08c, x24=hp, x23=-raw)
                intended = vm.get(0)
                run(0x2756df8, 0x2756e10, x19=enemy, x24=intended, x23=0, x25=hp)
                # HP-full notification between these slices has no receiver effects here.
                zero = run(0x2756e5c, 0x2756ea4, x19=enemy, x29=slots["fp"], x28=slots["mathutil"])
                run(0x2756ea4, 0x2756ec8 if zero else 0x2756ef8)
                stored = read64(enemy + 0x40)
                vm.cpu.reg_write(reg.UC_ARM64_REG_LR, stop)
                alive = bool(run(0x98a24e8, stop, x0=stored, x1=0))
                if (predicted.damage_raw, predicted.hp_after_raw, predicted.alive_after) != (raw, stored, alive):
                    raise ArithmeticError(f"法伤差分失败 {attack=} {resistance=} {hp=}")
                checked += 1
                if attack == ONE and resistance == 150 * ONE:
                    boundaries.append(dict(hp_before=hp, damage=raw, stored_hp=stored, alive=alive))
    return dict(native_sha256=DIGEST, compared_cases=checked, minimum_ratio_raw=factor,
                percent_literal_hex=data[0x9d7e6d4:0x9d7e6d8].hex(), hp_epsilon=HP_EPSILON,
                boundaries=boundaries, formula_entry="0x26abbc4",
                formula_resistance_getter="0x274cfe0", hp_delta="0x275c07c",
                hp_store="0x2756e0c", hp_zero_store="0x2756ec4", alive_test="0x98a24e8",
                scope="Conditional on the magic-resistance branch, supplied final ATK and sampled RES, "
                      "unchanged damage modifier, ordinary HP with no interventions, and running entity. "
                      "The damage-type dispatch table, OnHpZero continuation, stage counters and actual "
                      "game execution are outside the differential check.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    payload = json.dumps(verify(), ensure_ascii=False, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(payload + "\n", encoding="utf-8")
    print(payload)
