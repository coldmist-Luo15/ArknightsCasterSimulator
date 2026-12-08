"""Check Ebenholz S3 mode switching in the pinned V079 configuration and native image."""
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
from arkengine.opening_scene import PackageTables, bundle_environment
from tools.verify_mystic_rounding import DIGEST, LIB


def configuration():
    tables = PackageTables()
    unit = "char_4046_ebnhlz"
    skill = tables.read("excel/character_table.json")[unit]["skills"][2]["skillId"]
    level = tables.read("excel/skill_table.json")[skill]["levels"][-1]
    raw, skill_src = tables.verified_bundle("battle/prefabs/[uc]skills.ab")
    root = bundle_environment(raw).container[f"dyn/battle/prefabs/[uc]skills/{level['prefabId']}.prefab"].deref()
    objects = root.assets_file.objects
    buffs = [b for ref in root.read_typetree()["m_Component"]
             for b in objects[ref["component"]["m_PathID"]].read_typetree().get("_buffs", [])]
    mode_buff, = [b for b in buffs if b["templateKey"] == "switch_mode_restart_fsm"]
    raw, buff_src = tables.verified_bundle("config/buff_template_holder.ab")
    env = bundle_environment(raw)
    holder, = [obj.read_typetree() for obj in env.objects if obj.type.name == "MonoBehaviour"]
    template, = [row for row in holder["_templates"] if row["templateKey"] == mode_buff["templateKey"]]
    events = {}
    for event in template["eventToActions"]["_items"]:
        node, = json.loads(event["value"]["SerializedState"])
        events[str(event["key"])] = node
    assert all(n["$type"].endswith("+SwitchMode") and n["_restartFSM"] and n["_targetType"] == "TARGET"
               for n in events.values())
    assert events["0"]["_loadModeFromBlackboard"] and not events["0"]["_restoreDefault"]
    assert events["1"]["_restoreDefault"] and not events["1"]["_loadModeFromBlackboard"]
    mode, = (bb["value"] for bb in mode_buff["blackboard"] if bb["key"] == "mode")
    assert mode == 2
    raw, actor_src = tables.verified_bundle(f"charpack/{unit}.ab")
    root = bundle_environment(raw).container[f"dyn/battle/prefabs/characters/{unit}.prefab"].deref()
    objects = root.assets_file.objects
    modes, = [d["_modes"] for ref in root.read_typetree()["m_Component"]
              if "_modes" in (d := objects[ref["component"]["m_PathID"]].read_typetree())]
    profile = []
    for ref in modes:
        data = objects[ref["m_PathID"]].read_typetree()
        name = objects[data["m_GameObject"]["m_PathID"]].read_typetree()["m_Name"]
        attack = objects[data["_attack"]["m_PathID"]].read_typetree()
        profile.append(dict(name=name, attack_id=data["_attack"]["m_PathID"],
                            projectile=attack["_projectileKey"], wait_for_invalid=attack["_waitForProjectileInvalid"],
                            keep_on_cast_end=attack["_notClearProjectileWhenCastEnd"],
                            interrupt_if_target_dead=attack["_interuptIfTargetDead"],
                            emit_to_invalid_input=attack["_emitToInputPosWhenTargetIsInvalid"],
                            emit_to_invalid_tile=attack["_emitToInputRootTileWhenTargetIsInvalid"],
                            interrupt_on_detach=attack["_interruptAbilityOnDetach"]))
    assert [p["name"] for p in profile] == ["Default", "S1", "S3"]
    assert all(not p["wait_for_invalid"] for p in profile)
    assert all(not (p["interrupt_if_target_dead"] or p["emit_to_invalid_input"] or p["emit_to_invalid_tile"]) for p in profile)
    return dict(mode=mode, mode_buff=mode_buff["buffKey"], nodes=events, modes=profile,
                skill=skill_src, template=buff_src, actor=actor_src, tables=tables.source["files"])


def virtual_slots():
    base = LIB.parents[3]
    meta = (base / "extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat").read_bytes()
    digest = hashlib.sha256(meta).hexdigest()
    assert digest == "cfb33cca91580e3aa19372b965fad93e184cb8e3bb3c2fef1a61c3100c89d0c0"

    def row(fmt, offset):
        # Same V079 static view as the archived name index; read only the needed records.
        data = bytes(meta[i] ^ (0x66 if i < 4096 or (i - 4096) % 65536 < 16384 else 0)
                     for i in range(offset, offset + struct.calcsize(fmt)))
        return struct.unpack(fmt, data)

    index = base / "native-index/symbols.sqlite"
    assert hashlib.sha256(index.read_bytes()).hexdigest() == "279a4f003005d4f6ef5dc2d1af6c8be2689853f2aa05b2a08e307310fa39c2e9"
    header = row("<68I", 0)
    slots = []
    with sqlite3.connect(index.resolve().as_uri() + "?mode=ro", uri=True) as db:
        for cls, slot, expected in ((11492, 186, "Unit.OnSwitchMode"), (11492, 150, "Character.get_attack"),
                                    (11492, 145, "Character.get_defaultMode"), (11479, 11, "AttackState.OnExit"),
                                    (13330, 38, "Ability.InterruptIfNot"),
                                    (13330, 55, "MultiChargeRangedAttack.OnCastEnd"),
                                    (13330, 69, "RangedAttack.ClearProjectile"), (11539,40,"Entity.get_alive"),
                                    (13330,78,"MultiChargeRangedAttack.OnCastOnTarget")):
            owner, offset = db.execute("select name,source_offset from types where id=?", (cls,)).fetchone()
            typ = row("<17I8H2I", offset)
            assert slot < typ[22]
            value, = row("<I", header[36] + 4 * (typ[14] + slot))
            assert value >> 29 == 3 and value & 1
            method_id = (value & 0x1fffffff) >> 1
            name, off = db.execute("select t.name||'.'||m.name,m.source_offset from methods m "
                                   "join types t on t.id=m.type_id where m.id=?", (method_id,)).fetchone()
            assert name == expected and row("<6I4H", off)[8] == slot
            slots.append(dict(type=owner, type_id=cls, slot=slot, entry_offset=hex(0x140 + 16 * slot),
                              target=name, method_id=method_id))
    return dict(metadata_sha256=digest, entries=slots)


def verify():
    image = LIB.read_bytes()
    assert hashlib.sha256(image).hexdigest() == DIGEST
    decoder = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    # Static slices from this release, checked against the native branch destinations.
    views = [(0x3158000, 0), (0x2b48000, -0x40000), (0x45f8000, 0x30000)]
    expected = {
        0x3158bfc: "bl #0x431ee54", 0x3158c18: "ldrb w1, [x19, #0x16]", 0x3158c24: "bl #0x2b4ad44",
        0x3158c30: "ldrb w2, [x19, #0x16]", 0x3158c34: "ldr w1, [sp, #0xc]", 0x3158c40: "bl #0x2b4abc4",
        0x2b4ac54: "b #0x2b4ac58", 0x2b4ad24: "b #0x2b4a954", 0x2b4adcc: "ldr x9, [x8, #0xa50]",
        0x2b4adf8: "b #0x2b4a954", 0x2b4aaf4: "bl #0x2b4e8c8", 0x2b4ab04: "str x21, [x19, #0x200]",
        0x2b4ab1c: "bl #0x2b4ea60", 0x2b4ab48: "ldr x9, [x8, #0xce0]", 0x2b4ab54: "blr x9",
        0x2b51d78: "tbz w21, #0, #0x2b51db8", 0x2b51d88: "bl #0x45f9108", 0x2b51d8c: "tbz w0, #0, #0x2b51db8",
        0x2b51d98: "ldr w20, [x0, #0x48]", 0x2b51da0: "bl #0x45f9750",
        0x2b51dac: "mov w1, w20", 0x2b51db4: "bl #0x45f9210",
        0x45f9750: "mov w1, #-1", 0x45f9758: "b #0x45f93e4", 0x45f9274: "b #0x45f93e4",
        0x45f94e4: "bl #0x8eacae4", 0x8ead470: "b #0x2af6b4c",
        0x2af6c18: "ldr x9, [x8, #0xaa0]", 0x2af6c20: "blr x9", 0x2af6c6c: "ldr x9, [x8, #0x3a0]",
        0x2af6c74: "blr x9", 0x2b47988: "ldr x8, [x19, #0x200]", 0x2b47990: "ldr x0, [x8, #0x40]",
        0x2fb5f94: "bl #0x2fb6004", 0x2fbde18: "ldrb w0, [x19, #0x22c]",
        0x2fb607c: "ldrb w8, [x19, #0x22c]", 0x2fb6080: "cbz w8, #0x2fb60b8",
        0x2fb6084: "ldrb w8, [x19, #0x22d]", 0x2fb6088: "cbnz w8, #0x2fb60b8",
        0x2fb60ac: "ldr x9, [x8, #0x590]", 0x2fb60b4: "blr x9", 0x2fb60c8: "b #0x2fbe3dc",
        0x2fb70a0:"bl #0x2631ca8", 0x2631db8:"bl #0x661d7b8", 0x2631dbc:"tbz w0, #0, #0x2631ebc",
        0x2631e14:"ldr x9, [x8, #0x620]", 0x661d89c:"bl #0x7e7b018", 0x661d8dc:"ldr x9, [x8, #0x3c0]",
        0x661d8e4:"blr x9", 0x2747d68:"bl #0x45f9108", 0x2747dcc:"b #0x98a24e8",
        0x2fb70dc:"tbz w0, #0, #0x2fb7460", 0x2fb7104:"cbz w8, #0x2fb7208",
        0x2fb722c:"tbz w0, #0, #0x2fb7460", 0x2fb7460:"mov w0, wzr",
    }
    for address, asm in expected.items():
        code = image[address:address + 4]
        for start, delta in views:
            if start <= address < start + 0x4000:
                code = bytes(b ^ 0x18 for b in image[address + delta:address + delta + 4])
        ins, = decoder.disasm(code, address)
        assert ins.mnemonic + " " + ins.op_str == asm, hex(address)
    return dict(native_sha256=DIGEST, slots=virtual_slots(), config=configuration(),
                instructions={hex(k): v for k, v in expected.items()},
                limits=["运行中的状态机才执行 Stop/Start，重启传回已保存的状态编号。",
                        "当前模式先替换再重启；退出攻击状态查询当时的攻击能力，不能据此断言打断旧能力。",
                        "所读普通/S3普攻的本地 OnCastEnd 清弹分支关闭；未执行实战实例或全局弹体清理路径。"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = json.dumps(verify(), ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(report, encoding="utf8")
    else:
        print(report, end="")
