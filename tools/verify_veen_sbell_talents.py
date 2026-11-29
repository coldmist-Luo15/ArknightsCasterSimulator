"""Check V079 buff graph bindings, native branches, and the model's combat callbacks."""
import hashlib
import json

from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.caster_model import execute_caster_event
from arkengine.caster_prefabs import caster_prefab_evidence
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables
from tools.v079_instructions import check_sites
from tools.verify_mystic_rounding import DIGEST, LIB


def verify():
    image = LIB.read_bytes()
    assert hashlib.sha256(image).hexdigest() == DIGEST
    sites = check_sites(image, {
        "charge_listener_changes_marker": {0x307bc50: "bl #0x307bc8c", 0x307bc60: "b.ne #0x307bc74",
                                          0x307bc88: "b #0x307be84"},
        "checker_initial_and_sample": {0x30281ac: "b #0x30281b0", 0x30282b0: "b #0x26ee91c",
                                       0x302839c: "mov w1, wzr", 0x30283a8: "b #0x3e381dc",
                                       0x3028424: "bl #0x3e38204", 0x3028428: "tbz w0, #0, #0x302845c",
                                       0x3028438: "bl #0x3e38224", 0x3028440: "bl #0x30281b0",
                                       0x3028458: "b #0x301f364", 0x30284c4: "mov w1, #0xa"},
        "ticker_zero_then_every_ten": {0x3e381f0: "mov w8, wzr", 0x3e38208: "subs w9, w8, #1",
                                        0x3e38218: "cmp w8, #0", 0x3e38238: "str w8, [x0, #0x14]"},
        "toggle_off_replaces_buffs": {0x302de2c: "b #0x302e774", 0x302de38: "bl #0x2629090",
                                      0x302de4c: "b #0x302eee8"},
        "lethal_modifier_consumer": {0x31fbc9c: "bl #0x292b48c", 0x31fbd14: "bl #0x274e9ec",
                                      0x31fbd18: "tbnz w0, #0, #0x31fbca4", 0x31fbd98: "b #0x292c910",
                                      0x31fbac8: "cmp x8, x9", 0x31fbacc: "cset w0, eq"},
        "heal_via_max_hp": {0x31e1a88: "bl #0x2748144", 0x31e1ad8: "bl #0x431f254",
                            0x31e1b1c: "bl #0x292df04", 0x31e1b6c: "bl #0x275a25c"},
    }, {0x3028000: -0x30000, 0x3078000: 0x30000, 0x3e38000: 0x10000, 0x31f8000: 0x30000})
    tables = PinnedTables()
    veen = resolve_caster_loadout(tables, "维伊", 2, "Y")
    evidence = caster_prefab_evidence(tables, veen["operator_id"], 2, module_id=veen["module"],
                                      module_level=3, skill_level=10)
    parts = evidence["character"]["components"]
    talent = [c for c in parts if c["path"].endswith("Talents/1")]
    toggle, = (c["fields"] for c in talent if c["script"] == "ToggleablePassiveBuffAbility")
    checker, = (c for c in talent if c["script"] == "FilterBuffToggleChecker")
    assert toggle["_checker"]["m_PathID"] == checker["id"]
    assert (toggle["_isInverseToggle"], checker["fields"]["_excludeBuff"], checker["fields"]["_buffKey"]) == (
        0, 0, "veen_charge_ball_merged")
    assert [toggle[key][0]["buffKey"] for key in ("_buffs", "_buffsWhenToggleOff")] == [
        "veen_t_1[atk]", "veen_t_1[attack_speed]"]
    listeners = {c["fields"]["_chargedBuffs"][0]["buffKey"]: c["fields"] for c in parts
                 if c["script"] == "ChargeTimeListener"}
    assert listeners["veen_charge_ball_merged"]["_chargeTimeBlackboardKey"] == "merge_cnt"
    assert listeners["veen_has_charge_ball"]["_chargeTimeThreshold"] == 1
    assert all(v["_condType"] == 3 for v in listeners.values())

    callbacks = [dict(kind="attach", frame=0)]
    for frame in range(1, 23):
        units = 1 if frame < 3 else 3 if frame < 15 else 0
        callbacks.extend([dict(kind="charge_listener", frame=frame, energy_units=units),
                          dict(kind="talent_tick", frame=frame), dict(kind="module_tick", frame=frame)])
    event = dict(kind="storage_callbacks", frame=0, callbacks=callbacks)
    rows = execute_caster_event(tables, veen, event)["result"]["events"]
    sampled = {r["frame"]: (r["attack_ratio"], r["attack_speed"]) for r in rows if r["kind"] == "module_tick"}
    assert sampled[1] == sampled[10] == (0, 45)
    assert sampled[11] == sampled[20] == (.12, 30)
    assert sampled[21] == (0, 15)

    sbell = resolve_caster_loadout(tables, "圣聆初雪", 1, "Y")
    initial = dict(kind="sbell_blessing", frame=11, max_hp_q32=2500*ONE, hp_q32=0, blessing_available=True)
    lethal = dict(initial, callback="TRY_SET_HP_ZERO", undeadable=False, modifier_cancelled=False,
                  selected_enemy_ids=["ground", "air"])
    def received(**fields):
        return execute_caster_event(tables, sbell, fields)
    first = received(**lethal)
    assert (first["hp_after_q32"], first["consumed_hp_zero"], first["blessing_available"]) == (2500*ONE, True, False)
    assert [(b["target"], b["duration_seconds"]) for b in first["buff_applications"]] == [
        ("ground", 8), ("air", 8), (sbell["operator_id"], 4)]
    for change in (dict(undeadable=True), dict(modifier_cancelled=True), dict(blessing_available=False)):
        r = received(**dict(lethal, **change))
        assert not r["consumed_hp_zero"] and not r["buff_applications"]
        assert r["blessing_available"] == change.get("blessing_available", True)
    for side, flags, n in (("ENEMY", [], 1), ("ALLY", [], 0), ("ENEMY", ["INVISIBLE"], 0)):
        r = received(**dict(initial, callback="ON_TAKE_DAMAGE", hp_q32=100*ONE,
                            damage_source=dict(id="attacker", side=side, flags=flags)))
        assert len(r["buff_applications"]) == n
        assert not n or r["buff_applications"][0]["duration_seconds"] == 2
    return dict(library_sha256=DIGEST, instructions=sites, sampled=sampled, lethal=first)


if __name__ == "__main__":
    print(json.dumps(verify(), ensure_ascii=False, indent=2))
