"""Check V079 projectile attachment and both distinct radius comparisons for Appoggiatura."""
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
from arkengine.mystic_damage import ordinary_damage_inputs
from arkengine.caster_prefabs import _prefab
from arkengine.opening_scene import PinnedTables
from arkengine.projectile_scene import projectile_profiles
from arkengine.volley_damage import _talent_distances
from verify_mystic_rounding import DIGEST, LIB


def verify():
    image = LIB.read_bytes()
    if hashlib.sha256(image).hexdigest() != DIGEST:
        raise ValueError("原生库版本不符")
    windows = {0x2628000: -0x30000, 0x2938000: 0x10000, 0x2948000: -0x40000,
               0x3018000: -0x30000, 0x3178000: 0x30000, 0x3268000: 0x50000,
               0x9898000: -0x30000, 0x2a78000: 0x30000}
    groups = {
        "the final forced hit checks the original trace target's virtual alive property": {
            0x2935458: "tbz w0, #0, #0x2935464", 0x2935460: "bl #0x2945fe8",
            0x294605c: "ldp x0, x1, [x19, #0x120]", 0x2946064: "bl #0x661d7b8",
            0x2946068: "tbz w0, #0, #0x2946094", 0x2946078: "bl #0x2938e64",
            0x2946088: "mov w2, #1", 0x2946090: "b #0x29365ac", 0x294609c: "ret",
            0x661d89c: "bl #0x7e7b018", 0x661d8a0: "tbz w0, #0, #0x661d8ec",
            0x661d8dc: "ldr x9, [x8, #0x3c0]", 0x661d8e4: "blr x9", 0x661d8ec: "mov w0, wzr",
            0x2747d68: "bl #0x45f9108", 0x2747d6c: "tbz w0, #0, #0x2747dd0",
            0x2747d7c: "ldr x19, [x19, #0x40]", 0x2747d94: "mov w0, wzr",
            0x2747dcc: "b #0x98a24e8", 0x2747dd4: "mov w0, wzr",
            0x2936688: "ldr x9, [x8, #0x4a0]", 0x2936690: "blr x9"},
        "DoAttach registers the additive buffs and family mask on the owner": {
            0x301bdcc: "ldr x1, [x20, #0x120]", 0x301bfd0: "ldr x1, [x20, #0x120]",
            0x301bfd4: "str x1, [x0, #0x18]!", 0x301c030: "bl #0x2626ab0",
            0x301c058: "ldr w2, [x20, #0x128]", 0x301c074: "b #0x2754de4",
            0x2754ee0: "bl #0x98d3950", 0x301c1b4: "bl #0x262bb4c",
            0x262bb4c: "mov w8, #-0x40800000", 0x262bb54: "str w8, [x0, #0x28]"},
        "projectile initialization obtains attachments for its source ability family": {
            0x29493d4: "bl #0x2629bdc", 0x2629c9c: "bl #0x2627388",
            0x2629cb8: "b #0x2754d18", 0x29493e0: "str x1, [x0, #0x38]!"},
        "OnHitTarget applies each attachment's buff to the hit entity": {
            0x2939038: "bl #0x29499d8", 0x293905c: "bl #0x2936e58", 0x29390b8: "bl #0x26880f8",
            0x2949ae0: "ldrb w8, [x20, #0x15]",
            0x2949ae4: "cbnz w8, #0x2949a3c", 0x2949af0: "ldr x21, [x20, #0x38]",
            0x2949b10: "bl #0x2933254", 0x2949b2c: "bl #0x262b8b0",
            0x262ba48: "bl #0x262b664", 0x262b730: "ldr s0, [x23, #0x28]",
            0x262b738: "b.ge #0x262b79c", 0x262b764: "ldr x5, [x23, #0x20]",
            0x262b788: "bl #0x2750434", 0x26df9d4: "bl #0x26df51c"},
        "CheckHasEnemyInRange skips the buff owner and counts valid living map centers": {
            0x326a6e4: "bl #0x30e0768", 0x326a804: "bl #0x431f254",
            0x326a890: "mov x1, x22", 0x326a898: "bl #0x9b4518c", 0x326a89c: "tbnz w0, #0, #0x326ab48",
            0x326aaa0: "bl #0x26d6974", 0x326aac8: "ldr x9, [x8, #0x3c0]", 0x326aad0: "blr x9",
            0x326aae4: "bl #0x2b5b284", 0x326aaf8: "bl #0x2b5b284", 0x326ab34: "bl #0x98a4df4",
            0x98a4e44: "fsub s0, s11, s9", 0x98a4e54: "fmul s1, s1, s1",
            0x98a4e58: "fadd s8, s0, s1", 0x98a4e6c: "bl #0x98a6c6c",
            0x98a4e80: "bl #0x98a6ee4", 0x98a4ea0: "b #0x98a7bd8", 0x326b17c: "bl #0x98a35b8"},
        "AOEDamage separately selects other receivers using float circle distance": {
            0x3178e18: "bl #0x431f1ac", 0x3178e30: "bl #0x2b5b284",
            0x3178fd0: "bl #0x2a2f8fc", 0x2a2fa6c: "bl #0x2b5b284", 0x2a2fab8: "fsqrt s11, s0",
            0x2a2fad0: "bl #0x9899888", 0x9899890: "fadd s1, s1, s2", 0x9899898: "cset w0, ge",
            0x3179304: "bl #0x9b4518c", 0x3179310: "cbnz w8, #0x3179474",
            0x3179464: "bl #0x3179498"},
        "splash target options check receiver category, motion and target-free flags": {
            0x2a2fae8: "bl #0x2a750c0", 0x2a2faec: "tbz w0, #0, #0x2a2fbd0",
            0x2a750e8: "bl #0x2b7c13c", 0x2a75104: "b #0x2a79340",
            0x2a79404: "bl #0x274e128", 0x2a79408: "tbnz w0, #0, #0x2a79694",
            0x2a794e4: "bl #0x274eb04"},
        "disappearance excludes splash through target-free independently of neighbor validity": {
            0x26d6974: "ldr w8, [x0, #0x18]", 0x26d697c: "cset w0, ne",
            0x26d69a4: "ldrb w0, [x0, #0x26]", 0x26d6c30: "strb w20, [x19, #0x26]",
            0x274e198: "ldrb w8, [x19, #0x26]", 0x274e19c: "cbz w8, #0x274e1b0",
            0x274e1a4: "mov w0, #1"},
        "damage settlement checks the receiver separately from target selection": {
            0x275e260: "bl #0x275a154", 0x275e294: "bl #0x275df0c"},
    }
    cs = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    for group in groups.values():
        for addr, expected in group.items():
            delta = windows.get(addr & ~0x3fff)
            data = image[addr:addr+4] if delta is None else bytes(v ^ 0x18 for v in image[addr+delta:addr+delta+4])
            ins, = cs.disasm(data, addr)
            if f"{ins.mnemonic} {ins.op_str}".strip() != expected:
                raise ValueError(f"V079 指令不符 {addr:#x} {ins.mnemonic} {ins.op_str}")
    if struct.unpack_from("<f", image, 0x9d7e49c)[0] != struct.unpack("<f", struct.pack("<f", 1e-5))[0]:
        raise ValueError("浮点范围比较的容差不符")
    tables = PinnedTables()
    base = LIB.parents[3]
    metadata = (base/"extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat").read_bytes()
    if hashlib.sha256(metadata).hexdigest() != "cfb33cca91580e3aa19372b965fad93e184cb8e3bb3c2fef1a61c3100c89d0c0":
        raise ValueError("V079 元数据摘要不符")
    with sqlite3.connect((base/"native-index/symbols.sqlite").resolve().as_uri()+"?mode=ro", uri=True) as db:
        slots = {}
        for unit, method in (("Entity", "get_alive"), ("Projectile", "OnHitTarget")):
            (offset,), = db.execute("select m.source_offset from methods m join types t on t.id=m.type_id "
                "where t.namespace='Torappu.Battle' and t.name=? and m.name=?", (unit, method))
            raw = bytes(metadata[i] ^ (0x66 if i < 4096 or (i-4096)%65536 < 16384 else 0)
                        for i in (offset+28, offset+29))
            slots[method] = int.from_bytes(raw, "little")
    if slots != {"get_alive": (0x3c0-0x140)//16, "OnHitTarget": (0x4a0-0x140)//16}:
        raise ValueError("追踪弹存活检查或命中回调的虚表槽不符")
    enemies = tables.read("levels/enemydata/enemy_database.json")["enemies"]
    target, = [e for e in enemies if e["Key"] == "enemy_1353_esabr_2"]
    card = dict(operator_id="char_4046_ebnhlz", elite=2, level=90, potential=2,
                module="MSC-Y", module_ids=["uniequip_003_ebnhlz"], module_level=3)
    profile = ordinary_damage_inputs(tables, card, target["Value"][0]["enemyData"])
    receivers = {}
    for enemy, overload_keys in {
            target["Key"]: ["over_energy_buff[effectA]", "over_energy_buff[effectB]", "act28side_over_energy_buff"],
            "enemy_1354_eghost_2": ["over_energy_buff[effect]", "act28side_over_energy_buff", "over_energy_buff[effectA]"],
    }.items():
        configs = {}
        for path, expected in [(("CommonAbilities", "Ability0"), ["blacksteel_energy[mark]"]),
                               (("Talents", "over_energy"), overload_keys)]:
            values = tables._component_fields("enemies", enemy, ("_attachPassiveBuffsOnDummy", "_buffs"),
                                              "splash_receiver", children=path)
            buffs = values["_buffs"]
            if [b["buffKey"] for b in buffs] != expected or any(b["attributes"]["abnormalFlags"] for b in buffs):
                raise ValueError(f"{enemy} 普通模式存在未经核对的天赋/状态")
            configs["/".join(path)] = [dict(key=b["buffKey"], template=b["templateKey"], from_db=b["loadFromDB"])
                                        for b in buffs]
        receivers[enemy] = dict(enemy=enemy, buffs=configs, prefab=tables.source["splash_receiver"][enemy])
    overload = tables.read("buff_table.json")["act28side_over_energy_buff"]["attributes"]
    if (overload["abnormalFlags"] or {row["attributeType"] for row in overload["attributeModifiers"]} !=
            {"ATTACK_SPEED", "DEF", "MAGIC_RESISTANCE"}):
        raise ValueError("过载改变了溅射目标的资格")
    for key in ("enemy_1002_nsabr", "enemy_1037_lunsbr"):
        data = next(e["Value"][0]["enemyData"] for e in enemies if e["Key"] == key)
        prefab = _prefab(tables, "enemies", key)
        scripts = sorted({c["script"] for c in prefab["components"] if c["active"] and c["enabled"]})
        if (scripts != ["CapsuleCollider2D", "CircleCollider2D", "Enemy", "FaceSwitcher", "MeleeAttack",
                        "MeshFilter", "MeshRenderer", "MoveController", "Rigidbody2D", "ShadowController",
                        "SingleSpineAnimator", "SkeletonAnimation", "SpriteRenderer", "Transform",
                        "UberEffectEmitter", "UnitMode"]
                or data["motion"]["m_value"] != "WALK" or data["skills"] or data["enemyTags"]["m_value"]
                or not ordinary_damage_inputs(tables, card, data)["ordinary_splash_receiver"]):
            raise ValueError(f"{key} 存在未经核对的溅射资格来源")
        receivers[key] = dict(enemy=key, scripts=scripts, prefab=prefab["source"])
    branch,=tables.read("battle/buff_template_data.json")["ebnhlz_e_003_t_2"]["eventToActions"]["ON_BUFF_START"]
    splash=branch["_failNodes"][0]["_targetOptions"]
    if (splash["targetSide"],splash["targetMotion"],splash["ignoreTargetFree"],splash["checkUnitType"])!=("ENEMY","ALL",False,False):
        raise ValueError("倚音的地面、飞行或选靶资格配置变化")
    for key,motion,tags,removed,added in (
            ("enemy_1007_slime_3","WALK",["infection"],set(),set()),
            ("enemy_1005_yokai","FLY",["drone"],{"CapsuleCollider2D"},{"EmptyAnimatedAbility"})):
        data=next(e["Value"][0]["enemyData"] for e in enemies if e["Key"]==key)
        prefab=_prefab(tables,"enemies",key)
        enabled=[c for c in prefab["components"] if c["active"] and c["enabled"]]
        scripts=sorted({c["script"] for c in enabled})
        baseline=set(receivers["enemy_1002_nsabr"]["scripts"])
        if (set(scripts)!=(baseline-removed)|added or data["motion"]["m_value"]!=motion or data["skills"]
                or data["enemyTags"]["m_value"]!=tags or data["talentBlackboard"]
                or any(c["fields"].get("_activeBuffs") or c["fields"].get("_passiveBuffs") for c in enabled)
                or not ordinary_damage_inputs(tables,card,data)["ordinary_splash_receiver"]):
            raise ValueError(f"{key} 出现额外的倚音选靶条件")
        receivers[key]=dict(enemy=key,scripts=scripts,prefab=prefab["source"])
    projectiles = projectile_profiles(tables, [profile["main_projectile"], profile["stored_projectile"], profile["extra_projectile"]])
    trace_only = {name: variant["has_only_trace_hit"] for group in projectiles.values() for name, variant in group.items()}
    if not all(trace_only.values()):
        raise ValueError("普通弹体存在另外的碰撞或到达效果")
    return dict(build="CN V079 / 2.7.91", native_sha256=DIGEST, profile=profile,
                death_before_first_hit=dict(virtual_slots=slots, trace_only_prefabs=trace_only),
                reviewed_splash_receiver=dict(receivers[target["Key"]], overload=overload),
                reviewed_splash_receivers=receivers,
                source=tables.source["mystic_hit_attachment"], tables=tables.source["files"],
                instructions={g: {hex(a): v for a, v in row.items()} for g, row in groups.items()},
                model_radius_samples=[dict(distance=d, check_and_splash=_talent_distances((0, 0), (0, d), 1.1)[1:])
                                      for d in (1.0, 1.1, 1.100005, 1.10002)],
                scope="同版静态指令及资源核对；半径边界样本为模型执行")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    output = parser.parse_args().output
    encoded = json.dumps(verify(), indent=2, ensure_ascii=False) + "\n"
    if output:
        output.write_text(encoded, encoding="utf-8")
    else:
        print(encoded, end="")
