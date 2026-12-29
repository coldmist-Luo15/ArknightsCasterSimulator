"""交错晚按后，在单次、串行且见费部署的队列上检验相邻换序。"""

from copy import deepcopy

from .axis_compare import clean, pair, pending_reason, settled
from .axis_experiment import BASE, load_study, run_study
from .axis_tolerance import mixed_design, postpone
from .eval_seeds import write_json


def _queue(request):
    """从前置条件恢复真实队列。手序只是标签，不能拿来猜谁先下。"""
    chain = {}
    positions = {}
    for i, a in enumerate(request["actions"]):
        kind = a.get("kind", "deploy")
        if kind == "skill":
            continue
        if kind != "deploy" or a.get("phase", "after_tick") != "after_tick":
            return None
        who = a.get("operator_id")
        if not who or who in positions:
            return None
        rule = a.get("when", {})
        gates = rule.get("all", [])
        if not 1 <= len(gates) <= 2:
            return None
        prev = gates[1].get("actor") if len(gates) == 2 else None
        expected = [dict(type="deployable", actor=who, row=a["row"], col=a["col"])]
        if prev:
            expected.append(dict(type="deployed_once", actor=prev))
        if rule != dict(start=0, delay=1, all=expected) or prev in chain:
            return None
        positions[who] = i
        chain[prev] = who
    people = []
    cursor = None
    while cursor in chain:
        cursor = chain.pop(cursor)
        people.append(cursor)
    return None if chain else (people, positions)


def earlier_slot(request, actor):
    if not (queue := _queue(request)):
        return None
    people, positions = queue
    if actor not in people[1:]:
        return None
    at = people.index(actor)
    previous = people[at - 1]
    people[at - 1 : at + 1] = actor, previous
    candidate = deepcopy(request)
    for i, who in enumerate(people):
        tests = candidate["actions"][positions[who]]["when"]["all"]
        tests[1:] = [dict(type="deployed_once", actor=people[i - 1])] if i else []
    return candidate, previous


def _effect(before, after):
    saved = lost = unclear = 0
    for x, y in zip(before["runs"], after["runs"], strict=True):
        if pair(x) != pair(y):
            raise ValueError("换序的延迟组与原局种子不一致")
        if not settled(x) or not settled(y):
            unclear += 1
            continue
        saved += int(not clean(x) and clean(y))
        lost += int(clean(x) and not clean(y))
    return dict(
        total=len(after["runs"]),
        clean=sum(map(clean, after["runs"])),
        rescued=saved,
        harmed=lost,
        pending=unclear,
    )


def solo_hands(request, diagnosis, actors):
    """换序队员的落地操作和原失败涉及的手都须单测。"""
    hands = {x["hand"] for x in diagnosis["hands"]}
    hands.update(
        i
        for i, a in enumerate(request["actions"], 1)
        if a.get("kind", "deploy") == "deploy" and a["operator_id"] in actors
    )
    return sorted(hands)


def _solo_result(now, checks):
    total = clean_count = rescued = lost = unknown = 0
    issues = []
    for hand, delay, key in checks:
        old, new = now["before_" + key], now["after_" + key]
        r = _effect(old, new)
        total += r["total"]
        clean_count += r["clean"]
        rescued += r["rescued"]
        lost += r["harmed"]
        unknown += r["pending"]
        for a, b in zip(old["runs"], new["runs"], strict=True):
            if not clean(b) or not settled(a):
                issues.append(
                    dict(
                        hand=hand,
                        delay=delay,
                        index=b["index"],
                        before=clean(a),
                        pending=None if settled(b) else pending_reason(b),
                        first_leak=b.get("first_leak"),
                        rejected=b.get("rejected"),
                    )
                )
                break
    return dict(total=total, clean=clean_count, rescued=rescued, harmed=lost, pending=unknown, issues=issues)


def trial_order(folder, initial, diagnosis, amounts, **options):
    """原轴和候选都从 F0 开始。比较不回写选轴或独立复验。"""
    earlier = diagnosis.get("first_earlier_defeat")
    if not earlier:
        return None
    base = initial["batches"][BASE]
    request = base["request"]
    if not (idea := earlier_slot(request, earlier["actor"])):
        return None
    candidate, previous = idea
    first = _compare_order(folder, initial, diagnosis, amounts, candidate, previous, **options)
    if follow := next_slot(request, candidate, first):
        updated, neighbour = follow
        first["follow_up"] = _compare_order(
            folder / "follow", initial, diagnosis, amounts, updated, previous, neighbour=neighbour, **options
        )
    write_json(folder / "order-result.json", first)
    return first


def next_slot(request, candidate, first):
    """提前部署救回交错组，却改坏原本能守的单手组时，只再试一次。"""
    issues = first["solo"]["issues"]
    if not issues or not all(x["before"] for x in issues):
        return None
    if first["witness"] != first["rows"] or first["witness_pending"]:
        return None
    if any(x["clean"] != x["total"] or x["pending"] for x in first["results"].values()):
        return None
    # 原队列「前一位、提前阵亡者、下一位」变成「提前阵亡者、下一位、前一位」。
    # 让下一位先用费用，重新检查仇恨。其余队员的相对次序保持不变。
    if not (original := _queue(request)):
        return None
    people, _ = original
    actor = first["actor"]
    if actor not in people[1:-1]:
        return None
    neighbour = people[people.index(actor) + 1]
    idea = earlier_slot(candidate, neighbour)
    if idea and idea[1] == first["previous"]:
        return idea[0], neighbour
    return None


def _compare_order(folder, initial, diagnosis, amounts, candidate, previous, *, neighbour=None, **options):
    from .axis_solve import snapshot

    earlier = diagnosis["first_earlier_defeat"]
    base = initial["batches"][BASE]
    request = base["request"]
    actors = [earlier["actor"], previous]
    if neighbour:
        actors.append(neighbour)
    folderspec = dict(
        question="改变部署顺序后，原局、交错组、复现组合和单手组能否全部守住",
        pairs=initial["pairs"],
        baseline="baseline.json",
        candidates=[],
        milestones=[],
    )
    if base.get("map_sha256"):
        folderspec["map_sha256"] = base["map_sha256"]
    folder.mkdir(parents=True, exist_ok=False)
    write_json(folder / "baseline.json", request)

    def add(key, q, why):
        f = key + ".json"
        write_json(folder / f, q)
        folderspec["candidates"].append(dict(name=key, request=f, family="order", hypothesis=why))

    add(
        "order",
        candidate,
        "调整相邻三人的部署顺序，复查单手退步。" if neighbour else "对调相邻两人的部署顺序，逐局保护原全守。",
    )
    for option, v in mixed_design(candidate, amounts):
        add(option["name"], v, option["hypothesis"])
    focus = deepcopy(candidate)
    for item in diagnosis["hands"]:
        postpone(focus["actions"][item["hand"] - 1], item["delay"])
    add("witness", focus, "将原失守的较小延迟组合应用于换序后的全部开发局。")
    checks = []
    for hand in solo_hands(request, diagnosis, actors):
        for delay in amounts:
            key = f"single_{hand}_{delay}"
            checks.append((hand, delay, key))
            for prefix, original in (("before_", request), ("after_", candidate)):
                v = deepcopy(original)
                postpone(v["actions"][hand - 1], delay)
                add(prefix + key, v, f"仅将第 {hand} 手推迟 {delay} 帧，对照换序前后。")
    path = folder / "study.json"
    write_json(path, folderspec)
    spec, axes, _ = load_study(path, pack=options.get("pack"))
    current = run_study(spec, axes, initial["pairs"], digest=True, **options)
    write_json(folder / "result.json", current)
    now = current["batches"]
    if (
        initial["engine_revision"] != current["engine_revision"]
        or base["request_sha256"] != now[BASE]["request_sha256"]
        or snapshot(base["runs"]) != snapshot(now[BASE]["runs"])
    ):
        raise ValueError("无法重现原始回放，不能判断换序效果")
    results = {k: _effect(b, now["order" if k == BASE else k]) for k, b in initial["batches"].items()}
    extra = now["witness"]["runs"]
    solo = _solo_result(now, checks)
    names = base["runs"][0].get("field", {}).get("names", {})
    report = dict(
        actor=earlier["actor"],
        earlier=earlier["name"],
        previous=previous,
        later=names.get(previous, previous),
        results=results,
        evaluations=current["evaluations"],
        all_clean=all(x["clean"] == x["total"] and not x["pending"] for x in results.values())
        and all(map(clean, extra))
        and not solo["issues"],
        solo=solo,
        witness=sum(map(clean, extra)),
        witness_pending=sum(not settled(r) for r in extra),
        rows=len(extra),
        candidate=now["order"]["request_sha256"],
    )
    if neighbour:
        report["neighbour"] = neighbour
        report["middle"] = names.get(neighbour, neighbour)
        write_json(folder / "order-result.json", report)
    return report


def describe_order(data):
    stats = data["results"]
    orig = stats[BASE]
    mixed = [v for k, v in stats.items() if k != BASE]
    solo = data.get("solo")
    detail = ""
    if solo:
        detail = (
            f"相关手单独晚按，换序后全守 {solo['clean']}/{solo['total']}，"
            f"同组救回 {solo['rescued']}、改坏 {solo['harmed']}、待核 {solo['pending']}。"
        )
        if solo["issues"]:
            p = solo["issues"][0]
            detail += f"先查第 {p['hand']} 手晚 {p['delay']} 帧的第 {p['index']} 局。"
    path = "mixed/order/order.json"
    change = f"把{data['earlier']}排到{data['later']}之前"
    if "neighbour" in data:
        change = f"再试{data['earlier']}、{data['middle']}、{data['later']}依次部署"
        path = "mixed/order/follow/order.json"
    result = (
        f"{change}，另算 {data['evaluations']} 局。"
        f"换序后无附加延迟全守 {orig['clean']}/{orig['total']}，交错全守 {sum(r['clean'] for r in mixed)}/{sum(r['total'] for r in mixed)}，"
        f"复现组合全守 {data['witness']}/{data['rows']}。"
        f"原组和交错组救回 {sum(r['rescued'] for r in stats.values())} 局、改坏 {sum(r['harmed'] for r in stats.values())} 局。"
        f"以上共 {sum(r['pending'] for r in stats.values()) + data['witness_pending']} 局待核。{detail}"
        f"仅作开发对照，见 {path}，未替换保留轴。"
    )
    if following := data.get("follow_up"):
        result += " " + describe_order(following)
    return result
