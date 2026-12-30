"""对固定的术师操作轴按种子独立运行整局，记录样本通过率和可复现的种子对。"""
import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
import json
from math import sqrt
import os
from pathlib import Path
from random import Random

from arkengine.caster_stage import run_caster_stage
from arkengine.caster_start import trace_manual_inputs
from arkengine.caster_catalog import MORPHEUS_NAMES
from arkengine.input_readiness import InputReadiness, stage_readiness
from arkengine.opening_scene import PinnedTables
from arkengine.recal_scene import STAGE_ID as RECAL_H5_1
from arkengine.recal_variants import RecalVariants
from arkengine.replay_scope import combat_scope, scope_counts
from arkengine.skill_recovery import LIN_DRAW_OPTIONS

DEFAULT_WORKERS = min(8, os.cpu_count() or 1)


def trial_seeds(trials, sample_seed, fixed_map=None):
    # This generator selects inputs for the experiment. Battle draws run inside V079 BattleRandom.
    sampling=Random(sample_seed)
    for _ in range(trials):
        battle=sampling.randrange(1<<31)
        map_seed=sampling.randrange(1<<31)
        yield battle,map_seed if fixed_map is None else fixed_map


def seed_request(request, battle, map_seed):
    scene=deepcopy(request)
    scene.pop("end_frame",None)
    for field in ("eyja_deployment_seed",*LIN_DRAW_OPTIONS):
        scene.pop(field,None)
    scene.update(scene_model="caster_combat",battle_random_seed=battle,map_random_seed=map_seed)
    return scene


def seed_row(battle, map_seed, result):
    row=dict(battle_random_seed=battle,map_random_seed=map_seed)
    if "combat_scope" in result:
        row["combat_scope"] = result["combat_scope"]
    stop=result.get("stop",result.get("status"))
    outcome="unsettled"
    if "error" in result:
        return dict(row, outcome=outcome, reason=result["error"])
    if not result.get("combat_unresolved"):
        if stop=="stage_victory_projected":
            outcome="win"
        elif stop in ("stage_defeat","stage_defeated"):
            outcome="loss"
    row.update(outcome=outcome,through_frame=result.get("through_frame"),remaining_life=result.get("remaining_life"))
    if outcome=="unsettled":
        row["reason"]=result.get("combat_unresolved") or stop or "no_stage_outcome"
    if "inputs" in result:
        row["inputs"] = result["inputs"]
    return row


def stage_input_receipts(request, result, watches):
    """Match explicit same-frame stage receipts. Ambiguous or absent evidence stays unconfirmed."""
    actions = defaultdict(list)
    events = defaultdict(list)
    watched_frames = {frame for group in watches for frame, _ in group}
    for action in request["actions"]:
        if action["frame"] in watched_frames:
            actions[action["frame"]].append(action)
    for event in result.get("events", ()):
        if event.get("frame") in watched_frames:
            events[event["frame"]].append(event)
    accepted = {"deploy": {"deployed", "deploy", "deployment", "ally_deployed"}, "withdraw": {"withdraw"},
                "chant_stop": {"additional_chant_stopped"},
                "skill": {"skill_pressed", "morphs_skill_start", "volcano_cast"}}
    rejected = {"deploy": {"deploy_rejected"}, "withdraw": {"withdraw_rejected"},
                "chant_stop": {"chant_stop_rejected"},
                "skill": {"skill_button_rejected", "skill_input_rejected", "skill_rejected"}}
    through = result.get("through_frame")

    def receipt(frame, order):
        action = actions[frame][order]
        uid, kind = action.get("operator_id"), action.get("kind", "deploy")
        record = dict(frame=frame, kind=kind, operator_id=uid, status="unconfirmed")
        if through is not None and frame > through:
            return dict(record, status="not_reached")
        same_kind = [a for a in actions[frame] if a.get("kind", "deploy") == kind]
        if uid is None:
            return record
        rows = events[frame]
        if sum(a.get("operator_id") == uid for a in same_kind) != 1:
            if kind != "skill":
                return record
            ordinal = sum(a.get("kind") == kind and a.get("operator_id") == uid for a in actions[frame][:order])
            rows = [e for e in rows if e.get("button_ordinal") == ordinal]
        statuses = set()
        for e in rows:
            owner = e.get("operator_id") or e.get("source")
            if owner is None and len(same_kind) == 1:
                owner = result.get("operator_id")
            if owner != uid:
                continue
            name = e.get("kind")
            if name in accepted.get(kind, ()):
                statuses.add("accepted")
            elif name in rejected.get(kind, ()):
                statuses.add("rejected:" + str(e.get("reason", name)))
            elif (kind == "skill" and e.get("outcome") and
                  (name == "skill_button" or name == "trigger_delivery" and e.get("trigger") == "MANUAL")):
                outcome = e["outcome"]
                if (outcome.startswith("rejected_") or outcome in
                      ("insufficient_sp", "skill_active", "sp_not_ready", "owner_unavailable", "not_discardable",
                       "wrong_trigger_for_new_cast", "cast_failed_at_ability_or_target_gate", "state_switch_rejected")):
                    statuses.add("rejected:" + outcome)
                elif (name == "trigger_delivery" and e.get("cast_frame") is not None or outcome.startswith("cast_and_")
                        or outcome in ("cast_reached_ability_specific_spell", "discarded")):
                    statuses.add("accepted")
        # 触发器的通用拒绝与干员自身的拒绝原因常同帧出现，保留更具体的一条。
        if len(statuses) > 1 and all(s.startswith("rejected:") for s in statuses):
            statuses.discard("rejected:rejected_at_trigger_gate")
        if len(statuses) == 1:
            record["status"] = statuses.pop()
        return record

    return [[receipt(f, i) for f, i in group] for group in watches]


def evaluate_seed(tables, request, battle, map_seed, *, watches=None, include_scope=False, readiness=False):
    scene = seed_request(request, battle, map_seed)
    if include_scope and tables.data_version != "V080" and any(
            str(p.get("operator", p.get("operator_id"))).strip().casefold() in MORPHEUS_NAMES for p in scene["squad"]):
        from arkengine.v080_tables import V080Tables
        tables = V080Tables()
    tables.begin_scene()
    observer = InputReadiness(scene["actions"]) if readiness and watches else None
    trace = trace_manual_inputs.set(watches is not None)
    ready_trace = stage_readiness.set(observer)
    try:
        result=run_caster_stage(tables,scene)
        if watches is not None:
            result["inputs"] = stage_input_receipts(scene, result, watches)
            if observer is not None:
                for group in result["inputs"]:
                    for receipt in group:
                        if receipt["status"] == "accepted":
                            key = receipt["frame"], receipt["operator_id"], receipt["kind"]
                            receipt.update(observer.receipts.get(key, {}))
    except ValueError as exc:
        result = dict(error=str(exc))
    finally:
        stage_readiness.reset(ready_trace)
        trace_manual_inputs.reset(trace)
    if include_scope:
        result["combat_scope"] = combat_scope(tables, scene, result)
    return seed_row(battle, map_seed, result)


def summarize(runs):
    total=len(runs)
    wins=sum(r["outcome"]=="win" for r in runs)
    losses=sum(r["outcome"]=="loss" for r in runs)
    unsettled=total-wins-losses
    return dict(trials=total,wins=wins,losses=losses,unsettled=unsettled,
                sample_win_rate=wins/total if total and not unsettled else None,
                unresolved_rate_bounds=[wins/total,(wins+unsettled)/total] if total and unsettled else None,runs=runs,
                **(scope_counts(runs) if any("combat_scope" in r for r in runs) else {}))


def evaluate(tables, request, seeds):
    return summarize([evaluate_seed(tables, request, *pair) for pair in seeds])


def _init_batch(requests, plan, watches, include_scope, readiness):
    global _batch_tables, _batch_requests, _batch_plan, _batch_watches, _batch_scope, _batch_readiness
    _batch_tables = PinnedTables()
    _batch_requests = requests
    _batch_plan = plan
    _batch_watches = watches
    _batch_scope = include_scope
    _batch_readiness = readiness


def _run_pair(tables, requests, plan, pair, watches, include_scope, readiness):
    if plan is None:
        return [evaluate_seed(tables, request, *pair, watches=watches[i] if watches is not None else None,
                              include_scope=include_scope, readiness=readiness)
                for i, request in enumerate(requests)]
    tables.begin_scene()
    scene = seed_request(requests[0], *pair)
    results = plan.run(tables, scene, include_scope=include_scope)
    if include_scope:
        for request, result in zip(requests, results, strict=True):
            if "combat_scope" not in result:
                result["combat_scope"] = combat_scope(tables, request, result)
    return [seed_row(*pair, result) for result in results]


def _evaluate_pair(pair):
    return _run_pair(_batch_tables, _batch_requests, _batch_plan, pair, _batch_watches, _batch_scope, _batch_readiness)


def _shared_plan(requests, watches, *, deployment_readiness=False):
    if not requests or (len(requests) == 1 and watches is None) or requests[0].get("stage_id") != RECAL_H5_1:
        return None
    if any(str(p.get("operator", p.get("operator_id"))).strip().casefold() in MORPHEUS_NAMES for p in requests[0]["squad"]):
        return None  # the formal dispatcher selects a different model edition
    # Batch evaluation supplies the same seeds and settlement horizon to every variant.
    settings = [seed_request({k: v for k, v in q.items() if k != "actions"}, 0, 0) for q in requests]
    if all(s == settings[0] for s in settings):
        try:
            return RecalVariants(requests, watches, deployment_readiness=deployment_readiness)
        except ValueError:
            pass  # invalid requests keep their individual validation outcomes
    return None


def evaluate_batch(requests, seeds, *, workers=DEFAULT_WORKERS, watches=None, include_scope=False,
                   readiness=False):
    """Run the same ordered seed pairs against each request with per-process asset caches."""
    requests, seeds = tuple(requests), list(seeds)
    if workers < 1:
        raise ValueError("workers 需要正整数")
    columns = [[] for _ in requests]
    if requests and seeds:
        plan = _shared_plan(requests, watches, deployment_readiness=readiness)
        if workers == 1 or len(seeds) == 1:
            tables = PinnedTables()
            for pair in seeds:
                for column, row in zip(columns, _run_pair(tables, requests, plan, pair, watches, include_scope, readiness)):
                    column.append(row)
        else:
            with ProcessPoolExecutor(max_workers=min(workers,len(seeds)),initializer=_init_batch,
                                     initargs=(requests, plan, watches, include_scope, readiness)) as pool:
                for rows in pool.map(_evaluate_pair,seeds):
                    for column, row in zip(columns, rows):
                        column.append(row)
    return [summarize(column) for column in columns]


def wilson_95(wins,total):
    z=1.959963984540054
    p=wins/total
    center=p+z*z/(2*total)
    margin=z*sqrt(p*(1-p)/total+z*z/(4*total*total))
    divisor=1+z*z/total
    return [0. if wins==0 else (center-margin)/divisor,
            1. if wins==total else (center+margin)/divisor]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request",type=Path)
    parser.add_argument("--trials",type=int,required=True,help="整局样本数")
    parser.add_argument("--sample-seed",type=int,default=0,help="复现本批种子对的抽样编号")
    parser.add_argument("--workers",type=int,default=DEFAULT_WORKERS,help="并行进程数，默认 %(default)s")
    parser.add_argument("--sample-map-seed",action="store_true",help="每局重抽地图种子")
    args=parser.parse_args()
    if args.trials<1:
        parser.error("--trials 需要正整数")
    if args.workers<1:
        parser.error("--workers 需要正整数")
    request=json.loads(args.request.read_bytes())
    fixed_map=None if args.sample_map_seed else request.get("map_random_seed")
    result,=evaluate_batch([request],trial_seeds(args.trials,args.sample_seed,fixed_map),
                           workers=args.workers,include_scope=True)
    result.update(sample_seed=args.sample_seed,map_seed_mode="sampled" if fixed_map is None else "fixed")
    result["wilson_95"]=None if result["unsettled"] else wilson_95(result["wins"],args.trials)
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
