"""Verify startup ordering for CN V079 replacement, toggle and attachment caster skills."""
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from arkengine.animation_assets import read_skin_actions
from arkengine.caster_catalog import target_casters
from arkengine.caster_prefabs import _prefab
from arkengine.opening_scene import PinnedTables
from tools.v079_instructions import check_sites
from tools.verify_mystic_rounding import DIGEST, LIB

BASE = LIB.parents[3]
META = BASE / "extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat"
INDEX = BASE / "native-index/symbols.sqlite"
META_SHA = "cfb33cca91580e3aa19372b965fad93e184cb8e3bb3c2fef1a61c3100c89d0c0"
INDEX_SHA = "279a4f003005d4f6ef5dc2d1af6c8be2689853f2aa05b2a08e307310fa39c2e9"

SITES = {
    ("NextAttackOrCombatSkill.get_trigger", 0x29ef9ac): {
        0x29efa04: "ldr x0, [x19, #0x120]",
    },
    ("NextAttackOrCombatSkill.OnTick", 0x29f0140): {
        0x29f01b4: "bl #0x29d3ca4", 0x29f01c8: "b #0x29f01cc",
    },
    ("NextAttackOrCombatSkill.DoTick", 0x29f01cc): {
        0x29f0244: "cmp w8, #2", 0x29f0248: "b.ne #0x29f033c",
        0x29f0260: "bl #0x2627c24", 0x29f0264: "tbz w0, #0, #0x29f033c",
        0x29f0288: "ldr x9, [x8, #0x6a0]", 0x29f0294: "tbz w0, #0, #0x29f033c",
        0x29f02a4: "bl #0x29ef9ac", 0x29f02d0: "tbz w0, #0, #0x29f033c",
        0x29f0300: "ldr x9, [x8, #0x210]", 0x29f030c: "tbz w0, #0, #0x29f033c",
        0x29f032c: "ldr x2, [x8, #0x6b0]", 0x29f0338: "br x2",
    },
    ("ReplacementSkill.get_replacementOnTickMode", 0x29f0750): {
        0x29f080c: "mov w0, wzr",
    },
    ("ReplacementSkillFixed.get_replacementOnTickMode", 0x29f1be4): {
        0x29f1c98: "ldrb w8, [x19, #0x139]", 0x29f1ca8: "mov w8, #1",
        0x29f1cac: "cinc w0, w8, ne",
    },
    ("ReplacementSkill.CanAutoCastOnTick", 0x29f1744): {
        0x29f17dc: "cmp w0, #1", 0x29f17e0: "b.eq #0x29f1900",
        0x29f17e4: "cmp w0, #2", 0x29f17e8: "b.ne #0x29f1914",
        0x29f1908: "mov w0, wzr", 0x29f1928: "b #0x29f034c",
    },
    ("NextAttackOrCombatSkill.CanAutoCastOnTick", 0x29f034c): {
        0x29f03a8: "mov w0, #1",
    },
    ("ReplacementSkill.OnAutoCastTriggeredOnTick", 0x29f1930): {
        0x29f19c0: "cmp w0, #2", 0x29f19c4: "b.ne #0x29f1a50",
        0x29f1a44: "bl #0x2ae9860", 0x29f1a60: "b #0x29f03b4",
        0x29f1a68: "strb w8, [x19, #0x138]",
    },
    ("ReplacementSkill.OnBeforeAttack", 0x29f09ec): {
        0x29f0ac8: "bl #0x2ae9860", 0x29f0b0c: "bl #0x29f0c18",
        0x29f0b2c: "b #0x29efcc0", 0x29f0b8c: "bl #0x44fac5c",
        0x29f0b9c: "bl #0x29d31d8", 0x29f0ba0: "tbz w0, #0, #0x29f0bd4",
        0x29f0ba4: "strb wzr, [x19, #0x138]", 0x29f0bc0: "ldr x9, [x8, #0x550]",
        0x29f0bc8: "blr x9",
    },
    ("NextAttackOrCombatSkill.OnBeforeAttack", 0x29efcc0): {
        0x29efd64: "ldr x9, [x8, #0x670]", 0x29efd70: "tbz w0, #0, #0x29efe98",
        0x29efd88: "cmp w8, #2", 0x29efd8c: "b.ne #0x29efe98",
        0x29efdac: "ldr x9, [x8, #0x270]", 0x29efdb8: "tbz w0, #0, #0x29efe98",
        0x29efe10: "ldr x9, [x8, #0x210]", 0x29efe1c: "tbz w0, #0, #0x29efe98",
        0x29efe50: "ldr x9, [x8, #0x4a0]", 0x29efe58: "blr x9",
    },
    ("NextAttackOrCombatSkill.UseSkill", 0x29efeb0): {
        0x29eff34: "b #0x29d0088",
    },
    ("ReplacementSkill.DoCast", 0x29f0e78): {
        0x29f0f4c: "bl #0x2ae9860", 0x29f0f5c: "mov w0, wzr",
        0x29f0f84: "b #0x29eff38",
    },
    ("NextAttackOrCombatSkill.DoCast", 0x29eff38): {
        0x29effbc: "bl #0x44fac5c", 0x29effcc: "bl #0x29d31d8",
        0x29effd0: "tbz w0, #0, #0x29f0008", 0x29efff4: "ldr x9, [x8, #0x680]",
        0x29efffc: "blr x9",
    },
    ("ReplacementSkill.ApplyModification", 0x29f0f8c): {
        0x29f100c: "bl #0x2b479a4", 0x29f10dc: "bl #0x2ae9384",
        0x29f1138: "b #0x2629660",
    },
    ("ReplacementSkill.OnCastFinish", 0x29f12c8): {
        0x29f135c: "bl #0x29d9c8c", 0x29f1360: "cmp w21, #3",
        0x29f1368: "ldrb w8, [x19, #0x129]", 0x29f1394: "ldr x9, [x8, #0x540]",
        0x29f13a0: "tbz w0, #0, #0x29f13d8", 0x29f13d4: "b #0x29f13f0",
    },
    ("ToggleSkill.UseSkill", 0x29f3dcc): {
        0x29f3e34: "ldrb w8, [x20, #0x12c]", 0x29f3e38: "cbz w8, #0x29f3e68",
        0x29f3e50: "bl #0x2ae2788", 0x29f3e84: "b #0x29d0088",
    },
    ("ToggleSkillWithEndAnimation.UseSkill", 0x29f45a4): {
        0x29f4610: "strh wzr, [x8]", 0x29f4628: "b #0x29f3dcc",
    },
    ("ToggleSkillWithEndAnimation.get_beginAnim", 0x29f4084): {
        0x29f40e0: "bl #0x29f3810", 0x29f40e4: "tbz w0, #0, #0x29f40f8",
        0x29f40e8: "ldr x0, [x19, #0x138]", 0x29f4108: "b #0x29d775c",
    },
    ("Character.SwitchToSkillState", 0x2ae2788): {
        0x2ae2848: "mov w1, #4", 0x2ae2850: "bl #0x6e1e408",
    },
    ("SkillState.OnEnter", 0x2af711c): {
        0x2af7254: "ldr x2, [x8]", 0x2af7278: "b #0x29d92bc",
    },
    ("BasicSkill.OnBeforeSkillStart", 0x29d92bc): {
        0x29d93cc: "bl #0x29d75b8", 0x29d93d0: "tbz w0, #0, #0x29d94fc",
        0x29d93fc: "tbz w0, #0, #0x29d94fc", 0x29d9424: "tbz w0, #0, #0x29d94fc",
        0x29d9518: "br x2", 0x29d9520: "bl #0x29d9084",
        0x29d9548: "bl #0x2688634",
    },
    ("<PlayBeginAnimation>d__242.MoveNext", 0x29dbf10): {
        0x29dbff8: "ldr x9, [x8, #0x7b0]", 0x29dc030: "tbz w0, #0, #0x29dc068",
        0x29dc03c: "bl #0x2695428", 0x29dc070: "bl #0x29d8ff0",
    },
    ("BasicSkill.DoStartSkill", 0x29d8ff0): {
        0x29d905c: "blr x9",
    },
    ("SkillState._DoStartSkill", 0x2af77d4): {
        0x2af7848: "bl #0x2af75f8",
    },
    ("SkillState._StartSkill", 0x2af75f8): {
        0x2af770c: "bl #0x2aed4cc", 0x2af7710: "tbz w0, #0, #0x2af77b0",
        0x2af7780: "bl #0x29d0088",
    },
    ("BasicSkill.Cast", 0x29d0088): {
        0x29d0128: "ldr x9, [x8, #0x270]", 0x29d0134: "tbz w0, #0, #0x29d0204",
        0x29d0158: "ldr x9, [x8, #0x480]", 0x29d0164: "tbz w0, #0, #0x29d0194",
        0x29d0180: "ldr x9, [x8, #0x550]",
    },
    ("ToggleSkill.DoCast", 0x29f3a6c): {
        0x29f3b30: "bl #0x44fac5c", 0x29f3b40: "bl #0x29d31d8",
        0x29f3b44: "tbz w0, #0, #0x29f3cb0", 0x29f3b4c: "bl #0x29f3cd0",
        0x29f3b60: "cset w1, eq", 0x29f3b64: "bl #0x29f3948",
        0x29f3b7c: "bl #0x2aeda28",
    },
    ("ToggleSkillWithEndAnimation.IsClickable", 0x29f41fc): {
        0x29f4270: "bl #0x29d536c", 0x29f4274: "tbz w0, #0, #0x29f4288",
        0x29f4278: "ldrb w8, [x19, #0x159]", 0x29f4280: "cset w0, eq",
    },
    ("ToggleSkill._DoSwitchMode", 0x29f3cd0): {
        0x29f3dc4: "b #0x2b4abc4",
    },
    ("ToggleSkill._SetToggledInternal", 0x29f3948): {
        0x29f39d8: "strb w8, [x19, #0x130]", 0x29f39e8: "bl #0x2627a70",
        0x29f3a2c: "b #0x2628a7c", 0x29f3a54: "b #0x2628b3c",
    },
    ("Ability.get_isAffecting", 0x2627cf0): {
        0x2627d54: "b #0x2627d58",
    },
    ("BasicSkill.get_isAffecting", 0x29cfa00): {
        0x29cfb0c: "bl #0x29cfe8c", 0x29cfb30: "ldr x2, [x8, #0x280]",
    },
    ("AttachOrDetachSkill.UseSkill", 0x29d3a00): {
        0x29d3a68: "ldrb w8, [x20, #0x120]", 0x29d3a6c: "cbz w8, #0x29d3a98",
        0x29d3a80: "bl #0x2ae2788", 0x29d3ab0: "b #0x29d0088",
    },
    ("AttachOrDetachSkill.IsAvailable", 0x29d1adc): {
        0x29d1b48: "bl #0x29d1b98", 0x29d1b60: "bl #0x2627a70",
        0x29d1b70: "mov w0, wzr", 0x29d1b90: "b #0x29d1918",
    },
    ("AttachOrDetachSkill.DoCast", 0x29d2fe0): {
        0x29d308c: "bl #0x44fac5c", 0x29d3098: "bl #0x29d31d8",
        0x29d309c: "tbz w0, #0, #0x29d310c", 0x29d30cc: "b.ge #0x29d3114",
        0x29d30f8: "bl #0x2628a7c", 0x29d3104: "cbnz x8, #0x29d30c4",
        0x29d3114: "ldrb w8, [x20, #0x121]", 0x29d3180: "bl #0x431f254",
        0x29d3184: "stp x0, x0, [x20, #0x130]", 0x29d318c: "bl #0x29d3350",
        0x29d31b8: "blr x9",
    },
    ("AttachOrDetachSkill.get_isAffecting", 0x29d1c4c): {
        0x29d1ca8: "bl #0x29cfe8c", 0x29d1cbc: "b #0x2627a70",
    },
    ("AttachOrDetachSkill.OnTick", 0x29d3ab8): {
        0x29d3b34: "bl #0x29d3ca4", 0x29d3bc8: "bl #0x98a6e30",
        0x29d3bd0: "str x0, [x19, #0x138]", 0x29d3bec: "bl #0x98a7bd8",
        0x29d3bf0: "tbz w0, #0, #0x29d3c90", 0x29d3c04: "b #0x29d2148",
    },
    ("AttachOrDetachSkill._DetachSkill", 0x29d2148): {
        0x29d21e4: "bl #0x2628b3c",
    },
}

SITES.update({
    ("ToggleSkill.OnInit", 0x29f3878): {0x29f3920: "ldr x9, [x8, #0xa50]",
        0x29f3930: "ldr w8, [x0, #0xb0]", 0x29f3934: "str w8, [x19, #0x134]"},
    ("PassiveOneOfBuffAbility.GetPassiveBuffs", 0x301d4fc): {
        0x301d5f0: "ldr w8, [x19, #0x124]", 0x301d5f4: "ldr w9, [x19, #0x120]",
        0x301d5f8: "add w10, w8, #1", 0x301d600: "str w10, [x19, #0x124]",
        0x301d620: "ldrb w12, [x10, x9]", 0x301d624: "add x11, x11, x12, lsl #2",
        0x301d6c4: "sub w11, w10, #1", 0x301d6cc: "csel w11, w11, w8, gt",
        0x301d6d4: "csel w8, wzr, w11, lt", 0x301d6e4: "ldr x20, [x8, #0x20]"},
})
VIRTUAL = {
    "Character": {0xa50: "Character.get_defaultMode"},
    "ReplacementSkill": {
        0x270: "BasicSkill.IsAvailable", 0x480: "ReplacementSkill.DoCast",
        0x4a0: "NextAttackOrCombatSkill.UseSkill", 0x550: "BasicSkill.OnCastSucceed",
        0x670: "ReplacementSkill.CheckIfToModify", 0x680: "ReplacementSkill.ApplyModification",
        0x6a0: "ReplacementSkill.CanAutoCastOnTick", 0x6b0: "ReplacementSkill.OnAutoCastTriggeredOnTick",
        0x700: "ReplacementSkill.get_replacementOnTickMode"},
    "ReplacementSkillFixed": {0x480: "ReplacementSkill.DoCast", 0x680: "ReplacementSkill.ApplyModification",
                              0x700: "ReplacementSkillFixed.get_replacementOnTickMode"},
    "ToggleSkill": {0x270: "ToggleSkill.IsAvailable", 0x480: "ToggleSkill.DoCast"},
    "ToggleSkillWithEndAnimation": {0x270: "ToggleSkill.IsAvailable", 0x480: "ToggleSkill.DoCast",
                                    0x5c0: "ToggleSkillWithEndAnimation.OnBeforeSkillBeginAnim"},
    "AttachOrDetachSkill": {0x270: "AttachOrDetachSkill.IsAvailable", 0x480: "AttachOrDetachSkill.DoCast"},
    "PassiveBuffAbility": {0x280: "Ability.get_isAffecting"},
    "SelectorTrigger": {0x210: "SelectorTrigger.Search"},
    "TileTrigger": {0x210: "TileTrigger.Search"},
}

EXPECTED = {
    "ReplacementSkill": {"skchr_ifrit_2", "skchr_amgoat_2", "skchr_cerber_1",
                         "skchr_pasngr_1", "skchr_ebnhlz_2"},
    "ReplacementSkillFixed": {"skchr_heyak_1", "skchr_mantra_1"},
    "ToggleSkill": {"skchr_whitw2_1"},
    "ToggleSkillWithEndAnimation": {"skchr_lin_1"},
    "AttachOrDetachSkill": {"skchr_amgoat_1"},
}


def configurations():
    tables = PinnedTables()
    skills = tables.read("excel/skill_table.json")
    result = {}
    for uid, unit in target_casters(tables).items():
        if unit["name"] in ("死芒","夕","蜜蜡"):
            continue
        for slot, bound in enumerate(unit["skills"], 1):
            sid = bound["skillId"]
            level = skills[sid]["levels"][-1]
            prefab = _prefab(tables, "[uc]skills", bound["overridePrefabKey"] or level["prefabId"])
            roots = [c for c in prefab["components"] if not c["path"] and c["active"] and c["enabled"]]
            controller, = (c for c in roots if "_allowSpRecoveryWhenAffecting" in c["fields"])
            kind = controller["script"]
            if kind not in EXPECTED:
                continue
            data = controller["fields"]
            ability, = (c for c in roots if "_selector" in c["fields"])
            fields = ability["fields"]
            trigger_id = data.get("_trigger", {}).get("m_PathID")
            triggers = [c["script"] for c in prefab["components"] if c["id"] == trigger_id]
            entry = result[sid] = dict(operator=unit["name"], slot=slot, controller=kind,
                controller_object=controller["id"], ability=ability["script"], ability_object=ability["id"],
                source=prefab["source"], sp_type=level["spData"]["spType"], skill_type=level["skillType"],
                sp_cost=level["spData"]["spCost"], duration=level["duration"],
                serialized_trigger=triggers[0] if triggers else None,
                controller_fields={k:data[k] for k in ("_playSkillBeginAnim", "_switchToState",
                    "_switchToMode", "_switchToModeDown", "_useAbilityHandleToggle", "_allowReplacementOnTick",
                    "_recoverSpIfTargetDead", "_cancelIfSearchTargetFailed", "_allowSpRecoveryWhenAffecting",
                    "_isInfinity", "_beginAnim", "_endAnim") if k in data},
                ability_fields={k:fields[k] for k in ("_waitForAttackEvent", "_animKey", "_timeMode", "_preDelay",
                    "_escapeTime", "_projectileKey", "_selectTargetTiming", "_selectMethod") if k in fields},
                buffs=[b["buffKey"] for b in fields.get("_buffs", [])])
            if kind == "ToggleSkillWithEndAnimation":
                anim = read_skin_actions(tables, f"chararts/{uid}.ab", "defaultskin",
                                         (data["_beginAnim"], data["_endAnim"]))
                entry["default_skin"] = dict(source=anim["source"],
                    views={view:v["actions"] for view,v in anim["views"].items()})
    if {k:{sid for sid,r in result.items() if r["controller"] == k} for k in EXPECTED} != EXPECTED:
        raise ValueError("特殊启动技能名单与验证集不符")
    return result


def native():
    image, metadata = LIB.read_bytes(), META.read_bytes()
    if (hashlib.sha256(image).hexdigest() != DIGEST or hashlib.sha256(metadata).hexdigest() != META_SHA
            or hashlib.sha256(INDEX.read_bytes()).hexdigest() != INDEX_SHA):
        raise ValueError("国服 V079 原生程序、元数据或名称索引版本不符")
    def read(fmt, start):
        block = bytes(metadata[i] ^ (0x66 if i < 4096 or (i-4096) % 65536 < 16384 else 0)
                      for i in range(start, start+struct.calcsize(fmt)))
        return struct.unpack(fmt, block)
    header = read("<68I", 0)
    checked = check_sites(image, {m:code for (m,_),code in SITES.items()}, {0x29d8000: 0})
    _, count, pointer = struct.unpack_from("<QQQ", image, 0xc5b0990)
    if (count, pointer) != (225450, 0xccd3db8):
        raise ValueError("Assembly-CSharp.dll 方法表位置不符")
    if 0x301d630 + 4 * image[0x9d88252 + 2] != 0x301d6b8:
        raise ValueError("二重咏唱顺序选增益的跳转分支不符")
    with sqlite3.connect(INDEX.as_uri()+"?mode=ro", uri=True) as db:
        names = {}
        addresses = {}
        for uid, path, token in db.execute("select m.id,t.name||'.'||m.name,m.token from methods m "
                "join types t on m.type_id=t.id join images i on t.image_id=i.id where i.name='Assembly-CSharp.dll'"):
            addr, = struct.unpack_from("<Q", image, pointer - 4096 + 8*((token & 0xffffff)-1))
            names[uid] = (path, token, addr)
            if addr:
                addresses.setdefault(addr, []).append(uid)
        methods = {}
        for (path, expected), code in SITES.items():
            uid, = [u for u in addresses[expected] if names[u][0] == path]
            calls = {}
            for site, instruction in code.items():
                if instruction.startswith(("b #","bl #")):
                    target = int(instruction.split("#")[1], 16)
                    if target in addresses:
                        calls[hex(site)] = [names[u][0] for u in addresses[target]]
            methods[path] = dict(method_id=uid, token=hex(names[uid][1]), address=hex(expected),
                                 instructions=checked[path], direct_calls=calls)
        virtual = {}
        for owner, table in VIRTUAL.items():
            start, = db.execute("select source_offset from types where name=? and namespace like 'Torappu.Battle%'",
                                (owner,)).fetchone()
            typ = read("<17I8H2I", start)
            slots = virtual[owner] = {}
            for offset, path in table.items():
                slot = (offset - 0x140) // 16
                word, = read("<I", header[36]+4*(typ[14]+slot))
                uid = (word & 0x1fffffff) >> 1
                if slot >= typ[22] or word >> 29 != 3 or not word & 1 or names[uid][0] != path:
                    raise ValueError(f"虚表目标不符 {owner} +{offset:#x}, {names[uid]}")
                slots[hex(offset)] = dict(method=path, method_id=uid, address=hex(names[uid][2]))
    return dict(binary_sha256=DIGEST, metadata_sha256=META_SHA, index_sha256=INDEX_SHA,
                methods=methods, virtual=virtual)


def verify():
    return dict(native=native(), skills=configurations())


if __name__ == "__main__":
    print(json.dumps(verify(), ensure_ascii=False, indent=2))
