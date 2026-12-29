"""为首批到门目标保留不同的开局。靶场数据只参与选试验顺序。"""

from tools.axis_windows import skill_windows
from tools.eval_seeds import read_json
from tools.placement_prior import BENCHMARK


def first_cluster(tasks):
    due = sorted((t.due, i) for i, t in enumerate(tasks) if t.due is not None)
    if not due:
        return []
    # A short group of simultaneous arrivals. Avoid treating a far-future target
    # which happens to have spawned at F0 as the most urgent one.
    return [i for f, i in due if f <= due[0][0] + 300]


def measured_profiles():
    return {
        (r["operator"], r["skill"], r["module"]): r["damage10"]["mean"]
        for r in read_json(BENCHMARK)["rows"]
        if r["method"] == "stage"
    }


def opener_value(s, deploy, tasks, cluster, profiles):
    """Use only measured ten-second potential and real deployment/skill footprints.
    This is a relative priority, not a prediction of damage on this stage."""
    selected = [tasks[i] for i in cluster]
    casts = skill_windows(s, deploy, selected, strategy="early")
    if not casts:
        return 0.0
    start = casts[0].get("effect_est", casts[0]["at_est"])
    end = start + min(300, max(1, casts[0]["duration"]))
    rating = profiles.get((s.uid, s.pick["skill"], s.pick["module"]))
    if not rating:
        return 0.0
    # Score how much of the skill can actually be spent on early arrivals.
    # Do not give every simultaneous enemy the entire ten-second output.
    windows = []
    coverage = []
    cells = s.site.active or s.site.base
    for task in selected:
        spans = [
            (max(start, lo), min(end, hi))
            for cell, lo, hi in task.path
            if cell in cells and hi > start and lo < end
        ]
        coverage.append(sum(hi - lo for lo, hi in spans))
        windows.extend(spans)
    if not coverage[0]:
        return 0.0
    total = 0.0
    last = start
    for lo, hi in sorted(windows):
        total += max(0.0, hi - max(lo, last))
        last = max(last, hi)
    # Direct fire has fewer distractions if the unassigned paths are outside.
    distractions = sum(
        1
        for t in tasks
        if t.due is not None
        and t.due > selected[-1].due
        and any(p in cells and hi > start and lo < end for p, lo, hi in t.path)
    )
    breadth = sum(n > 0 for n in coverage) / len(coverage)
    return rating * (total / 300) * (0.5 + 0.5 * breadth) / (1 + 0.08 * distractions)


def first_exposure(station, at, until):
    """逐个射手相加，保留第一段能锁定的时间和来源；没有交战、仇恨或飞行假设。"""
    spans = [
        (max(at + 1, lo), min(until, hi), key) for key, lo, hi in station.incoming if lo < until and hi > at + 1
    ]
    spans = [row for row in spans if row[0] < row[1]]
    if not spans:
        return 0, None
    start, end, source = min(spans)
    return sum(hi - lo for lo, hi, _ in spans), dict(source=source, start=start, until=end)


def safer_leads(formed, alternatives, tasks, cluster):
    """有射手能在第二人进场前锁住首发时，额外实测保留同一关口火力的低暴露首发。"""
    if not cluster:
        return []
    due = tasks[cluster[0]].due

    def risk(form):
        s, at, _ = form.members[0]
        until = min(due, form.members[1][1]) if len(form.members) > 1 else due
        return first_exposure(s, at, until)[0]

    worst = max((risk(f) for f in formed), default=0)
    if not worst:
        return []
    used = {f.key[0] for f in formed}
    choices = []
    for step, f in enumerate(alternatives):
        if f.key[0] in used or not f.members[0][2][cluster[0]]:
            continue
        cost = risk(f)
        if cost < worst:
            choices.append((cost, step, f))
    return [f for _, _, f in sorted(choices)]


def diversify_opening(forms, tasks, limit):
    """One first actor per candidate before comparing equipment variations."""
    cluster = first_cluster(tasks)
    if not cluster:
        return []
    profiles = measured_profiles()
    best = {}
    for form in forms:
        s, at, _ = form.members[0]
        value = opener_value(s, at, tasks, cluster, profiles)
        if value and (s.uid not in best or best[s.uid][0] < (value, form.score)):
            best[s.uid] = ((value, form.score), form)
    return [f for _, f in sorted(best.values(), key=lambda e: e[0], reverse=True)[:limit]]
