"""按敌人实例并排核对跨档或联动操作的实际事件。"""
import argparse
from collections import Counter
from copy import deepcopy
from itertools import combinations
import json
from pathlib import Path
import sys
from contract_reasoning import backplan, forecast, verify_forecast


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def tier_requests(low, high):
    field = "recal_rune_ids"
    if not all(isinstance(r.get(field), list) for r in (low, high)):
        raise ValueError("当前可执行的跨档入口使用 recal_rune_ids。历史合约核分记录不能直接作为战斗请求")
    differences = {k for k in low.keys() | high.keys() if low.get(k) != high.get(k) or (k in low) != (k in high)}
    if differences != {field} or set(low[field]) == set(high[field]):
        raise ValueError(f"跨档只改变实际选取的词条。两份请求的差异字段为 {sorted(differences)}")
    return {"low": low, "high": high}


def combo_requests(plan):
    """Expand both decisions without changing the declared ordering of simultaneous inputs."""
    groups = ["setup", "followup"]
    if any(a.get("choice") == "bridge" for a in plan["actions"]):
        groups.insert(1, "bridge")
    branches = {"original": ()}
    for size in range(1, len(groups) + 1):
        for subset in combinations(groups, size):
            label = "_".join(subset)
            if size == len(groups):
                label = "both" if size == 2 else "all_three"
            branches[label] = subset
    actions = {label: [] for label in branches}
    changed = set()
    for row in plan["actions"]:
        choice = row.get("choice")
        if choice is None:
            for timeline in actions.values():
                timeline.append(row)
            continue
        if choice not in groups or set(row) != {"choice", "original", "alternative"}:
            raise ValueError("联动片段需要 choice、original、alternative，choice 取 setup、可选 bridge 或 followup")
        if not all(isinstance(row[k], list) for k in ("original", "alternative")):
            raise ValueError("联动片段的两种操作都应是列表，允许空列表")
        if row["original"] != row["alternative"]:
            changed.add(choice)
        for label, active in branches.items():
            actions[label].extend(row["alternative" if choice in active else "original"])
    if changed != set(groups):
        raise ValueError("每个联动片段组都需要至少一处实际变化")
    for timeline in actions.values():
        if any(not isinstance(a, dict) or type(a.get("frame")) is not int or a["frame"] < 0 for a in timeline):
            raise ValueError("展开后的每个操作需要非负整数帧")
        timeline.sort(key=lambda a: a["frame"])
    return {label: dict(plan, actions=timeline) for label, timeline in actions.items()}


def run_cases(requests, enemy):
    if not Path("arkengine/caster_stage.py").is_file():
        raise ValueError("运行战斗时请在仿真器仓库根目录启动")
    sys.path.insert(0, str(Path.cwd()))
    from arkengine.caster_stage import run_caster_stage
    from arkengine.opening_scene import PinnedTables
    from arkengine.recal_scene import STAGE_ID

    tables = PinnedTables()
    reports = {}
    for label, original in requests.items():
        request = deepcopy(original)
        if request.get("clock", {}).get("fragment_start_frame", 0) != 0:
            raise ValueError("整局对照从原图 F0 起算")
        if request.get("stage_id") == STAGE_ID:
            request["trace_enemy_ids"] = [enemy]
        tables.begin_scene()
        report = run_caster_stage(tables, request)
        if not isinstance(report.get("events"), list) or "through_frame" not in report:
            raise ValueError(f"{label} 未产生逐帧战斗回放，{report.get('combat_unresolved') or report.get('status') or '检查该图及编队执行入口'}")
        if "recal_rune_ids" in request and (set(report.get("rune_ids", ())) != set(request["recal_rune_ids"])
                                            or type(report.get("score")) is not int):
            raise ValueError(f"{label} 回放未确认所选词条及得分")
        reports[label] = report
    return reports


def involvement(event, enemy):
    if event.get("source") == enemy:
        return "source"
    if event.get("receiver") == enemy:
        return "receiver"
    if event.get("target") == enemy:
        if event.get("receiver") is not None:
            return "primary_target"  # The splash packet can belong to another receiver.
        return "target"
    if isinstance(event.get("targets"), (list, tuple)) and enemy in event["targets"]:
        return "targets"
    if enemy in (event.get("instance_id"), event.get("instance"), event.get("id")):
        return "instance"
    return None


def timeline(report, enemy):
    events = list(report["events"])
    # Some ordinary-stage runners only expose exits in the top-level settlement list.
    escaped = {e.get("target") for e in events if e.get("kind") == "enemy_escaped"}
    for exit_event in report.get("escapes", ()):
        key = exit_event.get("instance", exit_event.get("id"))
        if key == enemy and key not in escaped:
            events.append(dict(exit_event, kind="enemy_escaped", target=key))
    counts = Counter()
    entries = {}
    for index, event in enumerate(events):
        role = involvement(event, enemy)
        if not role or type(event.get("frame")) is not int:
            continue
        kind = event["kind"]
        actor = None if role == "source" else event.get("operator_id") or event.get("source")
        if not isinstance(actor, (str, int)):
            actor = None
        # A changed hostile target is visible in the row. Cell revisits are matched separately.
        anchor = tuple(event.get("cell") or ()) if kind == "enemy_cell" else event.get("rule") if kind == "rule_applied" else None
        identity = (kind, role, actor, anchor)
        counts[identity] += 1
        key = (*identity, counts[identity])
        details = {k: v for k, v in event.items() if k not in ("kind", "logic_time", "logic_timecode")}
        entries[key] = dict(details, event_index=index)
    return entries


def describe(report, enemy, entries):
    rejected = [e for e in report["events"] if e["kind"].endswith("_rejected")]
    receipts = [e for e in report["events"] if e["kind"] in ("deploy", "withdraw", "skill_pressed", "skill_button",
                "chant_start", "chant_stop") and not e.get("reason")]
    cleared = report.get("stop") == "stage_victory_projected" and not report.get("combat_unresolved")
    return dict(stage=report.get("stage_id") or report.get("stage"), score=report.get("score"),
                runes=report.get("rune_ids"), battle_seed=report.get("battle_random_seed"),
                map_seed=report.get("map_random_seed"), through_frame=report["through_frame"],
                stop=report.get("stop") or report.get("status"), life=report.get("remaining_life"),
                kills=report.get("kills"), combat_unresolved=report.get("combat_unresolved"),
                cleared_score=report.get("score") if cleared else None,
                observed=bool(entries), cell_trace=enemy in report.get("traced_enemy_ids", ()),
                action_receipts=[{k: e[k] for k in ("frame", "kind", "operator_id", "skill", "paid", "dp", "outcome") if k in e}
                                 for e in receipts],
                rejected_inputs=[{k: e[k] for k in ("frame", "kind", "operator_id", "reason", "cost", "dp", "sp") if k in e}
                                 for e in rejected])


def comparison(reports, enemy, start=0, end=None, kinds=()):
    if start < 0 or (end is not None and end < start):
        raise ValueError("显示帧窗需要满足 0 ≤ start ≤ end")
    for label, r in reports.items():
        if not isinstance(r, dict) or not isinstance(r.get("events"), list) or type(r.get("through_frame")) is not int:
            raise ValueError(f"{label} 需要单局战斗回放")
    lists = {name: timeline(r, enemy) for name, r in reports.items()}
    runs = {name: describe(r, enemy, lists[name]) for name, r in reports.items()}
    if len({r["stage"] for r in runs.values()}) != 1 or not next(iter(runs.values()))["stage"]:
        raise ValueError("请使用同一关卡的回放")
    for field in ("battle_seed", "map_seed"):
        if len({r[field] for r in runs.values() if r[field] is not None}) > 1:
            raise ValueError(f"回放的 {field} 不同")
    enemy_types = {row.get("enemy") for entries in lists.values() for key, row in entries.items()
                   if key[0] == "spawn" and row.get("enemy")}
    if len(enemy_types) > 1:
        raise ValueError(f"同一实例编号在这些回放中对应不同敌人 {sorted(enemy_types)}")
    keys = dict.fromkeys(key for entries in lists.values() for key in entries)
    rows = []
    for key in keys:
        kind, role, actor, anchor, occurrence = key
        if kinds and kind not in kinds:
            continue
        sides = {name: entries.get(key) for name, entries in lists.items()}
        if any(v and v["frame"] >= start and (end is None or v["frame"] <= end) for v in sides.values()):
            rows.append(dict(kind=kind, role=role, actor=actor, occurrence=occurrence, runs=sides))
    rows.sort(key=lambda row: min((v["frame"], v["event_index"]) for v in row["runs"].values() if v))
    return dict(enemy=enemy, window=[start, end], runs=runs, rows=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    for name, help_text in (("predict", "只跑低档，预判高档断点"), ("tier", "先预判，再运行高档核对"),
                            ("combo", "展开两手或三手，运行四组或八组"),
                            ("backplan", "按目标格、敌方事件和前摇倒推操作"), ("saved", "并排读取已有单局回放")):
        p = sub.add_parser(name, help=help_text)
        p.add_argument("files", type=Path, nargs=1 if name in ("combo", "backplan") else 2)
        p.add_argument("--enemy", required=True, help="关卡实例 ID，例如 w0-f1-a0-n0")
        p.add_argument("--start", type=int, default=0)
        p.add_argument("--end", type=int, help="显示帧窗，含端点，不截断仿真")
        p.add_argument("--kind", action="append", default=[], help="只显示指定事件，可重复")
        if name != "predict":
            p.add_argument("--goal", type=Path, required=name == "backplan", help="目标格、事件和动作至生效的帧数")
        p.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        goal_path = getattr(args, "goal", None)
        if args.output and args.output.resolve() in {p.resolve() for p in [*args.files, goal_path] if p}:
            raise ValueError("输出路径与输入文件重合")
        data = [load(p) for p in args.files]
        goal = load(goal_path) if goal_path else None
        prediction = None
        if args.mode == "backplan":
            reports = {"baseline": data[0]}
        elif args.mode == "saved":
            reports = dict(zip(("left", "right"), data))
        elif args.mode == "combo":
            reports = run_cases(combo_requests(data[0]), args.enemy)
        else:
            requests = tier_requests(*data)
            reports = run_cases({"low": requests["low"]}, args.enemy)
            prediction = forecast(*data, reports["low"], args.enemy)
            if args.mode == "tier":
                reports.update(run_cases({"high": requests["high"]}, args.enemy))
        result = comparison(reports, args.enemy, args.start, args.end, args.kind)
        result["mode"] = args.mode
        if prediction is not None:
            result["forecast"] = prediction
            if "high" in reports:
                result["verification"] = verify_forecast(prediction, reports["high"])
        if goal is not None:
            result["goals"] = {name: backplan(r, args.enemy, goal) for name, r in reports.items()}
            if args.mode == "combo":
                achieved = [g["achieved"] for g in result["goals"].values()]
                result["only_joint_met_goal"] = (None if None in achieved else achieved[-1] and not any(achieved[:-1]))
        payload = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)
        if args.output:
            args.output.write_text(payload + "\n", encoding="utf-8")
        else:
            print(payload)
    except (KeyError, OSError, TypeError, ValueError) as exc:
        parser.exit(2, f"逐敌对照失败：{exc}\n")


if __name__ == "__main__":
    main()
