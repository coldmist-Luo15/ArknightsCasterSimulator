"""Run the seven named casters through their formal 1-9 stage entry (CN V079)."""
import argparse
from collections import Counter
from copy import deepcopy

from arkengine.caster_catalog import _modules
from arkengine.caster_stage import run_caster_stage
from arkengine.opening_scene import PinnedTables


# Operator, native skill slot and the observed effect which must occur during combat.
EFFECTS = {
    "char_4204_mantra": {2: "primary_impact", 3: "field_attached"},
    "char_134_ifrit": {2: "attack_hit", 3: "channel_hit"},
    "char_180_amgoat": {2: "explosion", 3: "volcano_hit"},
    "char_213_mostma": {2: "channel_hit", 3: "skill_hit"},
    "char_1038_whitw2": {1: "remote_funnel_hit", 2: "remote_funnel_hit", 3: "wolf_attached_hit"},
    "char_377_gdglow": {1: "drone_hit", 3: "drone_hit"},
    "char_4141_marcil": {1: "skill_hit", 3: "explosion_hit"},
}


class DurableSoldiers(PinnedTables):
    """Keep a standard soldier alive to observe displacement and shard stun after damage."""
    def read(self, relative):
        table = super().read(relative)
        if relative == "levels/enemydata/enemy_database.json":
            table = deepcopy(table)
            soldier = next(r for r in table["enemies"] if r["Key"] == "enemy_1002_nsabr")
            soldier["Value"][0]["enemyData"]["attributes"]["maxHp"]["m_value"] = 90000
        return table


def stage_input(uid, slot, module, durable=False):
    later = uid in ("char_134_ifrit", "char_213_mostma", "char_4141_marcil")
    north = uid == "char_213_mostma" or durable
    start = 1250 if later else 650
    wave = 2300 if later else 1690
    buttons = (2460, 4650) if later else (1800, 4450)
    if north:
        buttons = (2340, 4640) if uid == "char_4141_marcil" else (2640, 4600)
    actions = [dict(operator_id=uid, frame=start, row=2, col=2 if north else 6, direction="UP" if north else "RIGHT")]
    if (uid, slot) not in (("char_134_ifrit", 2), ("char_180_amgoat", 2)):
        actions.extend(dict(kind="skill", operator_id=uid, frame=f, phase="after_tick") for f in buttons)
    return dict(scene_model="caster_combat", stage_id="main_01-09",
                squad=[dict(operator=uid, skill=slot, module=module, module_level=3)], actions=actions,
                clock=dict(fragment_start_frame=wave, cost_input_order="cost_before_input", spawn_schedule="native_wave"),
                movement=dict(first_born_tick_delay_frames=1), battle_random_seed=41, map_random_seed=19)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operators", nargs="*", help="operator ID suffixes, such as mantra mostma")
    parser.add_argument("--durable", action="store_true", help="exercise Mostima S3 push and Marcille S3 shards")
    parser.add_argument("--redeploy", action="store_true", help="withdraw and redeploy before the same wave and skill inputs")
    args = parser.parse_args()
    for uid, slots in EFFECTS.items():
        if args.operators and uid.rsplit("_", 1)[1] not in args.operators:
            continue
        if args.durable and uid not in ("char_213_mostma", "char_4141_marcil"):
            continue
        tables = DurableSoldiers() if args.durable else PinnedTables()
        modules = [m["typeName2"] for _, m, _ in _modules(tables, uid) if m["typeName2"] in ("X", "Y")]
        for slot, effect in slots.items():
            if args.durable:
                if slot != 3:
                    continue
                effect = "push" if uid == "char_213_mostma" else "shard_stun"
            for module in modules:
                req = stage_input(uid, slot, module, args.durable)
                if args.redeploy:
                    first=req["actions"][0]
                    leave=dict(kind="withdraw",operator_id=uid,frame=first["frame"]+30,phase="after_tick")
                    offset=2700
                    req["actions"]=[first,leave,*[dict(a,frame=a["frame"]+offset) for a in req["actions"]]]
                    req["clock"]["fragment_start_frame"]+=offset
                result = run_caster_stage(tables, req)
                counts = Counter(e["kind"] for e in result["events"])
                if not counts[effect] or result["stop"] not in ("stage_defeat", "stage_victory_projected"):
                    raise AssertionError((uid, slot, module, effect, result["stop"], counts))
                if args.redeploy:
                    frames=[e["frame"] for e in result["events"] if e["kind"] in ("deployed","deployment","deploy")]
                    if frames != [first["frame"],first["frame"]+offset]:
                        raise AssertionError((uid,slot,module,"deployments",frames))
                escapes = result["escapes"]
                if len({e["instance"] for e in escapes}) != len(escapes):
                    raise AssertionError((uid, slot, module, "duplicate exit"))
                print(uid, f"S{slot} {module}3", effect, counts[effect], "F", result["through_frame"],
                      "life", result["remaining_life"], result["stop"], flush=True)


if __name__ == "__main__":
    main()

