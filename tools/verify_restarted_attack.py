"""Trace V079 attack-state restart, target selection, baked event and spell delivery."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import sys

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
from unicorn import arm64_const as reg

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from arkengine.opening_scene import PackageTables, bundle_environment
from arkengine.skill_assets import _script_classes
from arkengine.mystic_storage import target_level_masks
from tools.verify_mystic_rounding import DIGEST, LIB
from tools.verify_wang_queues import NativeCheck


def mode_triggers():
    tables = PackageTables()
    key = "char_4046_ebnhlz"
    scripts = _script_classes(tables)
    result = {}
    for mode in ("Default", "S3"):
        root = ("Modes", mode)
        ref = tables._component_fields("characters", key, ("_attackTrigger",), "restart_" + mode, children=root)
        source = tables.source["restart_" + mode][key]
        raw, _ = tables.verified_bundle(source["member"])
        env = bundle_environment(raw)
        owner, = (o for o in env.objects if o.path_id == source["component_path_id"])
        binding = ref["_attackTrigger"]
        trigger = owner.assets_file.objects[binding["m_PathID"]]
        cfg = trigger.read_typetree()
        script, = scripts[trigger.serialized_type.old_type_hash.hex()]
        if (binding["m_FileID"] or (script["namespace"], script["name"]) != ("Torappu.Battle", "SelectorOrAlwaysTrigger")
                or (cfg["m_Enabled"], cfg["_keepTarget"], cfg["_minTargetNum"], cfg["_overrideSearchTargetTick"]) != (1, 0, 1, -1)):
            raise ValueError("主攻击触发器绑定不符")
        attack = tables._component_fields("characters", key, ("_waitForAttackEvent", "_interuptIfTargetDead","_escapeTime",
            "_animKey", "_chargeAnimKey", "_useChargeableGroup", "_waitForProjectileInvalid", "_projectileDestination",
            "_allowNoTarget", "_selectTargetSource","_selectTargetTiming", "_alwaysIncludeTarget",
            "_emitToInputPosWhenTargetIsInvalid", "_emitToInputRootTileWhenTargetIsInvalid"),
            "attack_" + mode, children=(*root, "Body", "Attack"))
        if any(attack[k] for k in ("_interuptIfTargetDead", "_useChargeableGroup", "_waitForProjectileInvalid","_escapeTime",
                                   "_projectileDestination", "_allowNoTarget")) or not attack["_waitForAttackEvent"]:
            raise ValueError("普通攻击事件等待或储能配置不符")
        if ((attack["_selectTargetSource"], attack["_selectTargetTiming"], attack["_alwaysIncludeTarget"]) != (2,0,1)
                or attack["_emitToInputPosWhenTargetIsInvalid"] or attack["_emitToInputRootTileWhenTargetIsInvalid"]):
            raise ValueError("输入目标锁定配置不符")
        result[mode] = dict(mode_source=source, trigger=binding, trigger_fields=cfg, script=script, attack=attack)
    if result["Default"]["trigger"] == result["S3"]["trigger"]:
        raise ValueError("两套主攻击触发器应独立")
    return result, target_level_masks(tables, key)


def metadata(image):
    base = ROOT / "runs/2026-11-18-cn2791-base-index"
    meta = bytearray((base / "extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat").read_bytes())
    digest = hashlib.sha256(meta).hexdigest()
    if digest != "cfb33cca91580e3aa19372b965fad93e184cb8e3bb3c2fef1a61c3100c89d0c0":
        raise ValueError("元数据版本不符")
    table = bytes(i ^ 0x66 for i in range(256))
    meta[:4096] = meta[:4096].translate(table)
    for start in range(4096, len(meta), 65536):
        meta[start:start + 16384] = meta[start:start + 16384].translate(table)
    header = struct.unpack_from("<68I", meta)
    slots = {"Character": {0xaa0: "Character.get_attack", 0xab0: "Character.get_attackTrigger",
            0x300: "Unit.OnLateTick", 0xb60: "Character.get_animator", 0x7b0: "Unit.PlayAnimation"},
        "CharacterAnimator": {0x320: "CharacterAnimator.OnTick", 0x400: "CharacterAnimator.PlayAnimationInternal"},
        "SelectorOrAlwaysTrigger": {0x1d0: "SelectorOrAlwaysTrigger.get_isReadyToTrig",
            0x210: "SelectorOrAlwaysTrigger.Search", 0x1c0: "SelectorTrigger.get_target"},
        "MeleeAttack": {0x370: "AbilityStandard.CastToTarget", 0x640: "EasyToStartAbility.OnWaitForPreDelay",
            0x620: "AbilityStandard.OnCastOnTarget", 0x6f0: "AbilityStandard.DoCastOnTargets"},
        "MultiChargeRangedAttack": {0x270: "Ability.get_isReady", 0x2a0:"AbstractAnimatedAbility.get_escapeTime", 0x370: "MultiChargeRangedAttack.CastToTarget",
            0x3a0: "Ability.InterruptIfNot", 0x4a0: "MultiChargeRangedAttack.OnCastStart",
            0x840: "MultiChargeRangedAttack.GetAnimKey", 0x640: "EasyToStartAbility.OnWaitForPreDelay",
            0x670: "AbilityStandard.OnSpellStart", 0x680: "AbilityStandard.ExecuteSpell",
            0x620: "MultiChargeRangedAttack.OnCastOnTarget", 0x8c0: "MultiChargeRangedAttack.CreateProjectile",
            0x6f0: "RangedAttack.DoCastOnTargets", 0x650: "RangedAttack.OnWaitForPostDelay",
            0x550: "Ability.FinishIfNot", 0x8a0: "RangedAttack.get_waitForProjectileInvalid",
            0x7c0: "EasyToStartAbility.get_postDelay", 0x260:"AbstractAnimatedAbility.get_allowNoTarget",
            0x540:"AbilityStandard.CheckAtPreCastPhase", 0x690:"AbilityStandard.DoOnHasNoTarget",
            0x5a0:"AbstractAnimatedAbility.get_selectTargetSource"},
        "ExChargeRangedAttack": {0x370:"ExChargeRangedAttack.CastToTarget",
            0x540:"AbilityStandard.CheckAtPreCastPhase",0x690:"AbilityStandard.DoOnHasNoTarget",
            0x9c0: "ExChargeRangedAttack.AddChargeTimes", 0x9d0: "ExChargeRangedAttack.CanCharge"}}
    callbacks = {0xcba6a78: "EasyToStartAbility._OnReceiveEvent", 0xca70520: "EasyToStartAbility._CheckNotReceiveEvent",
                 0xcb391b0: "AttackState.<_StartAttack>b__5_0"}
    with sqlite3.connect((base / "native-index/symbols.sqlite").resolve().as_uri() + "?mode=ro", uri=True) as db:
        enum = dict(db.execute("SELECT id,name FROM fields WHERE type_id=10009"))
        reason_values = {enum[i]:meta[header[18]+offset] for i, _, offset in
                         struct.iter_unpack("<3I", meta[header[16]:header[16]+header[17]]) if i in enum}
        if reason_values != {"NORMAL_EXIT":0,"INTERRUPTED":2,"OWNER_DEAD":4,"TARGET_DEAD":6,"PALSY":8}:
            raise ValueError("攻击结束原因的压缩有符号整数不符")
        def name(index):
            (qualified,), = db.execute("SELECT t.name || '.' || m.name FROM methods m JOIN types t "
                                       "ON t.id=m.type_id WHERE m.id=?", (index,))
            return qualified
        for addr, expected in callbacks.items():
            ptr, = struct.unpack_from("<Q", image, addr - 4096)
            word, = struct.unpack_from("<Q", image, ptr - 4096)
            if word >> 29 != 3 or name((word & 0x1fffffff) >> 1) != expected:
                raise ValueError(f"事件回调不符 {addr:#x}")
        # V079 stores these method-use cells in the data segment (VA = offset + 4096).
        # All four calls use the same concrete List<T> instantiation.
        scheduler_methods = {}
        specs, = struct.unpack_from("<Q", image, 0xc898c98 - 4096)
        for addr, expected in ((0xcb2da78, "Add"), (0xcad45f0, "AddRange"),
                               (0xcba4ab8, "get_Item"), (0xcb9ab28, "Remove")):
            ptr, = struct.unpack_from("<Q", image, addr - 4096)
            word, = struct.unpack_from("<Q", image, ptr - 4096)
            spec = (word & 0x1fffffff) >> 1
            mid, owner, args = struct.unpack_from("<iii", image, specs + 12 * spec)
            if word >> 29 != 6 or (name(mid), owner, args) != ("List`1." + expected, 11614, -1):
                raise ValueError(f"协程列表调用不符 {addr:#x}")
            scheduler_methods[hex(addr)] = dict(method=name(mid), method_spec=spec)
        for typ, vtable in slots.items():
            (offset,), = db.execute("SELECT source_offset FROM types WHERE name=? AND namespace IN "
                                    "('Torappu.Battle','Torappu.Battle.Abilities')", (typ,))
            row = struct.unpack_from("<17I8H2I", meta, offset)
            for slot, expected in vtable.items():
                index = (slot - 0x140) // 16
                word, = struct.unpack_from("<I", meta, header[36] + 4 * (row[14] + index))
                if index >= row[22] or word >> 29 != 3 or name((word & 0x1fffffff) >> 1) != expected:
                    raise ValueError(f"模板虚槽不符 {typ} {slot:#x}")
        (offset,), = db.execute("SELECT source_offset FROM types WHERE name='AttackState' AND id=11479")
        row = struct.unpack_from("<17I8H2I", meta, offset)
        if row[16] != 0x1a36:
            raise ValueError("攻击状态的实例标签不符")
    return row[16], {t: {hex(k): v for k, v in x.items()} for t, x in slots.items()}, {
        hex(k): v for k, v in callbacks.items()}, scheduler_methods


def target_dead_cooldown_probes(code):
    """Run the cancel decision, real CheckAtPreCastPhase and PeriodicTimer.Reset."""
    vm = NativeCheck(None)
    for page in (0x2629000, 0x262b000, 0x262c000, 0x3e38000, 0x98a7000):
        vm.write(page, code(page, 4096))
    # Initialized managed metadata with empty delegate replacement slots.
    vm.write(0xd34f000, b"\1" * 4096)
    vm.write(0xd360000, b"\1" * 4096)
    slot, klass, static = 0x210000, 0x211000, 0x212000
    for address in (0xcb7d480, 0xcae94f0, 0xcaf1350):
        vm.q(address, slot)
    vm.q(slot, klass)
    vm.q(klass + 0xb8, static)
    vm.q(klass + 0xe0, 1)
    vm.q(0xcb10d68, 0x213000)
    ability, vtable, timer = 0x218000, 0x219000, 0x21a000
    vm.q(ability, vtable)
    vm.q(vtable + 0x540, 0x262cf3c)
    vm.q(ability + 0x70, timer)
    remaining = 2 << 32
    samples = []
    for reason, label in ((0, "NORMAL_EXIT"), (1, "INTERRUPTED"), (3, "TARGET_DEAD")):
        for count in (0, 1):
            vm.cpu.reg_write(reg.UC_ARM64_REG_SP, 0x2ff000)
            vm.cpu.reg_write(reg.UC_ARM64_REG_LR, 0x100000)
            vm.put(0, ability)
            vm.put(1, reason)
            vm.put(2, 0)  # FinishIfNot passes forceResetCooldown=false here.
            vm.write(ability + 0x110, struct.pack("<I", count))
            vm.q(timer + 0x18, remaining)
            vm.cpu.emu_start(0x2629800, 0x100000, count=300)
            after, = struct.unpack("<Q", vm.cpu.mem_read(timer + 0x18, 8))
            expected = 0 if reason == 3 and count == 0 else remaining
            if vm.cpu.reg_read(reg.UC_ARM64_REG_PC) != 0x100000 or after != expected:
                raise ValueError("攻击结束时的剩余冷却与原生分支不符")
            samples.append(dict(reason=label, successful_spell_count=count,
                                before_q32=remaining, after_q32=after))
    return samples


def verify():
    image = LIB.read_bytes()
    if hashlib.sha256(image).hexdigest() != DIGEST:
        raise ValueError("原生库版本不符")
    tag, slots, callbacks, scheduler_methods = metadata(image)
    windows = {0x2628000: -0x30000, 0x2688000: 0x10000, 0x2ac8000: -0x40000,
               0x2ae8000: 0x50000, 0x2b48000: -0x40000, 0x2fa8000:-0x30000,
               0x3e38000:0x10000, 0x45f8000: 0x30000, 0x8ea8000: -0x30000}

    def code(addr, size):
        base = (addr & ~65535) + 0x8000
        if base <= addr and addr + size <= base + 0x4000:
            start = addr + windows[base]
            return bytes(v ^ 0x18 for v in image[start:start + size])
        return image[addr:addr + size]

    # Execute both actual generic dispatchers with the concrete Character.AttackState tag.
    vm = NativeCheck(None)
    for page in (0x8eab000, 0x8eac000, 0x8ead000, 0x9fee000):
        vm.write(page, code(page, 4096))
    dispatch = {}
    for phase, start, target in (("enter", 0x8eaba1c, 0x2af62cc), ("exit", 0x8eacb48, 0x2af6b4c)):
        vm.map(target, 4)
        vm.cpu.reg_write(reg.UC_ARM64_REG_SP, 0x2ff000)
        vm.put(8, tag)
        vm.put(20, 0x230000)
        vm.put(19, 0xffffffff)
        vm.cpu.emu_start(start, target, count=80)
        if vm.cpu.reg_read(reg.UC_ARM64_REG_PC) != target or vm.get(0) != 0x230000 or vm.get(1) != 0xffffffff:
            raise ValueError("角色状态进入/离开分派不符")
        dispatch[phase] = hex(target)

    checks = {
        "switch_and_research": {
            0x2b51d98: "ldr w20, [x0, #0x48]", 0x2b51da0: "bl #0x45f9750", 0x2b51dac: "mov w1, w20",
            0x2b51db4: "bl #0x45f9210", 0x45f9750: "mov w1, #-1", 0x45f9758: "b #0x45f93e4",
            0x45f9440: "cbz w8, #0x45f9488", 0x45f94e4: "bl #0x8eacae4", 0x45f9574: "str xzr, [x19, #0x50]",
            0x45f94e8: "ldr w21, [x19, #0x48]", 0x45f9534: "mov w1, w21", 0x45f953c: "bl #0x8eab9b8",
            0x2af6c18: "ldr x9, [x8, #0xaa0]", 0x2af6c6c: "ldr x9, [x8, #0x3a0]",
            0x2af6418: "b.gt #0x2af6438", 0x2af6430: "bl #0x2ae9cbc", 0x2af6440: "bl #0x2af6494",
            0x2ae9e34: "ldr x9, [x8, #0xab0]", 0x2ae9e64: "ldr x9, [x8, #0x210]",
            0x2acb4b8: "bl #0x2fb670c", 0x2fb6770: "b #0x2fb54d8", 0x2fb5588: "ldr x2, [x8, #0x9d0]",
            0x2acb490: "mov w1, #1", 0x2acb498: "bl #0x2ac43e4", 0x2acb4a4: "mov w0, #1",
            0x2acb4cc: "mov w1, #1", 0x2acb4d4: "b #0x2ac43e4", 0x2ac4524: "bl #0x2a79ae4",
            0x2af6608: "bl #0x2af6d50", 0x2af6e30: "ldp x9, x1, [x8, #0x1c0]",
            0x2af6e90: "csel x0, x19, xzr, ne", 0x2af66a4: "ldr x9, [x8, #0x370]",
            0x2fb52dc: "tbz w0, #0, #0x2fb5338", 0x2fb530c: "bl #0x2fb54d8",
            0x2fb5310: "tbz w0, #0, #0x2fb53dc", 0x2fb5324: "bl #0x2fb53f8", 0x2fb53d8: "b #0x262c314"},
        "synchronous_cast_and_late_animation": {
            0x262c688: "bl #0x262aefc", 0x262af88: "str w0, [x19, #0x64]", 0x262afb0: "ldr x2, [x8, #0x4a0]",
            0x2fb5cbc: "bl #0x2fb5de8", 0x2fb5e54: "bl #0x2fa30b8", 0x2fa3378: "b #0x2ff3bd4",
            0x2ff3c98: "ldr x9, [x8, #0x840]", 0x2ff3d00: "ldr x5, [x8, #0x7b0]", 0x2b4b764: "b #0x2663128",
            0x2663278: "ldr x9, [x8, #0x400]", 0x26447a8: "b #0x265647c", 0x2656614: "b #0x2656708",
            0x2656a34: "bl #0x269e7cc", 0x269e890: "strb w8, [x19, #0x41]", 0x269e918: "str s0, [x19, #0x24]",
            0x262c690: "bl #0x262c6e8", 0x262c6b8: "bl #0x2688634", 0x268873c: "bl #0x26971a0",
            0x2697250: "bl #0x2696da0", 0x267e270: "bl #0x29328c0", 0x267e300: "bl #0x268f258",
            0x267e44c: "bl #0x2696c48", 0x267e4d8: "bl #0x2932b48", 0x2932d90: "ldr x9, [x8, #0x300]",
            0x2b5305c: "ldr x9, [x8, #0xb60]", 0x2b530b4: "ldr x9, [x8, #0x320]", 0x264402c: "bl #0x2657564",
            0x265766c: "bl #0x266a444", 0x2657684: "bl #0x269f1e0", 0x269f2d8: "str s0, [x19, #0x24]",
            0x269f368: "bl #0x269f900", 0x269f9f0: "b.le #0x269fa60", 0x269fa38: "mov w1, #0x13",
            0x269fa40: "bl #0x6cdbe40"},
        "same_tick_casts_in_start_order": {
            0x2688728: "ldr x0, [x0, #0x138]", 0x268873c: "bl #0x26971a0",
            0x2697258: "ldr x22, [x19, #0x20]", 0x2697280: "ldrsw x9, [x22, #0x18]",
            0x269729c: "str x21, [x0, #0x20]!", 0x2696ccc: "stp wzr, w8, [x0, #0x18]",
            0x2696cf4: "ldr x1, [x19, #0x20]", 0x2696cfc: "bl #0x7517990",
            0x2696d20: "mov w20, wzr", 0x2696d34: "mov w1, w20", 0x2696d38: "bl #0x75173a0",
            0x2696d44: "bl #0x2696da0", 0x2696d64: "bl #0x75196dc", 0x2696d80: "add w20, w20, #1"},
        "event_latch_and_next_coroutine": {
            0x2634b78: "ldr x9, [x8, #0x640]", 0x2ff76a0: "mov w1, #0x13", 0x2ff76a8: "bl #0x2ff6df0",
            0x2ff74b0: "bl #0x98bb648", 0x2ff74d8: "bl #0x6cdbde4", 0x2ff7560: "bl #0x26957f0",
            0x2ff70f8: "mov w8, #1", 0x2ff70fc: "strb w8, [x19, #0x128]", 0x2ff710c: "ret ",
            0x2ff7168: "ldrb w8, [x19, #0x128]", 0x2ff7174: "cset w0, eq", 0x2696824: "tbz w0, #0, #0x269683c",
            0x269683c: "mov w0, wzr", 0x2696d44: "bl #0x2696da0", 0x2696efc: "tbz w0, #0, #0x2696f6c",
            0x2696f0c: "and x1, x22, #0xffffffffffffff00", 0x2696f6c: "tbz w22, #0, #0x2696fdc",
            0x2696fe0: "cbnz x0, #0x2696e70", 0x2ff7448: "bl #0x6cdbf38", 0x2ff7454: "strb wzr, [x20, #0x128]",
            0x2634788: "bl #0x275cc84", 0x2634a38: "ldr x9, [x8, #0x670]", 0x26305c8: "ldr x9, [x8, #0x680]",
            0x2630914: "ldr x9, [x8, #0x6f0]", 0x2fb70a0: "bl #0x2631ca8", 0x2fb6150: "cbz w8, #0x2fb6168",
            0x2631e14: "ldr x9, [x8, #0x620]", 0x2fb5628: "cbz w8, #0x2fb56a8", 0x2fb569c: "ldr x9, [x8, #0x9c0]",
            0x2fafef0: "b #0x2fab654", 0x2fafefc: "str w8, [x19, #0x2b8]", 0x2fb56cc: "b #0x2fb56d4",
            0x2fb5a8c: "ldr x9, [x8, #0x8c0]", 0x2fb6180: "b #0x2fb6184", 0x2fb6294: "bl #0x2683f9c"},
        "lost_only_target_before_first_spell": {
            0x2fb53a4:"ldr x9, [x8, #0x370]",0x2fb53b0:"blr x9",0x2faf5b8:"b #0x2fab9f0",
            0x2faba94:"b #0x262c314",0x2faf8cc:"bl #0x2faba98",
            0x2634770:"bl #0x262bf64", 0x2634a44:"tbz w0, #0, #0x2634bc8", 0x2634a50:"tbz w0, #0, #0x2634bc8",
            0x2634a58:"bl #0x262befc", 0x2634a5c:"add w21, w0, #1", 0x2634a68:"bl #0x262bf64",
            0x262bf54:"ldr w0, [x19, #0x110]", 0x2fb52d0:"bl #0x9b4518c", 0x2fb531c:"mov w1, #1",
            0x2fb5468:"strb w9, [x20, #0x29a]", 0x2fb5624:"ldrb w8, [x21, #0x29a]",
            0x2fb6588:"ldrb w8, [x19, #0x29a]", 0x2fb658c:"cbz w8, #0x2fb6618",
            0x2fb5338:"ldrb w9, [x20, #0x26c]", 0x2fb5668:"mov w1, #4",
            0x2fafed0:"cmp w20, w0", 0x2fafee0:"add w1, w0, #1",
            0x2631dbc:"tbz w0, #0, #0x2631ebc", 0x2fb70dc:"tbz w0, #0, #0x2fb7460", 0x2fb7460:"mov w0, wzr",
            0x26309c8:"tbz w23, #0, #0x26309d4", 0x26309f4:"ldr x9, [x8, #0x690]",
            0x2ff327c:"bl #0x262bd9c", 0x262be14:"ldr x9, [x8, #0x5a0]", 0x262be28:"cset w0, eq",
            0x2ff328c:"ldrb w8, [x19, #0x145]", 0x2630c24:"tbz w0, #0, #0x2630ce8",
            0x2630cfc:"mov w1, #3", 0x2630d04:"mov w2, wzr", 0x2630d08:"ldr x9, [x8, #0x550]",
            0x262a46c:"bl #0x2629800", 0x2629894:"cmp w20, #3", 0x26298bc:"ldr x9, [x8, #0x540]",
            0x262cf98:"bl #0x262befc", 0x262cfa4:"cset w0, eq", 0x26298c8:"tbz w0, #0, #0x26298dc",
            0x26298d4:"mov w1, wzr", 0x26298d8:"b #0x2629880", 0x2629890:"b #0x3e3852c",
            0x3e3855c:"tbz w20, #0, #0x3e38568", 0x3e38580:"mov w0, wzr", 0x3e38590:"str x0, [x19, #0x18]",
            0x262a4b0:"blr x8", 0x2af7078:"cmp w20, #1", 0x2af70e8:"tbz w0, #0, #0x2af7104",
            0x2af7100:"b #0x2af6a08", 0x2af6aac:"bl #0x2ae9cbc", 0x2af6abc:"bl #0x2af6494"},
        "continued_attack_and_full_storage_idle": {
            0x2af6fcc:"bl #0x266d70c", 0x2af7004:"ldr x9, [x8, #0x2a0]", 0x2ff3380:"ldr s8, [x19, #0x18c]",
            0x2af7038:"bl #0x98a6d98", 0x2af703c:"str x0, [x19, #0x18]",
            0x2af3194:"bl #0x2ae9ef8", 0x2af31e0:"ldr x5, [x8, #0x7b0]", 0x2af31fc:"br x5",
            0x2634ca8: "ldr x9, [x8, #0x650]", 0x2fbee04: "ldr x9, [x8, #0x8a0]",
            0x2fbee10: "tbz w0, #0, #0x2fbeff0", 0x2fbeff8: "bl #0x2ff6fbc", 0x2ff7850: "ldr x9, [x8, #0x7c0]",
            0x2ff6b58: "ldr x21, [x19, #0x120]", 0x2ff6b78: "ldr x1, [x19, #0x130]",
            0x2ff6b80: "bl #0x98a6e30", 0x2ff6b90: "bl #0x98a6e30", 0x2ff7860: "bl #0x2695760",
            0x26965ec: "bl #0x98a2ae4", 0x26965f8: "stp w8, wzr, [x19, #0x28]",
            0x269660c: "add w8, w8, #1", 0x2696618: "b.ge #0x2696658", 0x2696658: "mov w0, wzr",
            0x2634b08: "ldr x9, [x8, #0x550]", 0x262a46c: "bl #0x2629800", 0x262a4b0: "blr x8",
            0x2af667c: "bl #0x262b434", 0x2af707c: "b.eq #0x2af7104", 0x2af70dc: "ldr x9, [x8, #0x270]",
            0x2af7100: "b #0x2af6a08", 0x2af6aac: "bl #0x2ae9cbc", 0x2af6abc: "bl #0x2af6494",
            0x2af6b14: "bl #0x98a7bcc", 0x2af6b2c: "mov w1, #1", 0x2af32e0: "bl #0x2af2950",
            0x2af3310: "bl #0x2ae9be4", 0x2af335c: "bl #0x2ae9cbc", 0x2af3368: "mov w1, #2",
            0x2ac44c0: "bl #0x2929cf0", 0x2ac44c8: "tbnz w19, #0, #0x2ac44d4"},
    }
    decoder = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    for group in checks.values():
        for addr, expected in group.items():
            line, = decoder.disasm(code(addr, 4), addr)
            if line.mnemonic + " " + line.op_str != expected:
                raise ValueError(f"原生指令不符 {addr:#x}")
    modes, masks = mode_triggers()
    if masks["status"] != "target_level_masks":
        raise ValueError("主攻击与额外弹的选择器没有解析完成")
    for page in (0x2ff7000, 0x2696000):
        vm.write(page, code(page, 4096))
    ability, iterator = 0x230000, 0x240000
    predicates = []
    for receive in (False, True):
        if receive:
            vm.put(19, ability)
            vm.cpu.emu_start(0x2ff70f8, 0x2ff7100)
        vm.cpu.reg_write(reg.UC_ARM64_REG_SP, 0x2ff000)
        vm.put(19, ability)
        vm.cpu.emu_start(0x2ff7168, 0x2ff7178)
        waiting = bool(vm.get(0))
        if waiting == receive:
            raise ValueError("事件回执与原生等待谓词不符")
        predicates.append(dict(received=receive, keep_waiting=waiting))
    # The first frame initializes and yields. The resumed native counter increments exactly once per update.
    # Feed positive residual budgets well away from a half-frame tie.
    step = Fraction(PackageTables().fixed_timestep())
    samples = []
    for duration, elapsed in ((Fraction(3), 21), (Fraction(3), 13), (Fraction(30, 13), 16), (Fraction(30, 13), 10)):
        budget = round((duration - elapsed * step) / step)
        vm.q(iterator + 0x28, budget)
        for remaining_update in range(1, budget + 1):
            vm.put(19, iterator)
            vm.cpu.emu_start(0x2696600, 0, count=7)
            expired = vm.cpu.reg_read(reg.UC_ARM64_REG_PC) == 0x2696658
            if expired != (remaining_update == budget):
                raise ValueError("后摇等待结束帧与原生计数不符")
        samples.append(dict(duration=str(duration), frames_elapsed_when_post_wait_begins=elapsed,
                            native_counted_post_wait_frames=budget, continuation_offset=elapsed + budget))
    return dict(native_sha256=DIGEST, state_tag=hex(tag), executed_dispatch=dispatch,
        virtual_slots=slots, callback_operands=callbacks, scheduler_list_methods=scheduler_methods,
        prefab=modes, target_level_masks=masks,
        event_latch_samples=predicates, post_wait_samples=samples, target_dead_cooldown=target_dead_cooldown_probes(code),
        instructions={g: {hex(k): v.strip() for k, v in row.items()} for g, row in checks.items()},
        timing=dict(first_sample_offset=0, key_offset="samples_to_key - 1", spell_offset_from_key=1,
            conditions=["输入阶段或确定性协程阶段即时开播，角色已运行且当前状态为 ATTACK，状态转换未排队",
                        "无替换钩子，施放成功，确定性有效烘焙轨道从零起算，该角色参与同帧晚更新",
                        "事件订阅有效，等待项已经挂起且未超时，下一帧协程正常更新，来源及目标均通过许可"],
            lost_target="单一锁定目标失效且未成功施放第一段时，TARGET_DEAD(3) 将剩余冷却清零。攻击状态的结束回调同帧重搜并可重新起手。",
            no_target_recharge="重搜时没有合格目标且仍可储能，会设置储能动作标志。普通模式启用 Attack_Charge，"
                               "在烘焙事件后的施放协程才增加库存。spellCnt 统计本次施放的成功段数，独立于现有库存。",
            lost_target_scope="仅离开原射程仍可向起手时锁定且仍有效的同一目标发射。存在可用储能弹时，子攻击有单独的施放路径，"
                              "这组冷却探针不决定其能否出弹、是否已消耗及自身冷却。对象失效与离开攻击范围要分别判断。",
            continuation="后摇正余量、正常回调时 ATTACK 仍有效且冷却就绪；成功续起与回调在同一帧，晚更新采首样",
            full_storage_idle="没有可攻击目标且到达退出时间可转 IDLE。其每次正常状态更新都尝试主攻击重搜；黑键的触发器强制搜索，覆盖普通选择器节流"),
        scope="主攻击重搜使用目的模式的触发器，额外弹另走目标验证。一次晚更新通知只置位；录像未逐帧读取运行时计数或弹体。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    data = json.dumps(verify(), indent=2, ensure_ascii=False)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(data + "\n", encoding="utf-8")
    else:
        print(data)
