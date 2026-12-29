"""从开发对照中检验，观察到某批杀了几只时切换方案有没有实际收益。"""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from tools.axis_compare import clean, compare, pair, read_report, settled
from tools.axis_experiment import BASE, FORMAT
from tools.axis_fork import input_boundary
from tools.axis_native import SHARED
from tools.eval_seeds import fingerprint, stream_key, write_json


def sample(left, right, frame, first_difference):
    """保持原来的位置，以便在任何剔除前冻结开发、检查两段的分界。"""
    if pair(left) != pair(right):
        raise ValueError("同组双种子没有对齐")
    p = dict(seeds=pair(left))
    if not settled(left) or not settled(right):
        return dict(p, status="unverified")
    if first_difference is not None and first_difference <= frame:
        return dict(p, status="different_prefix")
    p.update(original=clean(left), candidate=clean(right))
    if min(left["through_frame"], right["through_frame"]) <= frame:
        if (left["through_frame"] != right["through_frame"] or p["original"] != p["candidate"]):
            raise ValueError("行动分歧前已有不同结算，不能用于学习")
        return dict(p, status="ended")
    times = [{k: v for k, v in row["killed_at"].items() if v <= frame} for row in (left, right)]
    if times[0] != times[1]:
        raise ValueError("行动分歧前的击杀历史不相同，先复核回放")
    return dict(p, status="active", kills=frozenset(times[0]))


def _score(rows, rule, *, examples=False):
    totals, changed = Counter(), []
    required = set(rule["targets"]) if rule else set()
    for row in rows:
        status = row["status"]
        totals[status] += 1
        if status not in ("ended", "active"):
            continue
        a, b = row["original"], row["candidate"]
        switch = False
        if status == "active" and rule:
            above = len(required.intersection(row["kills"])) >= rule["threshold"]
            switch = above == rule["candidate_if_high"]
        totals["used"] += switch
        totals["baseline"] += a
        totals["candidate"] += b
        totals["either"] += a or b
        win = b if switch else a
        totals["policy"] += win
        if win != a:
            label = "rescued" if win else "harmed"
            totals[label] += 1
            if examples:
                changed.append(dict(seeds=row["seeds"], label=label))
    known = totals["active"] + totals["ended"]
    return dict(total=len(rows), known=known, active=totals["active"], ended=totals["ended"],
                unverified=totals["unverified"], different_prefix=totals["different_prefix"],
                baseline=totals["baseline"], candidate=totals["candidate"], switched=totals["used"],
                policy=totals["policy"], rescued=totals["rescued"], harmed=totals["harmed"],
                vs_better=totals["policy"]-max(totals["baseline"], totals["candidate"]),
                best_possible=totals["either"], changed=changed)


def fit(rows, groups, min_branch):
    """训练段只枚举指定组内的单阈值。基准为两条常选策略中较优者。"""
    if type(min_branch) is not int or min_branch <= 0 or not isinstance(groups, dict) or not groups:
        raise ValueError("请提供非空的实例组及正整数最少分支数")
    active = [x for x in rows if x["status"] == "active"]
    best, best_rank, tested = None, (0, 0, 0), 0
    for name, targets in sorted(groups.items()):
        if (not isinstance(name, str) or not name.strip() or not isinstance(targets, list) or not targets
                or not all(isinstance(k, str) and k for k in targets) or len(set(targets)) != len(targets)):
            raise ValueError("各组须列出不重复的敌人实例 ID")
        counts = Counter(len(row["kills"].intersection(targets)) for row in active)
        for threshold in sorted(counts)[1:]:
            high = sum(n for k, n in counts.items() if k >= threshold)
            if min(high, len(active)-high) < min_branch:
                continue
            for direction in (True, False):
                tested += 1
                rule = dict(group=name, targets=targets, threshold=threshold, candidate_if_high=direction)
                score = _score(rows, rule)
                rank = (score["vs_better"], -score["harmed"], -len(targets))
                if rank > best_rank:
                    best, best_rank = rule, rank
    return best, tested


def visible_counts(row, groups):
    """只输出决策前、同一盘面已读到的计数。输赢、种子和局号均不进特征。"""
    return {k:len(row["kills"].intersection(v)) for k,v in sorted(groups.items())}


def information_limit(rows, groups):
    """事后界限。只能看这些计数的任意二选一策略，对相同输入必须选同一边。"""
    cases = defaultdict(Counter)
    ended_wins = 0
    for row in rows:
        if row["status"] == "ended":
            ended_wins += row["original"]
        if row["status"] != "active":
            continue
        key = tuple(visible_counts(row, groups).values())
        c = cases[key]
        c["active"] += 1
        c["original"] += row["original"]
        c["candidate"] += row["candidate"]
        c["rescued"] += row["candidate"] and not row["original"]
        c["harmed"] += row["original"] and not row["candidate"]
    return dict(distinct=len(cases), largest=max((x["active"] for x in cases.values()), default=0),
                conflicts=sum(bool(x["rescued"] and x["harmed"]) for x in cases.values()),
                win_ceiling=ended_wins+sum(max(c["original"], c["candidate"]) for c in cases.values()))


def paired_examples(rows, groups, split):
    """仅导出可达且可比的两轴反事实标签。早结算和待核保留在原统计。"""
    for i, row in enumerate(rows):
        if row["status"] == "active":
            yield dict(part="train" if i < split else "check", pair=list(row["seeds"]),
                       features=visible_counts(row, groups), original=row["original"], candidate=row["candidate"],
                       delta=int(row["candidate"])-int(row["original"]))


def examine(samples, frame, groups, split, min_branch=10):
    if type(frame) is not int or frame < 0 or not 0 < split < len(samples):
        raise ValueError("观察帧须非负，开发和检查两段都应有样本")
    if len({stream_key(x["seeds"]) for x in samples}) != len(samples):
        raise ValueError("两段中存在重复随机流")
    train, check = samples[:split], samples[split:]
    rule, tested = fit(train, groups, min_branch)
    before, after = (_score(part, rule, examples=True) for part in (train, check))
    for rows, stats in ((train,before), (check,after)):
        stats["information_limit"] = information_limit(rows, groups)
    if rule is None:
        result = "开发段没有超过两条常选方案的合格阈值，保留原轴"
    elif after["vs_better"] <= 0:
        result = "后段未重现超出常选方案的收益，保留原轴"
    elif any(part["unverified"] or part["different_prefix"] for part in (before, after)):
        result = "仅在可核子集出现改善，须先补齐同前段的正式对照"
    elif min(after["switched"], after["active"]-after["switched"]) < min_branch:
        result = "后段有分支覆盖不足，暂不采纳"
    else:
        result = "值得作为开发候选，需写成现场操作并另取双随机新局复验"
    return dict(frame=frame, split=split, min_branch=min_branch, tested=tested, rule=rule,
                train=before, check=after, result=result)


def study_samples(study, name, frame):
    if (study.get("format") != FORMAT or study["purpose"] != "development"
            or name == BASE or name not in study["completed"]):
        raise ValueError("学习只允许使用开发报告中已补齐的候选，不能使用独立验收组")
    a, b = (study["batches"][k] for k in (BASE, name))
    if input_boundary(a["request"], b["request"]) <= frame:
        raise ValueError("观察帧须早于首次可能分歧。限同队、同场，不能先换队再看结果选轴")
    if a["stage_id"] not in SHARED and any(
            r.get("instance_history", {}).get("source") != "receiver" or not r["instance_history"]["complete"]
            for batch in (a, b) for r in batch["runs"]):
        raise ValueError("普通图学习需要逐帧执行器及完整的实例击杀证据")
    report = compare(a, b)
    if report["clean"]["unverified"] or report["pairs"] != len(study["pairs"]):
        raise ValueError("须先补齐同一批可核的开发整局")
    left, right = ({pair(row): row for row in batch["runs"]} for batch in (a, b))
    if set(left) != {tuple(p) for p in study["pairs"]}:
        raise ValueError("开发报告未对齐原定的种子池")
    times = {pair(x): (x["first_difference"] or {}).get("frame") for x in report["matched"]}
    return [sample(left[key], right[key], frame, times[key]) for key in map(tuple, study["pairs"])]


def render(result):
    lines = [f"F{result['frame']} 观察，开发段共比较 {result['tested']} 种条件。"]
    if result["rule"]:
        rule = result["rule"]
        op = "≥" if rule["candidate_if_high"] else "<"
        lines.append(f"开发段选出 {rule['group']} 击杀数 {op} {rule['threshold']} 时换候选，其余保持原轴。")
    for k, title in (("train", "开发段"), ("check", "后段检查")):
        row = result[k]
        lines.append(f"{title} {row['total']} 对，待核 {row['unverified']}，前段已分歧 {row['different_prefix']}，"
                     f"可比 {row['known']}（含观察前结束 {row['ended']}）。"
                     f"原轴、常选候选、按条件选择的净胜数分别为 {row['baseline']}、{row['candidate']}、{row['policy']}，"
                     f"切换 {row['switched']} 次，救回 {row['rescued']}，改坏 {row['harmed']}。")
        if limit := row.get("information_limit"):
            lines.append(f"可达 {row['active']} 对，共 {limit['distinct']} 种计数组合，"
                         f"其中 {limit['conflicts']} 种同时出现救回与改坏。按相同计数只能作相同选择计算，"
                         f"这一段事后最多净胜 {limit['win_ceiling']} 局（含此前已结算）。这不是模型成绩。")
    return "\n".join([*lines, result["result"] + "。这项开发回算不能替代完整复验。"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("study", type=Path)
    p.add_argument("--candidate", required=True)
    p.add_argument("--observe", type=int, required=True)
    p.add_argument("--groups", type=Path, help="组名到实例列表的 JSON，默认读实验观察点的 targets")
    p.add_argument("--split", type=int, help="前多少对作训练，默认一半。另一段只检查一次")
    p.add_argument("--min-branch", type=int, default=10)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--examples", type=Path, help="另存配对开发样本 JSON，features 只含观察前的击杀计数")
    args = p.parse_args()
    try:
        if args.output.exists() or args.output.suffix.lower() != ".json":
            raise ValueError("请另选新 .json 输出")
        if args.examples and (args.examples.exists() or args.examples.suffix.lower() != ".json"
                              or args.examples.resolve()==args.output.resolve()):
            raise ValueError("配对样本需要不同的未使用 .json 输出路径")
        study = read_report(args.study)
        groups = (json.loads(args.groups.read_bytes()) if args.groups else
                  {g["name"]: g["targets"] for g in study["milestones"] if "targets" in g})
        data = study_samples(study, args.candidate, args.observe)
        split = len(data)//2 if args.split is None else args.split
        result = examine(data, args.observe, groups, split, args.min_branch)
        result.update(candidate=args.candidate, study_sha256=fingerprint(study), groups_sha256=fingerprint(groups))
        if args.examples:
            write_json(args.examples, dict(frame=args.observe, split=split, groups=groups, candidate=args.candidate,
                                          study_sha256=result["study_sha256"],
                                          rows=list(paired_examples(data,groups,split))))
        write_json(args.output, result)
        print(render(result))
    except (ValueError, KeyError, EOFError, OSError, TypeError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
