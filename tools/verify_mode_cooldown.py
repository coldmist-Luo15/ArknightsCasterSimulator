"""Verify the ordinary and S3 attack reattachment path in the frozen V079 client."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import sys

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
from unicorn import arm64_const as reg

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.fixed import ONE
from arkengine.mystic_storage import charge_limits, redistribute_charges
from arkengine.opening_scene import PackageTables, bundle_environment
from arkengine.skill_assets import _script_classes
from verify_mystic_rounding import DIGEST, LIB
from verify_wang_queues import NativeCheck


def attack_components():
    tables = PackageTables()
    scripts = _script_classes(tables)
    key = "char_4046_ebnhlz"
    bindings = {}
    for mode in ("Default", "S3"):
        values = tables._component_fields("characters", key, ("_chargeAnimKey", "_interruptAbilityOnDetach", "_chargeAbility"),
            "mode_attack", children=("Modes", mode, "Body", "Attack"))
        evidence = tables.source["mode_attack"][key]
        raw, _ = tables.verified_bundle(evidence["member"])
        env = bundle_environment(raw)
        obj, = (o for o in env.objects if o.path_id == evidence["component_path_id"])
        digest = obj.serialized_type.old_type_hash.hex()
        script, = scripts[digest]
        if (script["namespace"], script["name"], script["assembly"]) != (
                "Torappu.Battle.Abilities", "MultiChargeRangedAttack", "Assembly-CSharp.dll"):
            raise ValueError("普通或技能模式的主攻击类型不符")
        objects = obj.assets_file.objects
        counter = objects[values["_chargeAbility"]["m_PathID"]].read_typetree()
        holder = objects[counter["m_GameObject"]["m_PathID"]].read_typetree()
        effects = []
        for entry in holder["m_Component"]:
            emitter = objects[entry["component"]["m_PathID"]]
            if emitter.type.name == "MonoBehaviour":
                groups = emitter.read_typetree().get("_chargeEffectGroups", [])
                effects.extend(effect["_effects"][0] for g in groups for effect in g["effects"] if effect["_effects"])
        bindings[mode] = dict(values=values, source=evidence, properties_hash=digest, script=script,
                              charge_component_effects=effects)
    return bindings


def check_virtual_slots(image):
    base = ROOT / "runs/2026-11-18-cn2791-base-index"
    meta = bytearray((base / "extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat").read_bytes())
    digest = hashlib.sha256(meta).hexdigest()
    if digest != "cfb33cca91580e3aa19372b965fad93e184cb8e3bb3c2fef1a61c3100c89d0c0":
        raise ValueError("V079 元数据哈希不符")
    table = bytes(i ^ 0x66 for i in range(256))
    meta[:4096] = meta[:4096].translate(table)
    for start in range(4096, len(meta), 65536):
        meta[start:start+16384] = meta[start:start+16384].translate(table)
    header = struct.unpack_from("<68I", meta)
    # Both data PT_LOADs in this pinned ELF have file offset = VA - 0x1000.
    for slot, name in ((0xcabd298, b"times"), (0xcae34f0, b"times_2")):
        pointer, = struct.unpack_from("<Q", image, slot-0x1000)
        tag, = struct.unpack_from("<Q", image, pointer-0x1000)
        if tag >> 29 != 5 or not tag & 1:
            raise ValueError("预期为 IL2CPP 字符串常量")
        index = (tag & 0x1fffffff) >> 1
        size, offset = struct.unpack_from("<II", meta, header[2]+8*index)
        if meta[header[4]+offset:header[4]+offset+size] != name:
            raise ValueError("储能上限黑板键不符")
    expected = {
        "MultiChargeRangedAttack": {0x340: "AbstractAnimatedAbility.DoAttach", 0x350: "Ability.DoDetach",
            0x400: "RangedAttack.Reset", 0x410: "AbilityStandard.CleanupForNextCast",
            0x4c0: "MultiChargeRangedAttack.OnAttached",
            0x4d0: "MultiChargeRangedAttack.OnDetached"},
        "Character": {0xce0: "Unit.OnSwitchMode", 0x960: "Unit.OnAttackRangeChanged"},
    }
    with sqlite3.connect((base / "native-index/symbols.sqlite").resolve().as_uri()+"?mode=ro", uri=True) as db:
        for concrete, slots in expected.items():
            (offset,), = db.execute("SELECT source_offset FROM types WHERE name=? AND namespace IN "
                                    "('Torappu.Battle', 'Torappu.Battle.Abilities')", (concrete,))
            typ = struct.unpack_from("<17I8H2I", meta, offset)
            for byte_offset, expected_name in slots.items():
                slot = (byte_offset - 0x140) // 16
                encoded, = struct.unpack_from("<I", meta, header[36] + 4*(typ[14]+slot))
                method = (encoded & 0x1fffffff) >> 1
                (name, row), = db.execute("SELECT t.name||'.'||m.name,m.source_offset FROM methods m "
                                          "JOIN types t ON t.id=m.type_id WHERE m.id=?", (method,))
                if (slot >= typ[22] or encoded != 0x60000001 + 2*method or name != expected_name
                        or struct.unpack_from("<H", meta, row+28)[0] != slot):
                    raise ValueError(f"元数据虚槽不符 {concrete} {byte_offset:#x} {name}")
    return {key: {hex(slot): name for slot, name in slots.items()} for key, slots in expected.items()}


def verify():
    image = LIB.read_bytes()
    if hashlib.sha256(image).hexdigest() != DIGEST:
        raise ValueError("V079 原生库哈希不符")
    windows = {0x2628000: -0x30000, 0x2688000: 0x10000, 0x2748000: -0x40000, 0x2b48000: -0x40000,
               0x2b58000: 0, 0x2fa8000: -0x30000, 0x2fb8000: 0x10000, 0x2fe8000: 0x50000,
               0x3e38000: 0x10000, 0x98a8000: -0x30000}

    def code(address, size):
        base = (address & ~0xffff) + 0x8000
        if base in windows and base <= address and address + size <= base+0x4000:
            offset = address + windows[base]
            return bytes(v ^ 0x18 for v in image[offset:offset+size])
        return image[address:address+size]

    instructions = {
        0x2b58fb4: "ldr x0, [x0, #0x40]", 0x2b5932c: "ldr x21, [x19, #0x90]",
        0x2b59338: "ldr x20, [x19, #0x40]", 0x2b5936c: "str x20, [x0, #0x20]!",
        0x2b4aaf4: "bl #0x2b4e8c8", 0x2b4ab1c: "bl #0x2b4ea60", 0x2b4ab48: "ldr x9, [x8, #0xce0]",
        0x2b4e994: "ldr x21, [x19, #0x90]", 0x2b4e9fc: "bl #0x2628b3c",
        0x2755e9c: "mov w8, #1", 0x2755eac: "strb w8, [x19, #0x89]", 0x2749c8c: "ldrb w0, [x19, #0x89]",
        0x2b4ebec: "bl #0x2749c24", 0x2b4ebf4: "ldr x22, [x19, #0x90]", 0x2b4ec60: "bl #0x2628a7c",
        0x2628b28: "ldr x3, [x8, #0x340]", 0x2ff3b84: "bl #0x2628c6c",
        0x2628d4c: "ldr x9, [x8, #0x400]", 0x2fba36c: "bl #0x262998c",
        0x2629ae0: "ldr x20, [x19, #0x70]", 0x2629b18: "mov w2, wzr", 0x2629b24: "b #0x3e385a4",
        0x2ff3b8c: "ldr x20, [x19, #0x70]", 0x2ff3bcc: "b #0x3e38658",
        0x2b51d78: "tbz w21, #0, #0x2b51db8", 0x2b51da0: "bl #0x45f9750", 0x2b51db4: "bl #0x45f9210",
        0x2b51dd8: "ldr x9, [x8, #0x960]", 0x2b51e08: "b #0x270b2d4",
        0x2fb50a4: "cbz w8, #0x2fb50cc", 0x2fb50c8: "bl #0x2628a7c",
        0x2fb50e4: "cbz w8, #0x2fb5104", 0x2fb51d0: "bl #0x2628b3c",
        0x262c690: "bl #0x262c6e8", 0x262c6ac: "mov x0, x19", 0x262c6b0: "mov x1, x20",
        0x262c6b8: "bl #0x2688634", 0x268873c: "bl #0x26971a0",
        0x2628f70: "cbz w8, #0x2628f98", 0x2629048: "ldr x9, [x8, #0x410]",
        0x2629050: "blr x9", 0x262d018: "bl #0x2629b2c", 0x2629bac: "mov x0, x19",
        0x2629bb4: "bl #0x2688980", 0x2688a84: "mov x1, x19", 0x2688a98: "b #0x2697548",
        0x2697600: "ldr x23, [x22, #0x18]", 0x2697614: "mov x1, x19",
        0x2697620: "tbz w0, #0, #0x2697654", 0x2697628: "bl #0x2697094",
        0x2fe9344: "ldr x22, [x8, #0x20]", 0x2fe9368: "bl #0x2628354",
        0x2fe9378: "bl #0x2faf19c", 0x2faf204: "str x19, [x20, #0x2d8]",
        0x2fab8d8: "adrp x8, #0xcabd000", 0x2fab8dc: "ldr x8, [x8, #0x298]",
        0x2fab8f0: "bl #0x431f3b0", 0x2faf138: "adrp x8, #0xcae3000",
        0x2faf13c: "ldr x8, [x8, #0x4f0]", 0x2faf150: "bl #0x431f3b0",
        0x2faf168: "cbz w8, #0x2faf078", 0x2faf174: "add w8, w0, w20",
        0x2faf178: "str w8, [x19, #0x2bc]", 0x2faf18c: "mov w1, wzr",
        0x2faf194: "b #0x2fab738", 0x2faf360: "bl #0x2fe9878", 0x2faf4d8: "bl #0x2fe9780",
    }
    decoder = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    for address, expected in instructions.items():
        i, = decoder.disasm(code(address, 4), address)
        if f"{i.mnemonic} {i.op_str}" != expected:
            raise ValueError(f"模式切换指令不符 {address:#x}")

    vm = NativeCheck(None)
    for page in (0x3e38000, 0x98a6000, 0x98a7000, 0x98aa000):
        vm.write(page, code(page, 4096))
    vm.write(0xd360000, b'\1'*4096)
    vm.write(0xd383000, b'\1'*4096)
    for i, address in enumerate((0xcaf1350, 0xca92a08)):
        slot, klass = 0x220000 + i*8, 0x221000 + i*4096
        vm.q(address, slot)
        vm.q(slot, klass)
        vm.q(klass+0xe0, 1)
    timer, stop = 0x230000, 0x100000
    samples = []
    for first, second in ((3*ONE, 3*ONE), (2*ONE, 3*ONE), (3*ONE, 2*ONE)):
        vm.q(timer+0x10, 9*ONE)
        vm.q(timer+0x18, 8*ONE)
        for start, period in ((0x3e385a4, first), (0x3e38658, second)):
            vm.cpu.reg_write(reg.UC_ARM64_REG_SP, 0x2ff000)
            vm.cpu.reg_write(reg.UC_ARM64_REG_LR, stop)
            vm.put(0, timer)
            vm.put(1, period)
            vm.put(2, 0)
            vm.cpu.emu_start(start, stop, count=1000)
            remaining = struct.unpack("<q", vm.cpu.mem_read(timer+0x18, 8))[0]
            expected = 0 if start == 0x3e385a4 else max(0, second-first)
            if vm.cpu.reg_read(reg.UC_ARM64_REG_PC) != stop or remaining != expected:
                raise ArithmeticError("重新附着的周期或余量与原生指令不符")
        samples.append(dict(first_period_q32=first, second_period_q32=second, final_remaining_q32=remaining))
    for page in (0x2fab000, 0x2faf000, 0x2fe9000, 0x90e0000, 0x98a4000):
        vm.write(page, code(page, 4096))
    vm.write(0xd355000, b'\1'*4096)
    for i, address in enumerate((0xcbc09e0, 0xcb20cf8, 0xcad4290, 0xcae0240)):
        slot, klass = 0x231000 + i*8, 0x232000 + i*4096
        vm.q(address, slot)
        vm.q(slot, klass)
        vm.q(klass+0xe0, 1)
        vm.q(klass+0xb8, klass+0x400)
    tables = PackageTables()
    limits = charge_limits(tables, dict(operator_id="char_4046_ebnhlz", skill_id="skchr_ebnhlz_3",
        elite=2, level=90, potential=6, module="MSC-Y", module_ids=["uniequip_003_ebnhlz"], module_level=3))
    source, target, group = 0x240000, 0x241000, 0x242000
    vm.q(source+0x2d8, group)
    vm.q(target+0x2d8, group)
    def run_slice(start, end, storage):
        vm.cpu.reg_write(reg.UC_ARM64_REG_SP, 0x2fe000)
        vm.put(19, storage)
        vm.cpu.emu_start(start, end, count=2000)
        if vm.cpu.reg_read(reg.UC_ARM64_REG_PC) != end:
            raise ArithmeticError("储能移交原生片段未到结束位置")
    transfers = []
    for mode, normal, extra in (("S3", 0, 0), ("S3", 1, 0), ("S3", 3, 1),
                                 ("Default", 0, 1), ("Default", 0, 2), ("Default", 0, 4)):
        capacity = limits["modes"][mode]
        vm.q(source+0x278, normal)
        vm.q(source+0x2b8, extra)
        run_slice(0x2faf4b8, 0x2faf4ec, source)
        if (struct.unpack("<ii", vm.cpu.mem_read(group+0x120, 8)) != (normal, extra) or
                any(vm.cpu.mem_read(source+offset, 4) != bytes(4) for offset in (0x278, 0x2b8))):
            raise ArithmeticError("旧组件储能同步/清零不符")
        vm.q(target+0x280, capacity["normal_limit"])
        vm.q(target+0x2bc, capacity["extra_limit"])
        run_slice(0x2faf344, 0x2faf3f4, target)
        observed = tuple(struct.unpack("<i", vm.cpu.mem_read(target+offset, 4))[0] for offset in (0x278, 0x2b8))
        if observed != redistribute_charges(normal, extra, normal_limit=capacity["normal_limit"],
                                            extra_limit=capacity["extra_limit"]):
            raise ArithmeticError("储能仓位重分配与原生代码不符")
        transfers.append(dict(destination=mode, incoming=[normal, extra], resulting=list(observed)))
    return dict(native_sha256=DIGEST, mode_attack_components=attack_components(), virtual_slots=check_virtual_slots(image),
                charge_limits=limits, charge_transfers=transfers, charge_sources=tables.source,
                instruction_checks={hex(a): ins for a, ins in instructions.items()}, timer_samples=samples,
                scope="Configuration and native charge transfer do not identify any sphere by its video color. "
                      "Initialized ordinary actor, distinct modes, attack detached and successfully reattached, "
                      "same cooldown on both reads for zero remaining. State restart, targeting, casting and "
                      "later buffs may affect when another attack actually starts.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = json.dumps(verify(), ensure_ascii=False, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(result + "\n", encoding="utf-8")
    print(result)
