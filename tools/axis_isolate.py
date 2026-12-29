"""对同一对开发种子缩小一次交错晚按失守的复现条件。"""

from collections import Counter, defaultdict
from copy import deepcopy
from itertools import combinations, islice
from math import comb

from .axis_compare import clean, pair, settled
from .axis_experiment import BASE, load_study, run_study
from .axis_tolerance import order, postpone
from .eval_seeds import write_json


def incident(row):
    if not settled(row):
        return None
    if leak := row.get("first_leak"):
        return ("leak", leak["instance"])
    if row.get("rejected"):
        a = row["rejected"][0]
        return ("reject", a["index"], a["reason"])
    return None


def earlier_defeat(before, after):
    """对照同一人的第几次阵亡。先退场是观察，不据此推断致漏原因。"""
    original = defaultdict(list)
    for d in before.get("field", {}).get("departures", ()):
        if d["kind"] == "operator_defeated":
            original[d["actor"]].append(d["frame"])
    times = Counter()
    field = after.get("field", {})
    for d in sorted(field.get("departures", ()), key=lambda a: a["frame"]):
        if d["kind"] != "operator_defeated":
            continue
        actor = d["actor"]
        i = times[actor]
        times[actor] += 1
        start = original[actor][i] if len(original[actor]) > i else None
        if start is None or start > d["frame"]:
            return dict(
                actor=actor,
                name=field.get("names", {}).get(actor, actor),
                frame=d["frame"],
                before=start,
                occurrence=i + 1,
            )
    return None


def subsets(sequence, budget):
    """逐层枚举。既不假定晚按越多越差，也不按某一次退场截掉后面的操作。"""
    keys = tuple(i for i, n in enumerate(sequence) if n)
    for size in range(1, len(keys)):
        for group in islice(combinations(keys, size), budget):
            yield group
            budget -= 1
        if not budget:
            return


def narrow(sequence, baseline, failure, trials):
    target = incident(failure)
    if not target or not clean(baseline):
        raise ValueError("需要同一局的全守原轴与可核对的交错失守")
    keys = tuple(i for i, n in enumerate(sequence) if n)
    if not keys:
        raise ValueError("交错失守没有延迟操作")
    checked = Counter()
    best = keys
    example = failure
    unknown = other = 0
    expected = pair(baseline)
    if pair(failure) != expected:
        raise ValueError("原轴与交错失守种子不同")
    for group, row in trials.items():
        if (
            pair(row) != expected
            or not group
            or tuple(sorted(set(group))) != group
            or not set(group) < set(keys)
        ):
            raise ValueError("延迟子集或种子错位")
        if not settled(row):
            unknown += 1
            continue
        checked[len(group)] += 1
        if incident(row) == target:
            if len(group) < len(best):
                best, example = group, row
        elif not clean(row):
            other += 1
    lower = 1
    while lower < len(best) and checked[lower] == comb(len(keys), lower):
        lower += 1

    def received(row, i):
        a = order(row, i)
        return a["frame"] if a and a["receipt"] == "已执行" else None

    return dict(
        target=target,
        hands=[
            dict(hand=i + 1, delay=sequence[i], before=received(baseline, i), after=received(example, i))
            for i in best
        ],
        first_earlier_defeat=earlier_defeat(baseline, example),
        minimum=lower == len(best),
        lower_bound=lower,
        subsets=len(trials),
        unknown=unknown,
        other=other,
        pair=expected,
        leak=example.get("first_leak"),
        rejection=example.get("rejected", [])[:1],
    )


def _first(study, cases):
    for c in cases:
        if c["first"] is None:
            continue
        base, bad = study["batches"][BASE], study["batches"][c["name"]]
        for x, y in zip(base["runs"], bad["runs"], strict=True):
            if clean(x) and incident(y) and pair(x) == pair(y):
                return c, x, y
    return None


def diagnose(root, study, cases, budget, **options):
    """只复查首个可复现的失败，不改变开发排序、补测或新局复验。"""
    from .axis_solve import snapshot

    if not (found := _first(study, cases)):
        return None
    case, original, bad = found
    sequence = case["sequence"]
    baseline = study["batches"][BASE]
    q = baseline["request"]
    spec = dict(
        question="保持其余操作不变，哪些手晚按可以重现同一首漏或首次拒绝",
        pairs=[list(pair(original))],
        baseline="baseline.json",
        milestones=[],
        candidates=[],
    )
    if baseline.get("map_sha256"):
        spec["map_sha256"] = baseline["map_sha256"]
    root.mkdir(parents=True, exist_ok=False)
    write_json(root / "baseline.json", q)
    groups = {"whole": tuple(i for i, d in enumerate(sequence) if d)}
    groups.update({f"part_{i}": g for i, g in enumerate(subsets(sequence, budget), 1)})
    for name, group in groups.items():
        v = deepcopy(q)
        for i in group:
            postpone(v["actions"][i], sequence[i])
        if name == "whole" and v != study["batches"][case["name"]]["request"]:
            raise ValueError("交错请求与延迟组不符")
        file = name + ".json"
        write_json(root / file, v)
        spec["candidates"].append(
            dict(
                name=name,
                request=file,
                family="delay",
                hypothesis=f"只保留第 {[i + 1 for i in group]} 手的附加延迟，检查同一局失守。",
            )
        )
    path = root / "study.json"
    write_json(path, spec)
    expanded, requests, _ = load_study(path, pack=options.get("pack"))
    result = run_study(expanded, requests, spec["pairs"], digest=True, **options)
    write_json(root / "result.json", result)
    batches = result["batches"]
    if (
        study["engine_revision"] != result["engine_revision"]
        or snapshot([original]) != snapshot(batches[BASE]["runs"])
        or snapshot([bad]) != snapshot(batches["whole"]["runs"])
    ):
        raise ValueError("无法从 F0 重现原局和交错失守，不解释组合")
    trials = {g: batches[name]["runs"][0] for name, g in groups.items() if name != "whole"}
    report = narrow(sequence, original, bad, trials)
    report.update(case=case["name"], index=bad["index"], evaluations=result["evaluations"], budget=budget)
    write_json(root / "isolate.json", report)
    return report


def describe(d):
    n = len(d["hands"])
    hands = "、".join(f"第 {a['hand']} 手晚 {a['delay']} 帧" for a in d["hands"])
    if d["minimum"]:
        bound = f"同一首漏或拒绝最少需要 {n} 手使用所列延迟"
    else:
        bound = f"已找到 {n} 手复现，最少手数仍在 {d['lower_bound']} 至 {n} 之间"
    lines = [
        f"{d['case']} 第 {d['index']} 局，重算原轴、原交错组及 {d['subsets']} 个子集。"
        f"其中 {d['unknown']} 个待核，{d['other']} 个出现了别的失守或拒绝。",
        f"{bound}。一组复现方式为{hands}，其余操作按原轴。",
    ]
    if first := d["first_earlier_defeat"]:
        when = f"原轴 F{first['before']}" if first["before"] is not None else "原轴未发生这次阵亡"
        lines.append(f"这组首先提前阵亡的是{first['name']}，F{first['frame']} 倒下，{when}。")
    lines.append("范围仅限该开发局和该组延迟的子集。操作顺序为原始手序，实收帧见 isolate/isolate.json。")
    if trial := d.get("order"):
        from .axis_timing_order import describe_order

        lines.append(describe_order(trial))
    return lines
