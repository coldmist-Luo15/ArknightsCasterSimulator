"""Exercise every requested max-potential skill and mutually exclusive max-level equipment loadout."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine.caster_catalog import caster_catalog, resolve_caster_loadout, target_casters
from arkengine.caster_model import _assets, execute_caster_event
from arkengine.caster_flight import projectile_reach
from arkengine.caster_prts import caster_prts_evidence
from arkengine.opening_scene import PinnedTables
from arkengine.caster_skill_animations import skill_animation_evidence


# Revisit these operator slots after 死芒, 夕 and 蜜蜡. Shared skill IDs can belong to other operators.
DEFERRED_SKILLS = {("妮芙",1),("玛露西尔",2),("澄闪",2),("和弦",1),("维伊",1),("谬因",1),("莫斯提马",1)}


def check(tables, *, active_only=False):
    roster = caster_catalog(tables)["operators"]
    units = target_casters(tables)
    ranges = dict(kind="range", frame=0, rows=11, cols=15, placement=dict(row=5,col=5,direction="RIGHT"),
                  allied_turns=[], relays=[], upgraded=False)
    rows = []
    flights = {}
    target_samples = [[1+i*.01,0,.25] for i in range(90)]
    flight = dict(kind="flight",frame=100,origin=[0,0,0],target_mounts=target_samples,round_position=True,
                  attached_position=target_samples[0],cached_target_at_init=target_samples[0])
    trait_event = dict(kind="module_trait",frame=0,normal_attack_hit=True,sp_blocked=False,target_level="ELITE",
                       arts_damage=100,charges_at_module_poll=1,eligible_aura_members=2,active_trait_mode=True,
                       prior_hits_on_same_target=1,jump_index=1,distance_tiles=2,in_elemental_burst=True,
                       burst_enemy_in_range=True,blocked_by_own_summon=True)
    for actor in roster:
        if active_only and actor["name"] in ("死芒","夕","蜜蜡"):
            continue
        for skill in actor["skills"]:
            if (actor["name"],skill["slot"]) in DEFERRED_SKILLS:
                continue
            for mod in actor["modules"]:
                c = resolve_caster_loadout(tables, actor["id"], skill["slot"], mod["id"])
                if (c["potential"] != units[actor["id"]]["maxPotentialLevel"]+1 or c["skill_level"] != skill["max_level"]
                        or c["module_level"] != max(mod["levels"]) or mod["special"]):
                    raise ValueError(f"满配断言失败 {actor['name']} {skill['id']} {mod}")
                raw = _assets(tables,c)
                for key in raw["projectiles"]:
                    if key not in flights:
                        flights[key] = projectile_reach(tables,raw,dict(flight,projectile=key))
                wiki = caster_prts_evidence(actor["id"], c["skill"], c["module"], c["module_level"])
                if wiki["skill"]["id"] != raw["skill_id"] or raw["module_id"] != c["module"]:
                    raise ValueError("实包、PRTS 与所选配置不匹配")
                spatial = execute_caster_event(tables,c,ranges)
                trait = execute_caster_event(tables,c,trait_event)
                timing = execute_caster_event(tables,c,dict(kind="cast",frame=0,horizon=6000),evidence=raw)["relative_to_commit"]
                intro = skill_animation_evidence(tables,c["operator_id"],c["skill"])
                start = dict(kind="start",frame=100,phase="after_tick",sp=c["skill_row"]["spData"]["spCost"])
                controller = intro["controller"]["script"]
                if controller.startswith("ReplacementSkill"):
                    start.update(source="before_attack",trigger_search_passed=True)
                elif controller.startswith("ToggleSkill"):
                    start.update(toggled=False)
                elif controller == "AttachOrDetachSkill":
                    start.update(previous_uses_this_deployment=0)
                first = execute_caster_event(tables,c,start,evidence=raw)
                rows.append(dict(name=c["name"], operator_id=c["operator_id"], potential=c["potential"], skill_id=c["skill_id"],
                                 skill_level=c["skill_level"], module_id=c["module"], module_level=c["module_level"],
                                 panel=c["panel_attributes"], sample_branch_trait=trait, prts=wiki["source"]["permalink"],
                                 skill_prefab=intro["skill_prefab"], source_animation=intro["controller_begin_status"],
                                 sample_trigger=start, start_status=first["status"], sample_commit_frame=first["cast_frame"],
                                 sample_spell_frame=first["spell_frame"],
                                 range_status=spatial["status"], range_dependency=spatial.get("reason"),
                                 cast_controller=timing["controller"], block_while_affecting=timing["blocks_sp_while_affecting"],
                                 recovery_basis=timing["recovery_basis"],
                                 first_unblocked_recovery_tick=timing["first_unblocked_recovery_tick"],
                                 cast_dependencies=timing["unresolved"], missing_assets=raw["unresolved"]))
    return dict(version=tables.source["version_label"], operators=len({r["operator_id"] for r in rows}),
                loadouts=len(rows), checks=rows, flight_fixture=flight, projectile_checks=flights)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--active-only",action="store_true",help="本轮核对其余22位，死芒、夕和蜜蜡排在最后")
    args = parser.parse_args()
    result = check(PinnedTables(),active_only=args.active_only)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(result["operators"], result["loadouts"])
