"""Probe ordinary conditional casts through the editor, live stage and actual input receipts."""

import argparse
import gzip
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from pathlib import Path

from arkengine.action_timeline import resolved_actions
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.caster_stage import run_caster_stage
from arkengine.replay_scope import combat_scope
from tools.axis_coverage import coverage
from tools.axis_document import load_document
from tools.axis_native import NativeMap
from tools.eval_seeds import read_json
from tools.placement_prior import BENCHMARK, load_tables

STAGE = "act28side_ex08"


def stage_request(members, end, stage=STAGE):
    q = dict(
        stage_id=stage,
        scene_model="caster_combat",
        battle_random_seed=362682414,
        map_random_seed=1301131435,
        clock=dict(
            cost_input_order="cost_before_input", spawn_schedule="native_wave", fragment_start_frame=0
        ),
        movement=dict(first_born_tick_delay_frames=1),
        squad=[],
        actions=[],
    )
    if end is not None:
        q["end_frame"] = end
    # Deliberately misleading frame estimates. Only the live conditions should control the actions.
    for short, n, manual, position, module in members:
        p = next(
            r
            for r in read_json(BENCHMARK)["rows"]
            if r["operator"].endswith("_" + short)
            and r["skill"] == n
            and (not module or r["module"] == module)
        )
        uid = p["operator"]
        q["squad"].append(dict(operator_id=uid, skill=n, module=p["module"]))
        row, col, direction = position
        when = dict(start=0, delay=1, all=[dict(type="deployable", actor=uid, row=row, col=col)])
        if len(q["squad"]) > 1:
            when["all"].append(dict(type="deployed_once", actor=q["squad"][-2]["operator_id"]))
        q["actions"].append(
            dict(
                kind="deploy",
                operator_id=uid,
                frame=30 + len(q["squad"]),
                row=row,
                col=col,
                direction=direction,
                when=when,
            )
        )
        if manual:
            q["actions"].append(
                dict(
                    kind="skill",
                    operator_id=uid,
                    frame=50 + len(q["squad"]),
                    when=dict(start=1, delay=0, all=[dict(type="sp_ready", actor=uid)]),
                )
            )
    q["actions"].sort(key=lambda a: a["frame"])
    return q


def jobs(modes=("team", "solo"), selections=(), *, unmodded=False):
    for item in coverage(STAGE)["rows"]:
        uid = item["operator_id"]
        if selections and not any(p in (uid, uid.split("_")[-1], item["name"]) for p in selections):
            continue
        for module in (None,) if unmodded else item["modules"]:
            for mode in modes:
                yield dict(
                    operator_id=uid,
                    skill=item["skill"],
                    name=item["name"],
                    module=module,
                    mode=mode,
                    status=item["status"],
                )


# Every run has one skill-bearing caster. Its companion is a real, attacking
# caster with no skill, so an unlabelled automatic trigger cannot come from it.
AUTO_EVENTS = {
    ("dusk", 1): "dusk_s1_hit",
    ("blaze2", 1): "ring_attached",
    ("veen", 1): "active_buff_spell",
    ("aphris", 1): "aphris_mapping",
    ("marcil", 2): "marcil_familiar",
    ("ifrit", 2): "attack_hit",
    ("amgoat", 2): "replacement",
    ("cerber", 1): "register_attack_replacement",
    ("logos", 1): "logos_auto_skill_start",
    ("gdglow", 2): "gg_auto_skill_start",
    ("sbell2", 2): "automatic_trigger",
    ("nightm", 2): "rupture_apply",
}


# A successful input and subsequent normals alone do not prove a manual effect.
# Flagged entries share an event name with basic attacks.
MANUAL_EFFECTS = {
    ("dusk", 2): ("dusk_s2_hit", False),
    ("dusk", 3): ("dusk_s3_hit", False),
    ("blaze2", 2): ("field_projectile_hit", False),
    ("blaze2", 3): ("skill_projectile_hit", False),
    ("veen", 2): ("projectile_hit", True),
    ("veen", 3): ("projectile_hit", True),
    ("qanik", 2): ("link_arts", False),
    ("necras", 1): ("servant_blast", False),
    ("necras", 2): ("tether_hit", False),
    ("necras", 3): ("necras_s3_hit", False),
    **{("billro", n): ("area_target_hit", False) for n in (1, 2, 3)},
    ("cerber", 2): ("impact", True),
    ("cerber", 3): ("impact", True),
    ("heyak", 2): ("impact", True),
    ("heyak", 3): ("tornado_hit", False),
    ("nightm", 1): ("heal_projectile_hit", False),
    ("pasngr", 2): ("chain_impact", True),
    ("pasngr", 3): ("storm_hit", False),
    ("hamoni", 1): ("projectile_hit", True),
    ("hamoni", 2): ("water_damage", False),
}


def manual_evidence(uid, slot, events, pressed):
    effect = MANUAL_EFFECTS.get((uid.split("_")[-1], slot))
    if not effect or pressed is None:
        return None
    kind, flagged = effect
    resummon = None
    for e in events:
        if kind == "servant_blast" and e["kind"] == "servant_summon_attempt" and e.get("operator_id") == uid:
            resummon = e["frame"] if e.get("source") == "s1" else None
        if kind == "servant_blast" and e["frame"] != resummon:
            continue
        if e["frame"] < pressed or e["kind"] != kind or e.get("operator_id", e.get("source")) != uid:
            continue
        if flagged and not e.get("skill_attack"):
            continue
        if kind != "heal_projectile_hit" and e.get("damage_q32", 0) <= 0:
            continue
        return dict(frame=e["frame"], kind=kind, target=e.get("target"))
    return None


def automatic_evidence(uid, slot, events):
    expected = AUTO_EVENTS.get((uid.split("_")[-1], slot))
    if not expected:
        return None
    for e in events:
        if e["kind"] == expected and e.get("operator_id", uid) == uid:
            return dict(frame=e["frame"], kind=expected)
    return None


def build(job, tables):
    uid = job["operator_id"]
    short = uid.split("_")[-1]
    skill = job["skill"]
    card = resolve_caster_loadout(tables, uid, skill, job["module"])
    trigger = (card.get("skill_row") or {}).get("skillType")
    primary, companion = (7, 11, "DOWN"), (6, 7, "RIGHT")
    stage, end = STAGE, 2340
    if trigger == "AUTO" and card["skill_row"]["spData"]["spCost"] >= 60:
        # A short exposed deployment ends before a 60–70 s automatic activation.
        primary, companion = (3, 2, "UP"), (7, 11, "DOWN")
        end = 2901
        if job["mode"] == "solo" and short == "gdglow":
            stage, primary = "main_00-04", (5, 6, "DOWN")
    if short == "aphris" and skill == 1:
        # H12 is lethal before the first auto-cast without BLA-Y. Test a real
        # retained station, including the period after its normal lifetime.
        primary = (2, 3, "UP")
    group = [(short, skill, trigger == "MANUAL", primary, job["module"])]
    if job["mode"] == "team":
        group.append(("gallus" if short == "durin" else "durin", None, False, companion, None))
    q = stage_request(group, end, stage)
    # In a probe, null selects the actual unequipped state, even if the benchmark
    # supplies a module as the default in stage_request.
    q["squad"][0]["module"] = job["module"]
    if short == "aphris":
        # A straight cast alone would fail to check hand, tile and redirect logic.
        if skill == 3:
            rule = next(a for a in q["actions"] if a["kind"] == "skill")["when"]
            rule.update(delay=1)
            rule["all"].append(dict(type="dp", value=7))
            gate = dict(deepcopy(rule), delay=4)
        else:
            gate = dict(start=1, delay=1, all=[dict(type="deployed", actor=uid), dict(type="dp", value=7)])
        if skill == 1:
            gate["all"].append(dict(type="deployed_frames", actor=uid, value=360))
        q["actions"].append(
            dict(
                frame=55,
                kind="relay_deploy",
                operator_id=uid,
                relay="probe",
                row=3 if skill == 1 else 5,
                col=3 if skill == 1 else 11,
                direction="RIGHT" if skill == 1 else "LEFT",
                when=gate,
            )
        )
    return q, trigger


def attempt(job, *, debug=False, alternate=False):
    uid = job["operator_id"]
    version = "V080" if uid.endswith("_morphs") else "V079"
    result = dict(**job, version=version)
    try:
        t = load_tables(version)
        q, trigger = build(job, t)
        if alternate == "auto":
            # The owner can die, or the stage can end before a long auto skill.
            # Keep both skill and loadout, retry the two deployments on a quieter map.
            q["stage_id"] = "main_00-04"
            for a, (row, col, direction) in zip(q["actions"], ((5, 6, "DOWN"), (3, 5, "RIGHT")), strict=True):
                a.update(row=row, col=col, direction=direction)
                a["when"]["all"][0].update(row=row, col=col)
        elif alternate == "turn":
            q["actions"][1]["direction"] = "DOWN"
        elif alternate:
            a = q["actions"][1]
            a.update(row=4, col=2, direction="UP")
            a["when"]["all"][0].update(row=4, col=2)
        result.update(request=q, trigger=trigger)
        load_document(q)
        r = run_caster_stage(t, q)
        ev = r["events"]
        through = r["through_frame"]
        decisions = r.get("axis_decisions", [])
        actual = resolved_actions(q["actions"], decisions, through)
        receipts = NativeMap._receipts(actual, ev, through)
        scope = combat_scope(t, q, r)
        actor = next(p for p in scope["operators"] if p["operator_id"] == uid)
        counters = Counter(e["kind"] for e in ev)
        result.update(
            through=through,
            stop=r["stop"],
            decisions=decisions,
            receipts=receipts,
            hits=actor["positive_hits"],
            actors=scope["operators"],
            events_by_kind=counters,
            owner_defeated=next(
                (e["frame"] for e in ev if e["kind"] == "operator_defeated" and e.get("operator_id") == uid),
                None,
            ),
        )
        if debug:
            result["events"] = ev
        last_hit = actor.get("last_hit_frame")
        result["last_hit_frame"] = last_hit
        misses = []
        if trigger == "AUTO":
            result["automatic"] = automatic_evidence(uid, job["skill"], ev)
            if not result["automatic"]:
                misses.append("自动技能未确认")
        if trigger == "MANUAL":
            pressed = next(
                (a["frame"] for _, a in actual if a["kind"] == "skill" and a["operator_id"] == uid), None
            )
            result.update(
                pressed=pressed,
                hit_from_press=pressed is not None and last_hit is not None and last_hit >= pressed,
            )
            if (uid.split("_")[-1], job["skill"]) in MANUAL_EFFECTS:
                result["manual_effect"] = manual_evidence(uid, job["skill"], ev, pressed)
                if not result["manual_effect"]:
                    misses.append("未确认手动技能效果")
        if uid.endswith("_aphris"):
            if not counters.get("relay_deploy"):
                misses.append("中继未落地")
            if job["skill"] == 1 and not counters.get("relay_sustained"):
                misses.append("常驻没有保留先前中继")
        for i, a in enumerate(q["actions"]):
            if receipts.get(i) != "已执行":
                misses.append(f"{a['kind']} {a['operator_id']} {receipts.get(i, '未触发')}")
        if not actor["positive_hits"]:
            misses.append("无有效命中")
        if r.get("support_only_allies"):
            misses.append("存在仅参与站位的队友")
        if job["mode"] == "team" and not all(p["positive_hits"] for p in scope["operators"]):
            misses.append("全员命中未确认")
        result.update(issues=misses, ok=not misses)
    except Exception as exc:
        result.update(issues=[type(exc).__name__ + " " + str(exc)], ok=False)
    return result


def probe(job, *, debug=False):
    first = attempt(job, debug=debug)
    # Preserve the failed attempt. Change the firing line only when the
    # missing observation has a specific explanation in the original replay.
    if first["issues"] == ["全员命中未确认"]:
        alternative = "move"
    elif (
        first["issues"] == ["自动技能未确认"]
        and job["mode"] == "team"
        and first["request"]["stage_id"] == STAGE
        and [a["kind"] for a in first["request"]["actions"]] == ["deploy", "deploy"]
        and (first["owner_defeated"] is not None or first["stop"] == "stage_defeat")
    ):
        alternative = "auto"
    else:
        return first
    second = attempt(job, debug=debug, alternate=alternative)
    if alternative == "move" and second["issues"] == ["全员命中未确认"]:
        third = attempt(job, debug=debug, alternate="turn")
        third["earlier_attempts"] = [first, second]
        return third
    second["earlier_attempts"] = [first]
    return second


def summary(rows):
    totals = {}
    for mode in ("solo", "team"):
        group = [r for r in rows if r["mode"] == mode]
        passed = [r for r in group if r["ok"]]
        if not group:
            continue
        totals[mode] = dict(
            configurations=len(group),
            passed=len(passed),
            operators=len({r["operator_id"] for r in passed}),
            skills=len({(r["operator_id"], r["skill"]) for r in passed}),
            triggers=Counter(r["trigger"] or "no_skill" for r in passed),
            after_move=sum(bool(r.get("earlier_attempts")) for r in passed),
            failures_on_supported=sum(not r["ok"] and r["status"] in (mode, "team") for r in group),
            stages=Counter(r["request"]["stage_id"] for r in passed),
        )
    return totals


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--operator", action="append", default=[])
    p.add_argument("--mode", choices=["solo", "team", "both"], default="both")
    p.add_argument("--unmodded", action="store_true", help="每个技能仅取无模组配置，和满配基准分开核验")
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    todo = list(
        jobs(("team", "solo") if args.mode == "both" else (args.mode,), args.operator, unmodded=args.unmodded)
    )
    if not todo or args.workers < 1:
        p.error("请提供装载目录内的干员与正整数进程数")
    if args.workers == 1:
        rows = list(map(probe, todo))
    else:
        with ProcessPoolExecutor(args.workers) as pool:
            rows = list(pool.map(probe, todo))
    data = dict(format="arkskill.axis-probe.v1", summary=summary(rows), runs=rows)
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
    args.output.write_bytes(gzip.compress(raw, mtime=0) if args.output.suffix == ".gz" else raw)
    print(json.dumps(data["summary"], ensure_ascii=False))
    if any(group["failures_on_supported"] for group in data["summary"].values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
