"""Verify V079 paralysis at ordinary enemy SpellOn, timeout, stack debit and Mantra's hit."""
import hashlib
import json

from arkengine.battle_random import BattleRandom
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
        "enemy_spell_gate": {0x2b10f48: "bl #0x2627388", 0x2b10f4c: "mov w1, #3",
                             0x2b10f64: "bl #0x274e3b0", 0x2b10f6c: "mov w8, #4",
                             0x2b10f70: "str w8, [x19]", 0x2b10f7c: "mov w0, wzr"},
        "palsy_event_and_finish": {0x2b10db0: "bl #0x275e58c", 0x2b10dbc: "bl #0x274a44c",
                                   0x2b10e04: "bl #0x2afc444", 0x2b10e0c: "mov w1, #4",
                                   0x2b10e18: "bl #0x262926c"},
        "reverse_probability_consume": {0x3208b78: "bl #0x2752218", 0x3208ba8: "bl #0x266d908",
                                        0x3208bd8: "bl #0x292b098", 0x3208d24: "mov w0, #1",
                                        0x3208d44: "b #0x98a6e30"},
        "override_and_enabled_buffs": {0x26dde70:"bl #0x43211d8",0x26ddfdc:"bl #0x431f254",
                0x26dd178:"bl #0x26e8034",0x26e80e4:"bl #0x26d98f4",0x26e80f4:"mov w1, #1",
                0x26e80f8:"mov w24, #1",0x26e8100:"bl #0x26d95f8",0x27522e0:"b #0x26f1b18",
                0x26f1d74:"bl #0x26d9580",0x26f1d78:"tbz w0, #0, #0x26f1c5c",
                0x26f1db8:"bl #0x431f254"},
    }, {0x3208000: 0x10000,0x26e8000:0x50000})
    tables = PinnedTables()
    card = resolve_caster_loadout(tables, "真言", 2, "X")
    evidence=caster_prefab_evidence(tables,card["operator_id"],2,skill_level=10,module_id=card["module"],module_level=3)
    buffs=[b for c in evidence["character"]["components"] for b in c["fields"].get("_buffs",[])
           if b["buffKey"]=="palsy_prob_retain"]
    assert buffs and all((b["priorityBBKeys"],b["overrideType"],b["maxStackCnt"],b["disableOverride"])==
                         (["prob"],0,1,0) for b in buffs)
    event = dict(kind="mantra_enemy_attack", frame=100, spell_frame=130, first_trigger_update_frame=101,
                 stacks=2, palsy_immune=False, ability_ignores_palsy=False, talent_aura_active=True,
                 enemy=dict(level="NORMAL", hp_q32=5000*ONE))
    def run(seed, **changes):
        rng = BattleRandom(seed)
        result = execute_caster_event(tables, card, dict(event, **changes), stream=rng)
        return result, rng.draws
    retained, draws = run(0)
    assert retained["interrupted"] and retained["frame"] == 130 and retained["remaining_stacks"] == 2 and draws == 1
    assert retained["hp_after_q32"] == 5000*ONE - retained["stages"][-1]["damage_q32"] < 5000*ONE
    delayed, draws = run(4, spell_frame=230)
    assert delayed["frame"] == 160 and delayed["remaining_stacks"] == 1 and draws == 1
    assert delayed["stages"][1]["cause"] == "delayed_trigger" and delayed["hp_after_q32"] == retained["hp_after_q32"]
    for condition in ({"palsy_immune": True}, {"ability_ignores_palsy": True}, {"stacks": 0}):
        normal, draws = run(4, **condition)
        assert not normal["interrupted"] and draws == 0 and normal["hp_after_q32"] == 5000*ONE
    outside, draws = run(4, talent_aura_active=False)
    assert outside["interrupted"] and outside["remaining_stacks"] == 1 and outside["hp_after_q32"] == 5000*ONE and draws == 0
    # Seed 4 starts at .706. A 30% source retains, a 10% source alone consumes.
    combined,draws=run(4,other_retention_probabilities=[.1,.3])
    assert combined["remaining_stacks"]==2 and draws==1 and combined["hp_after_q32"]==retained["hp_after_q32"]
    weaker,draws=run(4,other_retention_probabilities=[.1,.1])
    assert weaker["remaining_stacks"]==1 and draws==1
    foreign,draws=run(4,talent_aura_active=False,other_retention_probabilities=[.3])
    assert foreign["remaining_stacks"]==2 and draws==1 and foreign["hp_after_q32"]==5000*ONE
    return dict(library_sha256=DIGEST, instructions=sites, retained=retained, delayed=delayed,combined=combined,foreign=foreign)


if __name__ == "__main__":
    print(json.dumps(verify(), ensure_ascii=False, indent=2))
