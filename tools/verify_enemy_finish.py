"""Verify ordinary enemy HP-zero, finish event and scheduler counters in CN V079."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.opening_scene import PackageTables, bundle_environment, load_opening_scene
from arkengine.skill_assets import _script_classes
from tools.verify_mystic_rounding import LIB, DIGEST
from tools.v079_instructions import check_sites


def stage_prefabs():
    tables = PackageTables()
    scene = load_opening_scene(stage_id="act28side_ex07", tables=tables)
    scripts = _script_classes(tables)
    reviewed = {}
    for key, data in scene.enemies.items():
        modes = tables._component_fields("enemies",key,("_modes",),"finish_enemy_prefabs")
        source = tables.source["finish_enemy_prefabs"][key]
        raw, _ = tables.verified_bundle(source["member"])
        root = bundle_environment(raw).container[source["container"]].deref()
        objects = root.assets_file.objects
        abilities, buff_keys = set(), set()
        stack = [root]
        while stack:
            game = stack.pop()
            for ref in game.read_typetree()["m_Component"]:
                obj = objects[ref["component"]["m_PathID"]]
                if obj.type.name == "Transform":
                    for child in obj.read_typetree()["m_Children"]:
                        trans = objects[child["m_PathID"]].read_typetree()
                        stack.append(objects[trans["m_GameObject"]["m_PathID"]])
                if obj.type.name == "MonoBehaviour":
                    cls, = scripts[obj.serialized_type.old_type_hash.hex()]
                    abilities.add(cls["name"])
                    for buff in obj.read_typetree().get("_buffs", ()) or ():
                        buff_keys.add(buff["templateKey"])
        if (len(modes["_modes"]) != 1 or "Enemy" not in abilities or data["skills"] or data["notCountInTotal"]["m_value"]
                or data["prefabKey"]["m_value"] != key or data["lifePointReduce"]["m_value"] != 1
                or abilities - {"Enemy","MoveController","SingleSpineAnimator","FaceSwitcher","SkeletonAnimation",
                    "ShadowController","BoneFollower","UnitMode","MeleeAttack","RangedAttack","EmptyAnimatedAbility",
                    "CircleRange","AdvancedSelector","SelectorTrigger","UberEffectEmitter","Talent","SilenceableTalent",
                    "AuraAbility","TargetValidator","ActiveBuffAbility","BuffAfterAffecting","EnergyHudPluginTalent",
                    "EnergyBuffAbility","PassiveBuffAbility"}
                or buff_keys - {"empty","enemy_esabr_clear_energy","enemy_erob_steal_energy_ability","enemy_esheld_dec_energy[trigger]"}):
            raise ValueError(f"关卡敌人的模板、能力或计数条件变化 {key}")
        reviewed[key] = dict(name=data["name"]["m_value"], root_path_id=root.path_id, ability_scripts=sorted(abilities),
                             templates=sorted(buff_keys), mode_count=len(modes["_modes"]),
                             stun_immune=data["attributes"]["stunImmune"], motion=data["motion"]["m_value"],
                             life_cost=data["lifePointReduce"]["m_value"], prefab=source)
    return reviewed


def verify():
    base = LIB.parents[3]
    image = LIB.read_bytes()
    raw = bytearray((base / "extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat").read_bytes())
    digest = hashlib.sha256(raw).hexdigest()
    if hashlib.sha256(image).hexdigest() != DIGEST or digest != "cfb33cca91580e3aa19372b965fad93e184cb8e3bb3c2fef1a61c3100c89d0c0":
        raise ValueError("原生库或元数据版本不符")
    xor = bytes(n ^ 0x66 for n in range(256))
    raw[:4096] = raw[:4096].translate(xor)
    for i in range(4096, len(raw), 65536):
        raw[i:i+16384] = raw[i:i+16384].translate(xor)
    header = struct.unpack_from("<68I", raw)
    with sqlite3.connect((base/"native-index/symbols.sqlite").resolve().as_uri()+"?mode=ro", uri=True) as db:
        def method(tag):
            index = (tag & 0x1fffffff) >> 1
            if tag != 0x60000001 + 2*index:
                raise ValueError("方法元数据令牌无效")
            (name,), = db.execute("SELECT t.name||'.'||m.name FROM methods m JOIN types t ON m.type_id=t.id WHERE m.id=?", (index,))
            return name
        (offset,), = db.execute("SELECT source_offset FROM types WHERE namespace='Torappu.Battle' AND name='Enemy'")
        typ = struct.unpack_from("<17I8H2I", raw, offset)
        slots = {}
        for slot in (0x890, 0x8f0):
            index = (slot-0x140)//16
            tag, = struct.unpack_from("<I", raw, header[36]+4*(typ[14]+index))
            slots[hex(slot)] = method(tag)
        pointer, = struct.unpack_from("<Q", image, 0xcaf44c8-4096)
        tag, = struct.unpack_from("<Q", image, pointer-4096)
        callback = method(tag)
        fields = [f for (f,) in db.execute("SELECT name FROM fields WHERE type_id=11493 ORDER BY id")]
    if (slots != {"0x890":"Enemy.FinishMe", "0x8f0":"Enemy.OnFinish"} or
            callback != "Scheduler._OnUnitDestroyed" or fields[:6] !=
            ["unharmful","alwaysCountAsKilled","dontCountAsFinished","disableBornTweenColor","spawnedCnt","isSummon"]):
        raise ValueError("死亡派发、调度回调或生成选项不符")
    checks = {
        "hp_zero_without_rebirth": {
            0x2b0b384:"b #0x2b5345c", 0x2b534e8:"bl #0x2b51398", 0x2b534ec:"tbz w0, #0, #0x2b53544",
            0x2b53554:"bl #0x2759488", 0x2759518:"bl #0x270abb4", 0x2759554:"mov w1, #2",
            0x2759558:"ldr x3, [x8, #0x890]", 0x2b0bc84:"bl #0x27577a4", 0x275783c:"bl #0x274862c",
            0x2757854:"bl #0x45f9750", 0x2757880:"ldr x9, [x8, #0x8f0]", 0x2757888:"blr x9"},
        "finish_event": {
            0x2b0fd44:"bl #0x2b51ae0", 0x2b51cac:"bl #0x2b496fc", 0x2b51cb0:"tbz w0, #0, #0x2b51cc4",
            0x2b51cf0:"b #0x268aefc", 0x268afb0:"bl #0x266f280", 0x268afc0:"mov w1, #6", 0x268afcc:"bl #0x6cdbe40",
            0x29b0450:"adrp x8, #0xcaf4000", 0x29b0454:"ldr x8, [x8, #0x4c8]", 0x29b0468:"bl #0x98bb648",
            0x29b047c:"mov w1, #6", 0x29b0490:"bl #0x6cdbd88"},
        "scheduler_count": {
            0x29b8074:"bl #0x29b8768", 0x29b8078:"tbz w0, #0, #0x29b86c4",
            0x29b8154:"bl #0x5baf7a8", 0x29b8158:"tbnz w0, #0, #0x29b8170",
            0x29b81cc:"ldrb w8, [sp, #0x192]", 0x29b81d0:"tbnz w8, #0, #0x29b8604",
            0x29b81e4:"ldrb w8, [sp, #0x198]", 0x29b81e8:"tbnz w8, #0, #0x29b8604",
            0x29b81f8:"add x21, x19, #0x2c", 0x29b822c:"bl #0x97d4098", 0x29b8250:"str q0, [x21]",
            0x29b8258:"ldrb w8, [sp, #0x191]", 0x29b8268:"bl #0x27485b4", 0x29b828c:"bl #0x275986c",
            0x27598d4:"cmp w19, #2", 0x27598d8:"b.eq #0x27598e4", 0x27598e4:"mov w0, #1",
            0x29b8290:"tbz w0, #0, #0x29b82f0", 0x29b82a0:"add x21, x19, #0x40",
            0x29b82d4:"bl #0x97d4098", 0x29b82ec:"str q0, [x21]", 0x29ae120:"ldr q0, [x19, #0x40]"},
        "reach_exit": {
            0x2b0e1e8:"mov w1, #1", 0x2b0e1ec:"ldr x3, [x8, #0x890]", 0x2b0ff18:"cmp w20, #1",
            0x2b0ff1c:"b.ne #0x2b0ff50", 0x2b0ff30:"tbnz w8, #0, #0x2b0ff50", 0x2b0ff4c:"bl #0x268bf88",
            0x2cfbbd8:"bl #0x2afd928", 0x2cfbbe0:"neg w1, w0", 0x2cfbc04:"b #0x267a060"}}
    slices = {0x2688000:0x10000, 0x2758000:0, 0x29b8000:0x10000, 0x2b08000:0x10000, 0x2cf8000:0x30000}
    return dict(native_sha256=DIGEST, metadata_sha256=digest, enemy_slots=slots, subscriber=callback,
                spawn_options=fields, instructions=check_sites(image, checks, slices), reviewed_stage_prefabs=stage_prefabs(),
                scope="普通敌人、无复活、非召唤、计入关卡，默认事件和调度分支。视觉消失、尸体回收及画面计数刷新有各自时序。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    out = json.dumps(verify(), ensure_ascii=False, indent=2)+"\n"
    if args.output:
        args.output.write_text(out, encoding="utf-8")
    else:
        print(out, end="")
