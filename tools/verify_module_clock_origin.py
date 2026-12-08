"""Follow Ebenholz MSC-Y's talent instances and their clocks in the frozen CN V079 player."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import sys

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.mystic_timing import storage_speed_trigger
from arkengine.opening_scene import PackageTables, bundle_environment
from arkengine.skill_assets import _script_classes
from verify_mystic_rounding import DIGEST, LIB
from verify_skill_recovery import verify as verify_timer


def require(test, reason):
    if not test:
        raise ValueError(reason)


def assets():
    tables = PackageTables()
    equip_id = "uniequip_003_ebnhlz"
    card = dict(module="Y", module_ids=[equip_id], module_level=3)
    trigger = storage_speed_trigger(tables, card)
    require(trigger["ordinary_charge_qualifies"] and trigger["extra_charge_qualifies"], "储能触发条件不符")
    equip = tables.read("excel/battle_equip_table.json")[equip_id]
    phase, = [p for p in equip["phases"] if p["equipLevel"] == 3]
    part, = [p for p in phase["parts"] if p["resKey"] == "ebnhlz_equip_2_3_p1"]
    candidate, = part["addOrOverrideTalentDataBundle"]["candidates"]
    require((part["target"], candidate["talentIndex"], candidate["validModeIndices"], candidate["prefabKey"])
            == ("TALENT", -1, None, "10"), "模组不是预期的新天赋")

    scripts = _script_classes(tables)
    raw, source = tables.verified_bundle("charpack/char_4046_ebnhlz.ab")
    root = bundle_environment(raw).container["dyn/battle/prefabs/characters/char_4046_ebnhlz.prefab"].deref()
    objects = root.assets_file.objects
    paths = {}
    modes = {}
    talents = []

    def walk(go, parent):
        obj = go.read_typetree()
        path = parent + "/" + obj["m_Name"]
        refs = [objects[c["component"]["m_PathID"]] for c in obj["m_Component"]]
        transform, = [c for c in refs if c.type.name == "Transform"]
        paths[transform.path_id] = path
        for c in refs:
            if c.type.name != "MonoBehaviour":
                continue
            matches = {s["name"] for s in scripts.get(c.serialized_type.old_type_hash.hex(), [])}
            if "UnitMode" in matches:
                require(matches == {"UnitMode"}, "模式脚本有歧义")
                modes[c.path_id] = c.read_typetree()["_bodyTransform"]["m_PathID"]
            if "Talent" in matches:
                talents.append(path)
        for child in transform.read_typetree()["m_Children"]:
            go_id = objects[child["m_PathID"]].read_typetree()["m_GameObject"]["m_PathID"]
            walk(objects[go_id], path)

    walk(root, "")
    root_actor, = [tree for c in root.read_typetree()["m_Component"]
                   if "_modes" in (tree := objects[c["component"]["m_PathID"]].read_typetree())]
    bodies = [{"mode_id": m["m_PathID"], "body_id": modes[m["m_PathID"]],
               "body_path": paths[modes[m["m_PathID"]]]} for m in root_actor["_modes"]]
    require([r["body_path"] for r in bodies] == [
        "/char_4046_ebnhlz/Modes/" + m + "/Body" for m in ("Default", "S1", "S3")], "预期的模式树不符")
    require(sorted(talents) == ["/char_4046_ebnhlz/Talents/1", "/char_4046_ebnhlz/Talents/2"]
            and all(path.rsplit("/", 1)[-1] not in ("10", "e10") for path in paths.values()),
            "存在需先处理的同名天赋")
    raw, equip_src = tables.verified_bundle("battle/prefabs/[uc]equips.ab")
    go = bundle_environment(raw).container["dyn/battle/prefabs/[uc]equips/" + part["resKey"] + ".prefab"].deref()
    components = {}
    for c in go.read_typetree()["m_Component"]:
        obj = go.assets_file.objects[c["component"]["m_PathID"]]
        if obj.type.name == "MonoBehaviour":
            match, = scripts[obj.serialized_type.old_type_hash.hex()]
            components[match["name"]] = (obj.path_id, obj.read_typetree())
    require(set(components) == {"Talent", "PassiveBuffAbility"}, "模组组件有变")
    buff, = components["PassiveBuffAbility"][1]["_buffs"]
    require(buff["buffKey"] == "ebnhlz_e_003_trait" and buff["overrideKey"] == ""
            and not components["Talent"][1]["_attachInDummy"], "主 Buff 或天赋挂载属性不符")
    return dict(candidate=candidate, target=part["target"], prefab=part["resKey"], mode_bodies=bodies,
                original_talents=talents, components={k: v[0] for k, v in components.items()},
                module_trigger=trigger, official_character=source, official_equip=equip_src,
                official_trigger=tables.source["storage_speed_trigger"], indexed_files=tables.source["files"])


BASE = ROOT / "runs/2026-11-18-cn2791-base-index"
SLICES = {0x2628000: -0x30000, 0x26d8000: 0, 0x26e8000: 0x50000,
          0x29f8000: 0x30000, 0x2ae8000: 0x50000, 0x2b58000: 0}


def bound_metadata(image):
    raw = bytearray((BASE / "extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat").read_bytes())
    digest = hashlib.sha256(raw).hexdigest()
    require(digest == "cfb33cca91580e3aa19372b965fad93e184cb8e3bb3c2fef1a61c3100c89d0c0", "元数据版本不符")
    table = bytes(v ^ 0x66 for v in range(256))
    raw[:4096] = raw[:4096].translate(table)
    for start in range(4096, len(raw), 65536):
        raw[start:start+16384] = raw[start:start+16384].translate(table)
    header = struct.unpack_from("<68I", raw)
    strings = {}
    for addr, expected in [(0xcb7b180, "_root"), (0xcb2e250, "e")]:
        ptr, = struct.unpack_from("<Q", image, addr - 0x1000)
        tag, = struct.unpack_from("<Q", image, ptr - 0x1000)
        require(tag >> 29 == 5 and tag & 1, "不是字符串常量引用")
        size, start = struct.unpack_from("<II", raw, header[2] + 8*((tag & 0x1fffffff) >> 1))
        value = raw[header[4]+start:header[4]+start+size].decode()
        require(value == expected, "天赋键转换常量不符")
        strings[hex(addr)] = value
    virtual = {"Talent": {0x1a0: "BasicTalent.get_isAttached", 0x310: "BasicTalent.DoAttach",
                          0x320: "BasicTalent.DoDetach"},
               "PassiveBuffAbility": {0x340: "Ability.DoAttach", 0x350: "Ability.DoDetach",
                                      0x420: "PassiveBuffAbility.GetPassiveBuffs", 0x560: "Ability.AddPassiveBuffs"},
               "Character": {0xfe0: "Character.LocateOnTile", 0x2c0: "Character.Born",
                             0x320: "Character.OnInit", 0x330: "Unit.OnPostInit", 0x2f0: "Character.OnTick"},
               "ActiveBuffAbility": {0x4b0: "EasyToStartAbility.OnCastEnd", 0x550: "Ability.FinishIfNot"}}
    with sqlite3.connect((BASE/"native-index/symbols.sqlite").resolve().as_uri()+"?mode=ro", uri=True) as db:
        for concrete, slots in virtual.items():
            (offset,), = db.execute("SELECT source_offset FROM types WHERE name=? AND namespace IN "
                                    "('Torappu.Battle','Torappu.Battle.Abilities')", (concrete,))
            typ = struct.unpack_from("<17I8H2I", raw, offset)
            for byte_offset, label in slots.items():
                slot = (byte_offset - 0x140) // 16
                encoded, = struct.unpack_from("<I", raw, header[36] + 4*(typ[14]+slot))
                index = (encoded & 0x1fffffff) >> 1
                (actual,), = db.execute("SELECT t.name||'.'||m.name FROM methods m "
                                        "JOIN types t ON t.id=m.type_id WHERE m.id=?", (index,))
                require(slot < typ[22] and encoded == 0x60000001 + 2*index and actual == label,
                        f"虚方法不符 {concrete} {hex(byte_offset)} {actual}")
    return dict(metadata_sha256=digest, literals=strings,
                virtual_slots={k: {hex(i): s for i, s in v.items()} for k, v in virtual.items()})


# Normal (non-Lua-replaced) V079 code. Adjacent reads verify argument flow where two
# different legal ways of constructing an equipment talent use different parents.
GROUPS = {
    "new_mode_talent": """
2aee900 bl #0x2af00e0
2af0270 bl #0x2f42318
2f425d8 bl #0x2f3fee8
2f42614 add x1, sp, #0xa4
2f4261c bl #0x2f4316c
2f43204 ldr x21, [x21, #0x180]
2f43214 bl #0x8f1db9c
2f43218 tbz w0, #0, #0x2f43250
2f43220 strb w8, [x20]
2f43250 strb wzr, [x20]
2f43274 b #0x8f11534
2f42704 tbz w0, #0, #0x2f42848
2f42b20 tbnz w23, #0, #0x2f42f54
2f42b24 ldrb w8, [sp, #0xa4]
2f42b28 cbz w8, #0x2f42c00
2f42c34 ldr x20, [x8, #0x20]
2f42c40 ldr w21, [x20, #0xb0]
2f42c50 bl #0x6635f2c
6635f44 cbz x19, #0x6635fc8
6635fc8 mov w0, #1
2f42c54 tbnz w0, #0, #0x2f42c74
2f42cdc ldr x21, [x20, #0x18]
2f42d18 ldr x21, [x20, #0x18]
2f42d38 mov x0, x21
2f42d44 bl #0x2f4338c
2b58fa4 ldr x0, [x0, #0x18]
2f433c4 mov x24, x0
2f434d0 mov x2, x24
2f434e0 bl #0x2956f4c
2956f74 mov x21, x2
2957048 bl #0x9b50768
2957128 mov x1, x21
2957130 bl #0x9b4f3f0""",
    "parent_assignment_and_switch": """
2f43000 bl #0x2b59730
2b59730 b #0x2b5904c
2b59084 mov w1, #1
2b59088 mov x0, x19
2b5908c bl #0x6665e20
6665e4c bl #0x9b3fb80
6665e88 b #0x66f43e4
66f4454 mov w2, #1
66f4458 mov w3, #1
66f4460 mov w5, wzr
66f446c bl #0x9b41020
2b59094 str x0, [x20, #0xc8]!
2b590d0 mov x1, x19
2b590d8 bl #0x29f9514
29f9590 b #0x29f8664
2b4ed68 ldr x8, [x19, #0xc8]
2b4ed8c bl #0x29f9094
2b4eee8 bl #0x29f9164
2b4eeec ldr x8, [x19, #0xc8]""",
    "attach_and_first_eligible_update": """
27355ac bl #0x268292c
26d7274 b #0x267eb68
267ec08 b #0x2932568
2682a44 bl #0x2955b3c
2682d84 bl #0x2ae0ee4
2682d9c bl #0x291d940
2ae10dc bl #0x2ae1104
2ae1338 bl #0x2ae1f74
2ae2080 bl #0x2aee894
2ae20a8 bl #0x2aeea40
2ae144c bl #0x2755d44
275638c bl #0x26d6c74
26d6cb8 ldr x9, [x8, #0x320]
26d6cc0 blr x9
26d6cdc ldr x9, [x8, #0x330]
26d6ce4 blr x9
26d6cec strb w8, [x19, #0x24]
2aeb7cc bl #0x29f966c
2aeb7dc bl #0x2b496fc
2aeb7e0 tbz w0, #0, #0x2aeb808
2aeb814 bl #0x29f9094
29f9150 ldr x2, [x8, #0x310]
29f7484 b #0x2628a7c
2628e58 ldr x9, [x8, #0x560]
262a700 bl #0x2750434
2750518 bl #0x2750314
275042c b #0x26e8778
26e8950 bl #0x26da328
26e89fc bl #0x8aacf68
26e8a0c ldrb w8, [x0, #0x24]
26e8a10 cbz w8, #0x26e8a1c
26e8a18 bl #0x26df92c
26e8a88 bl #0x26d95f8
291da90 ldr x9, [x8, #0xfe0]
291da9c blr x9
2ae34c4 ldr x9, [x8, #0x2c0]
2ae34d0 blr x9
2ae1b54 bl #0x26d6b84
26d6bbc strb w8, [x19, #0x25]
267e270 bl #0x29328c0
267e300 bl #0x268f258
267e44c bl #0x2696c48
29329d4 bl #0x26d6984
26d6984 ldrb w8, [x0, #0x25]
2932b08 ldr x9, [x8, #0x2f0]
2932b10 blr x9
2aeaf90 bl #0x2b52eac
2b52f34 bl #0x275ce70
275cf54 bl #0x26f3b70
26f3d88 bl #0x26dfb60
26dfc00 bl #0x26df92c
26dfc50 bl #0x26d9580
26dfca8 blr x9
26dfcd4 blr x9
26dfcdc bl #0x26dccd8""",
    "detach_and_finish": """
29f91dc ldr x9, [x8, #0x320]
29f763c b #0x2628b3c
262902c bl #0x2629090
2629144 ldr x1, [x19, #0x78]
262914c bl #0x2750e9c
2750f34 b #0x26e9c0c
26e9da8 bl #0x26e9b40
26e9be8 bl #0x26dce74
26dcefc bl #0x26d95f8
26dcf10 bl #0x26dcf3c
26dd0a4 bl #0x26dce74
26d96a4 b #0x26d96a8
26d98ec b #0x26df838
26df8d0 bl #0x269adbc
2fc43e0 bl #0x2750f3c
275116c bl #0x26e9b40
2fc440c ldr x9, [x8, #0x550]
2fc4414 blr x9
262a3fc bl #0x2627d58
262a400 tbz w0, #0, #0x262a4bc
262a450 ldr x9, [x8, #0x4b0]
262a458 blr x9
2ff44a0 bl #0x2631198
2631594 bl #0x275cbac
275cc40 bl #0x2702450
2702698 mov w24, #5
270271c b.eq #0x2702724
26e885c bl #0x26e8ae4
26f3fe8 bl #0x26e8ae4
270274c bl #0x26e8ae4
26e8d18 bl #0x26e9a68
26e9b38 b #0x26f4a10
26f4ad4 bl #0x26dfa20
26dfad4 bl #0x26df51c""",
}


def verify():
    image = LIB.read_bytes()
    require(hashlib.sha256(image).hexdigest() == DIGEST, "原生程序版本不符")
    cs = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    checks = {}
    for group, source in GROUPS.items():
        rows = {}
        for line in source.strip().splitlines():
            location, expected = line.split(" ", 1)
            addr = int(location, 16)
            offset = SLICES.get(addr & ~0x3fff)
            raw = image[addr:addr+4] if offset is None else bytes(
                v ^ 0x18 for v in image[addr+offset:addr+offset+4])
            ins, = cs.disasm(raw, addr)
            require(f"{ins.mnemonic} {ins.op_str}" == expected, f"{hex(addr)} {ins.mnemonic} {ins.op_str}")
            rows[hex(addr)] = expected
        checks[group] = rows
    meta = bound_metadata(image)
    asset = assets()
    samples = verify_timer(buff_trigger=True)["checks"][0]["trigger_ticks"]
    return dict(build="CN V079 / 2.7.91", native_sha256=DIGEST, scope="同版普通原生分支、资源绑定及周期函数执行",
                assets=asset, metadata=meta, instructions=checks, conclusions=dict(
                    parent_mode="Default/S1/S3 各自的 Body 下新增 e10，各实例 parentMode 指向相应 UnitMode",
                    on_switch="离开时卸载旧实例及其主 Buff，进入时添加新主 Buff 并重置独立周期",
                    derived="主 Buff 执行 MarkFinish 时递归禁用其派生实例；已启用的攻速加成经 OnDisable 移除",
                    first_tick="首扣在挂载后第一次有效的角色 Buff.OnTick；单独的 Buff.OnStart 不扣时",
                    stop="普通手动停止且仍在施法时，StopAffect 标记结束；同步 FinishIfNot→OnCastEnd→OnAbilityFinish 清理后 ON_BUFF_FINISH 恢复普通模式",
                    observation="录像未逐帧读取客户端 Buff、属性或角色对象列表"),
                conditional_examples=[dict(first_tick=t, first_checks=[t+i-1 for i in samples[:3]], condition=note)
                                      for t, note in [(391, "390 INPUT 正常部署后下一帧首扣"),
                                                      (692, "691 对象阶段后开启三技能"),
                                                      (712, "711 INPUT 成功停止正在持续施放的技能，同步恢复默认模式")]])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    out = parser.parse_args().output
    data = json.dumps(verify(), indent=2, ensure_ascii=False) + "\n"
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(data, encoding="utf-8")
    else:
        print(data, end="")
