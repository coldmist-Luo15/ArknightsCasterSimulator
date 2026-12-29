"""同关同约、同一批双种子的整局对照。可直接读取调轴面板的两份 JSON。"""
import argparse
import gzip
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import fmean

from arkengine.action_timeline import resolved_actions
from tools.axis_document import write_json
from tools.axis_fork import boundary
from tools.eval_seeds import fingerprint, stream_key
from tools.seed_simulation import missing_stage_rules

LABELS = {"rescued": "救回", "harmed": "改坏", "both_win": "同胜", "both_loss": "同败",
          "unverified": "待核或异常"}
SEEDS = ("battle_random_seed", "map_random_seed")


def read_report(path):
    """支持随研究记录保存的压缩 JSON，与原始 JSON 使用同一套校验。"""
    if path.suffix.lower() == ".gz":
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            return json.load(stream)
    return json.loads(path.read_bytes())


def pair(row):
    key = tuple(row.get(k) for k in SEEDS)
    if not all(type(n) is int for n in key):
        raise ValueError("每局须同时保留战斗与地图种子")
    return key


def environment(request):
    """编队和操作可以调整。关卡、合约、禁用名单、模型、时钟等均须一致。"""
    result = {k: v for k, v in request.items() if k not in
              (*SEEDS, "actions", "squad", "trace_enemy_ids")}
    if "eyja_deployment_seed" in result:
        result["eyja_deployment_seed"] = "linked"
    for field in ("crisis_rune_ids", "contract_ids", "rune_ids", "recal_rune_ids", "excluded_operator_ids"):
        if isinstance(result.get(field), list):
            result[field] = sorted(result[field])
    return result


def index_runs(report):
    if (not isinstance(report, dict) or report.get("format") != "arkskill.batch.v1"
            or not isinstance(report.get("request"), dict)):
        raise ValueError("请使用面板完整批跑 JSON，含原始请求和逐局记录")
    if report.get("request_sha256") and fingerprint(report["request"]) != report["request_sha256"]:
        raise ValueError("报告中的请求已被修改")
    rows = report["runs"]
    if (not isinstance(rows, list) or not rows or report["request"].get("end_frame") is not None
            or report.get("early_stopped") or report.get("pruned_count")
            or len(rows) != report.get("total_target_seeds", len(rows))):
        raise ValueError("空报告、截帧、剪枝或中途停止的批次不能作整局对照")
    result, streams = {}, set()
    required = {i for i, a in enumerate(report["request"]["actions"]) if "when" in a}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("报告缺少逐局数据")
        key = pair(row)
        stream = stream_key(key)
        if stream in streams:
            raise ValueError(f"种子对重复 {key}")
        streams.add(stream)
        if row.get("stage_id", report["stage_id"]) != report["stage_id"] or row.get("pruned"):
            raise ValueError("含其他关卡或剪枝记录")
        if row.get("outcome") in ("win", "loss"):
            if (type(row.get("through_frame")) is not int or row["through_frame"] < 0
                    or not isinstance(row.get("leaks"), list) or not isinstance(row.get("rejected"), list)
                    or row.get("stop") in ("end_frame", "pruned")):
                raise ValueError("缺失整局终点、漏怪或输入记录")
            decisions = [d["index"] for d in row.get("axis_decisions", [])]
            if set(decisions) != required or len(decisions) != len(required):
                raise ValueError("条件回执与请求不匹配")
        q = report["request"]
        selected = any(q.get(k) for k in ("crisis_rune_ids", "contract_ids", "rune_ids"))
        missing = missing_stage_rules(report["stage_id"], row.get("applied_rules", ()), selected)
        result[key] = dict(row, missing_rules=missing) if missing else row
    if report["stage_id"] != report["request"]["stage_id"]:
        raise ValueError("请求与报告的关卡不一致")
    if "pairs" in report:
        for p in report["pairs"]:
            stream_key(p)
        if len(rows) != len(report["pairs"]) or set(result) != {tuple(p) for p in report["pairs"]}:
            raise ValueError("实际记录与原抽样表不符")
        # 多进程或外部保存的 runs 顺序可能与抽样顺序不同。复盘的第 N 局按原表编号。
        return {tuple(p): result[tuple(p)] for p in report["pairs"]}
    return result


def missing_receipts(row):
    counts=row.get("receipt_counts",{})
    return bool(counts.get("未确认") or any(
        d.get("receipt")=="未确认" or
        ("receipt" in d and not d["receipt"] and d.get("frame") is not None
         and row.get("through_frame") is not None and d["frame"] <= row["through_frame"])
        for d in row.get("axis_decisions",())))


def complete_context(row):
    """整局输入、规则和回执完整。只有 settled 才会再核实每位成员的出手。"""
    return (row.get("outcome") in ("win", "loss")
            and not row.get("pruned") and not row.get("combat_unresolved") and not row.get("support_only")
            and not row.get("missing_rules") and not missing_receipts(row)
            and not row.get("scenario_inputs")
            and not missing_stage_rules(row.get("stage_id"), row.get("applied_rules", ()), row.get("score"))
            and "base_receiver_and_route_without_special_enemy_actions" not in row.get("applied_rules", ()))


def settled(row):
    return row.get("scope_status") == "observed" and not row.get("unconfirmed") and complete_context(row)


def clean(row):
    return bool(settled(row) and row["outcome"] == "win" and not row.get("leaks") and not row.get("rejected"))


def review_counts(rows):
    """关卡胜负仍保留原始统计。待核局和运行异常都不能计作可核通过。"""
    passed = pending = errors = defended = 0
    for r in rows:
        if r.get("outcome") == "error":
            errors += 1
        elif not settled(r):
            pending += 1
        elif r["outcome"] == "win":
            passed += 1
            if not r.get("leaks") and not r.get("rejected"):
                defended += 1
    return dict(passed=passed, clean=defended, pending=pending, errors=errors)


def pending_reason(row):
    issues = [str(x) for k in ("unconfirmed", "support_only", "missing_rules", "scenario_inputs")
              for x in (row.get(k) or [])]
    if missing_receipts(row):
        issues.append("有已到帧输入缺少明确回执")
    if "base_receiver_and_route_without_special_enemy_actions" in row.get("applied_rules", ()):
        records = row.get("fallback_enemies", ())
        reason = "特殊敌人仅按基础受击和路线推进"
        if records:
            first = records[0]
            reason += (f"，首处 F{first['frame']} {first.get('name') or first.get('enemy') or ''}"
                       f" {first['target']}，共 {len(records)} 条记录")
        issues.append(reason)
    clock = row.get("scope_clock", {})
    start, native = clock.get("fragment_start_frame"), clock.get("native_fragment_start_frame")
    if start != native and native is not None:
        issues.append(f"首片段设为 F{start}，原图 F{native}" if start is not None else f"缺首片段时钟，原图 F{native}")
    if "spawn_schedule" in clock and clock["spawn_schedule"] is None:
        issues.append("缺出怪时钟记录")
    elif clock.get("spawn_schedule") not in (None, "native_wave"):
        issues.append("非原生出怪时钟")
    if row.get("combat_unresolved") or row.get("prefix_issue"):
        issues.append(str(row.get("combat_unresolved") or row.get("prefix_issue")))
    return "、".join(issues) or row.get("reason") or "请核对机制范围与操作回执"


def _flip(left, right):
    if left is None or right is None:
        return "unverified"
    if left:
        return "both_win" if right else "harmed"
    return "rescued" if right else "both_loss"


def _counts(labels):
    counts = Counter(labels)
    return {k: counts[k] for k in LABELS}


def _first_leak(row):
    return (row.get("first_leak") or {}).get("instance")


def _individual(rows, name):
    verified = [r for r in rows if settled(r)]
    values = [r.get("gates", {}).get(name, {}).get("met") for r in verified]
    return dict(met=values.count(True), known=len(values)-values.count(None))


def _first_change(left, right, a, b):
    """同帧保持输入顺序，先按局展开条件动作。只描述输入差别，不推断因果。"""
    if left["squad"] != right["squad"]:
        return {"kind": "squad", "frame": 0}
    if a.get("through_frame") is None or b.get("through_frame") is None:
        return None
    end = min(a["through_frame"], b["through_frame"])
    inputs = []
    for request, row in ((left, a), (right, b)):
        actions = resolved_actions(request["actions"], row.get("axis_decisions", []), end)
        inputs.append([dict(x, kind=x.get("kind", "deploy")) for _, x in actions])
    for i in range(max(map(len, inputs))):
        x, y = [s[i] if i < len(s) else None for s in inputs]
        if x != y:
            f = min(v["frame"] for v in (x, y) if v)
            return {"kind": "input", "frame": f, "baseline": x, "candidate": y}
    return None


def review_cases(matched, left, right, gates, limit):
    """给复盘选有区分力的样本。先查缺证和代价，每类取原池中的第一对，不按残血挑最好局。"""
    tasks = []
    protected = {g["name"] for g in gates if g.get("protect")}

    def add(key, question, rows):
        rows = list(rows)
        if not rows:
            return
        example = rows[0]
        seeds = pair(example)
        tasks.append(dict(case=key, question=question, count=len(rows), sample=list(seeds),
                          first_difference=(example["first_difference"] or {}).get("frame"),
                          first_leaks=example["first_leaks"], changed_gates=example["changed_gates"]))

    def pending(x):
        return x["label"] == "unverified" or any(
            r.get("prefix_issue") or any(r.get("gates", {}).get(g["name"], {}).get("met") is None for g in gates)
            for r in (left[pair(x)], right[pair(x)]))

    add("scope", "先核对待核原因、输入证据和机制范围", filter(pending, matched))
    known = [x for x in matched if x["label"] != "unverified"]
    add("harmed", "原本能净胜，哪一手开始失守", (x for x in known if x["label"] == "harmed"))
    add("lost_pass", "原先带漏通关，哪一手改变了剩余防线",
        (x for x in known if x["stage_result"] == "harmed" and x["label"] != "harmed"))
    add("protected", "旧任务被破坏，原操作还在保护谁",
        (x for x in known if any(x["changed_gates"].get(k) == "harmed" for k in protected)))
    if limit and limit["earlier_losses"]:
        peak = limit["earlier_first_leaks"][0]["instance"]
        add("early", f"改动前已结束，回查 F{limit['before']} 前最常见的首漏",
            (x for x in known if x["label"] == "both_loss" and x["first_leaks"][0] == peak
             and left[pair(x)]["through_frame"] < limit["before"]))
    add("refused", "新增的拒绝发生在原操作还是补救手",
        (x for x in known if right[pair(x)]["rejected"] and not left[pair(x)]["rejected"]))
    add("rescued", "净胜救回，核实关键动作和下一手", (x for x in known if x["label"] == "rescued"))
    add("transfer", "任务改善后仍首漏，下一批缺少谁接手",
        (x for x in known if "rescued" in x["changed_gates"].values() and x["first_leaks"][1]
         and x["label"] in ("both_loss", "harmed")))
    add("late", "同一目标晚漏却多剩血，查输出窗口和转火",
        (x for x in known if x.get("frame_delta", 0) > 0 and x.get("hp_delta", 0) > 0))
    add("stuck", "已改动操作却仍漏同一目标，查技能生效和末次实扣",
        (x for x in known if x["first_difference"] and x.get("same_leak") and x["label"] == "both_loss"))
    return tasks


def compare(baseline, candidate):
    left, right = index_runs(baseline), index_runs(candidate)
    q, r = baseline["request"], candidate["request"]
    if environment(q) != environment(r):
        raise ValueError("两轴关卡、合约、禁用、版本或其他环境条件不同，请分组比较")
    for field in ("simulator", "engine_revision", "map_sha256", "milestones"):
        if baseline.get(field) != candidate.get(field):
            raise ValueError(f"报告的 {field} 不一致")
    if left.keys() != right.keys():
        raise ValueError(f"种子表未对齐，原轴独有 {len(left.keys()-right.keys())}，候选独有 {len(right.keys()-left.keys())}")
    matched, leaks, changes = [], defaultdict(list), defaultdict(list)
    milestones = baseline.get("milestones", [])
    stats = {g["name"]: [] for g in milestones}
    for key, a in left.items():
        b = right[key]
        if a.get("model_version") and b.get("model_version") and a["model_version"] != b["model_version"]:
            raise ValueError("同一种子对的模型版本不同")
        valid = settled(a) and settled(b)
        result = _flip(clean(a), clean(b)) if valid else "unverified"
        game = _flip(a["outcome"] == "win", b["outcome"] == "win") if valid else "unverified"
        change = _first_change(q, r, a, b) if valid else None
        record = dict(zip(SEEDS, key), label=result, stage_result=game, first_difference=change,
                      first_leaks=[_first_leak(a), _first_leak(b)], changed_gates={})
        if valid:
            changes[change["frame"] if change else None].append(result)
            x, y = a.get("first_leak"), b.get("first_leak")
            if (x and y and x.get("instance") and (x["instance"], x.get("enemy")) == (y["instance"], y.get("enemy"))
                    and x.get("hp") is not None and y.get("hp") is not None and
                    x.get("max_hp") and x["max_hp"] == y.get("max_hp")):
                dh, df = y["hp"]-x["hp"], y["frame"]-x["frame"]
                record.update(same_leak=x["instance"], hp_delta=dh, frame_delta=df)
                leaks[x["instance"]].append((dh, df))
        for name, labels in stats.items():
            values = [z.get("gates", {}).get(name, {}).get("met") if valid else None for z in (a, b)]
            label = _flip(*values)
            labels.append(label)
            if label in ("rescued", "harmed"):
                record["changed_gates"][name] = label
        matched.append(record)
    gate_stats = []
    for gate, (name, labels) in zip(milestones, stats.items(), strict=True):
        counts = _counts(labels)
        # 只数在同一局中刚救回这项任务、随后仍然失守的候选。首漏可以转向另一条路。
        failed = Counter(x["first_leaks"][1] for x, y in zip(matched, labels)
                         if y == "rescued" and x["label"] in ("both_loss", "harmed") and x["first_leaks"][1])
        gate_stats.append(dict(name=name, **counts, net=counts["rescued"]-counts["harmed"],
                               individual=[_individual(s.values(), name) for s in (left, right)],
                               first_leaks_after_gain=[dict(instance=k, n=v) for k, v in failed.most_common(5)],
                               rescued_but_harmed=sum(y == "rescued" and x["label"] == "harmed"
                                                      for x, y in zip(matched, labels))))
        if "targets" in gate and "by" in gate and counts["harmed"]:
            later = 0
            for record, label in zip(matched, labels):
                if label != "harmed":
                    continue
                killed = right[pair(record)].get("killed_at", {})
                times = sorted(killed[k] for k in gate["targets"] if k in killed)
                needed = gate.get("count", len(gate["targets"]))
                if len(times) >= needed and times[needed-1] > gate["by"]:
                    later += 1
            if later:
                gate_stats[-1]["completed_later"] = later
    counts = _counts(z["label"] for z in matched)
    net = counts["rescued"] - counts["harmed"]
    regressions = []
    for i, gate in enumerate(gate_stats):
        if gate["net"] <= 0:
            continue
        later = next((x["name"] for x in gate_stats[i+1:] if x["net"] < 0), None)
        if later or net < 0:
            overlap = sum(a == "rescued" and b == "harmed" for a, b in zip(
                stats[gate["name"]], stats[later] if later else [x["label"] for x in matched]))
            regressions.append(dict(improved=gate["name"], declined=later or "整局净胜",
                                    same_pair=overlap))
    opportunity = None
    f = boundary(q, r)
    if f and not counts["unverified"] and all(z.get("through_frame") is not None for z in left.values()):
        # 只给当前种子池一个乐观上限。提前结束的局不可能由更晚的输入救回。
        reachable = [z for z in left.values() if not clean(z) and z["through_frame"] >= f]
        lost = Counter((z.get("first_leak") or {}).get("instance") for z in left.values()
                       if not clean(z) and z["through_frame"] < f)
        opportunity = dict(before=f, reachable_losses=len(reachable), earlier_losses=sum(lost.values()),
                           clean_ceiling=sum(map(clean, left.values())) + len(reachable),
                           earlier_first_leaks=[dict(instance=k, n=n) for k, n in lost.most_common(5)])
    protected = [x["name"] for x, g in zip(gate_stats, milestones) if g.get("protect") and x["harmed"]]
    return dict(stage_id=baseline["stage_id"], pairs=len(left), clean=counts,
                version_recorded=bool(baseline.get("engine_revision")),
                stage=_counts(z["stage_result"] for z in matched), net=net,
                clean_rate_delta=net/len(left) if not counts["unverified"] else None,
                accepted_wins=[sum(clean(x) for x in rows.values()) for rows in (left, right)],
                gates=gate_stats, reversals=regressions, protected_losses=protected, opportunity=opportunity,
                review_cases=review_cases(matched, left, right, milestones, opportunity),
                same_leak=[dict(instance=k, n=len(v), mean_hp_delta=fmean(d for d, _ in v),
                                mean_frame_delta=fmean(f for _, f in v),
                                later_but_more_hp=sum(f > 0 and d > 0 for d, f in v))
                           for k, v in leaks.items()],
                by_change=[dict(frame=f, n=len(v), **_counts(v)) for f, v in changes.items()],
                matched=matched)


def render(report):
    rows = [f"同组 {report['pairs']} 对，净胜局数 {report['accepted_wins'][0]} → {report['accepted_wins'][1]}",
            " · ".join(f"{v} {report['clean'][k]}" for k, v in LABELS.items())]
    if stage := report.get("stage"):
        rows.append(f"关卡通关 {stage['both_win'] + stage['harmed']} → {stage['both_win'] + stage['rescued']}，"
                    f"通关转失败 {stage['harmed']}，失败转通关 {stage['rescued']}。")
    if not report.get("version_recorded"):
        rows.append("旧报告缺少引擎摘要，不能确认引擎代码一致。")
    if report["clean_rate_delta"] is None:
        rows.append("含待核或异常，保留总分母。先补证据，暂停优劣判断。")
    if (limit := report.get("opportunity")) and limit["earlier_losses"]:
        rows.append(f"- 有 {limit['earlier_losses']} 局在 F{limit['before']} 前已结束。"
                    f"只改此后操作最多救回 {limit['reachable_losses']} 局，"
                    f"本组净胜上限 {limit['clean_ceiling']}/{report['pairs']}。")
        top = limit["earlier_first_leaks"][0]
        if top["instance"]:
            rows.append(f"- 先回看更早首漏 {top['instance']}（{top['n']} 局），核实上一手控制和留技。")
    for g in report["gates"]:
        a, b = g["individual"]
        rates = [f"{v['met']}/{v['known']}" if v["known"] else "无可核记录" for v in (a, b)]
        rows.append(f"- {g['name']} 各自达标 {rates[0]} → {rates[1]}，"
                    f"同局救回 {g['rescued']}，改坏 {g['harmed']}，未核 {g['unverified']}")
        if g["first_leaks_after_gain"]:
            item = g["first_leaks_after_gain"][0]
            rows.append(f"  - 新达标的 {g['rescued']} 局中，{item['n']} 局仍首漏 {item['instance']}。")
        if g["rescued_but_harmed"]:
            rows.append(f"  - {g['rescued_but_harmed']} 局刚救回该任务，却将原先的净胜改坏。")
        if g.get("completed_later"):
            rows.append(f"  - 未守住原截止帧的 {g['harmed']} 局中，{g['completed_later']} 局随后完成击杀。")
    for x in report["reversals"]:
        rows.append(f"- {x['improved']} 改善，{x['declined']} 退步，二者重叠 {x['same_pair']} 局。"
                    "先回查费用、回转、选靶和承伤。")
    if report.get("protected_losses"):
        rows.append(f"- 先检查被破坏的前置任务「{report['protected_losses'][0]}」。"
                    "在同一对种子上确认原动作还承担哪些伤害、拖延或接弹任务。")
    for x in report["same_leak"]:
        rows.append(f"- 同一首漏 {x['instance']} × {x['n']}，平均帧差 {x['mean_frame_delta']:+.1f}，"
                    f"平均余血差 {x['mean_hp_delta']:+.1f}，晚漏但余血更多 {x['later_but_more_hp']} 对")
    for x in sorted(report["by_change"], key=lambda r: -(r["rescued"]+r["harmed"]))[:5]:
        label = f"首次分歧 F{x['frame']}" if x["frame"] is not None else "共同到达段无输入差异"
        rows.append(f"- {label} × {x['n']}，救回 {x['rescued']}，改坏 {x['harmed']}")
    for item in report.get("review_cases", [])[:3]:
        a, b = item["sample"]
        rows.append(f"- 复盘 {item['case']} · {item['question']}，共 {item['count']} 对，例 {a}/{b}。")
    return "\n".join(rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline", type=Path)
    p.add_argument("candidate", type=Path)
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    try:
        paths = (args.baseline, args.candidate)
        result = compare(*(read_report(x) for x in paths))
        if args.output:
            if args.output.exists() or args.output.suffix.lower() != ".json":
                raise ValueError("对照结果请另选新的 .json 文件")
            write_json(args.output, result)
        print(render(result))
    except (ValueError, OSError, EOFError, KeyError, TypeError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
