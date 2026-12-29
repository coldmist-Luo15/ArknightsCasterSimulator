"""按实际进格条件生成一次或多次技能窗口，不提前读取实战轨迹。"""

from bisect import bisect_left
from functools import lru_cache
from math import ceil

from arkengine.caster_catalog import AMIYA, PURGATORY
from arkengine.eyja_aura import EYJA
from tools.axis_document import coord


def select_windows(opportunities, duration, cycle, *, force_first=False):
    """在下次技力自然回满的约束下选互不冲突的窗口，得分并列时保留更早者。"""
    if not opportunities:
        return []
    starts = [o[0] for o in opportunities]
    pressure = [0.0]
    for _, t, _ in opportunities:
        pressure.append(pressure[-1] + t.weight)
    best = [0.0] * (len(starts) + 1)
    next_index = {}
    for i in reversed(range(len(starts))):
        frame, task, _ = opportunities[i]
        end = bisect_left(starts, frame + max(duration, 60))
        group = pressure[end] - pressure[bisect_left(starts, frame)]
        j = bisect_left(starts, frame + cycle) if cycle else len(starts)
        benefit = group + task.weight + best[j]
        if benefit >= best[i + 1] or force_first and i == 0:
            next_index[i] = j
            best[i] = benefit
        else:
            best[i] = best[i + 1]
    chosen = []
    i = 0
    while i < len(starts):
        if i in next_index:
            chosen.append(opportunities[i])
            i = next_index[i]
        else:
            i += 1
    return chosen


def defend_gates(opportunities, cells, ready, duration, cycle):
    """第一批和末段各留一次，向前安排还能回得来的中段。实际开技仍等目标到格。"""
    first = min(opportunities, key=lambda o: (o[1].due, o[0], o[1].key))
    start, leader, tile = first
    # 刚好赶在换格前回满时，下一格仍在覆盖内就用下一次进格作信号。
    # 否则稍许阻挡或出怪偏差就可能错过整次按钮。
    if start == ready:
        spans = [(p, ceil(lo), ceil(hi)) for p, lo, hi in leader.path if hi > ready and p in cells]
        if len(spans) >= 2 and spans[0][2] - ready < 15 and spans[1][1] <= spans[0][2]:
            first = (spans[1][1], leader, spans[1][0])
    if not cycle or duration < 150:
        return (
            [first]
            if not cycle
            else select_windows(
                [first] + [o for o in opportunities if o[0] > first[0]], duration, cycle, force_first=True
            )
        )

    # 给施法和退态留半秒余量。末波远程目标在进己方射程前就可能锁人，
    # 用到达射程前的两格作预警；近战用前一格。只对持续技提前。
    gap = cycle + 15
    candidates = []
    for at, target, cell in opportunities:
        if at < first[0] + gap:
            continue
        path = target.path
        pos = next((i for i, (p, lo, hi) in enumerate(path) if p == cell and hi > at), None)
        if pos is not None:
            ahead = max(0, pos - (2 if target.ranged else 1))
            while ahead < pos and at - ceil(path[ahead][1]) > duration // 3:
                ahead += 1
            when = ceil(path[ahead][1])
            if when >= first[0] + gap:
                at, cell = when, path[ahead][0]
        candidates.append((at, target, cell))
    if not candidates:
        return [first]
    last_group = max(t.group[:2] for _, t, _ in candidates)
    final = min(
        (o for o in candidates if o[1].group[:2] == last_group), key=lambda o: (o[0], o[1].due, o[1].key)
    )
    result = [final]
    # 每次选足以覆盖整批的最早接敌点，尽量减少开技后的空转。
    while result[-1][0] - first[0] >= 2 * gap:
        deadline = result[-1][0] - gap
        feasible = [o for o in candidates if first[0] + gap <= o[0] <= deadline]
        if not feasible:
            break
        window = max(o[0] for o in feasible)
        group = max((o[1].group[:2] for o in feasible if o[0] >= window - min(90, duration // 4)))
        result.append(
            min((o for o in feasible if o[1].group[:2] == group), key=lambda o: (o[0], o[1].due, o[1].key))
        )
    return [first, *reversed(result)]


@lru_cache(maxsize=128)
def _entry_bonus(loadout):
    from arkengine.core_caster_skills import _talent
    from arkengine.purgatory_sp import PurgatoryAura
    from tools.placement_prior import load_profile, load_tables

    pick = dict(loadout)
    tables = load_tables("V079")
    card = load_profile(tables, pick)
    if pick["operator_id"] == PURGATORY:
        return PurgatoryAura(tables, card).self_sp
    # 乱火的保底。不读取战斗种子。Y 模组有精英分支时，实战可能更早就绪。
    return int(_talent(tables, card, 1).get("sp_min", 0))


def first_charge(station, *, returning=False):
    """返场的炎狱炎熔不再获得首次部署加成。其他来源的额外回复由回放决定。"""
    data = station.site.card["skill_row"]["spData"]
    entry = station.uid == EYJA or station.uid == PURGATORY and not returning
    bonus = _entry_bonus(tuple(sorted(station.pick.items()))) if entry else 0
    missing = max(0, data["spCost"] - data["initSp"] - bonus)
    return ceil(30 * missing / max(0.01, data["increment"]))


def skill_windows(station, frame, tasks, *, strategy="cycle"):
    """冷却是战前估计。实际按钮仅由本局已经出现的目标与技力触发。"""
    skill = station.site.card.get("skill_row")
    if not skill or skill["skillType"] != "MANUAL":
        return []
    from .axis_chant import MARCIL, chant_window

    if station.uid == MARCIL and station.pick["skill"] == 3:
        return chant_window(station, frame, tasks, early=strategy == "early")
    data = skill["spData"]
    speed = max(0.01, data["increment"])
    ready = frame + first_charge(station)
    cells = station.site.active or station.site.base
    opportunities = []
    for task in tasks:
        for p, lo, hi in task.path:
            if p in cells and hi > ready and hi > lo:
                opportunities.append((max(ready, ceil(lo)), task, p))
                break
    if not opportunities:
        return []
    opportunities.sort(key=lambda o: (o[0], -o[1].weight, o[1].key))
    duration = max(0, round(skill["duration"] * 30))
    # Infinite/toggle durations, Chimera's forced leave and non-temporal SP
    # recovery need a replay observation before proposing another activation.
    once = (
        station.uid == AMIYA
        or skill["duration"] < 0
        or data["spType"] != "INCREASE_WITH_TIME"
        or data["increment"] <= 0
        or strategy == "reserve"
    )
    cycle = None if once else duration + max(1, ceil(30 * data["spCost"] / speed))
    if strategy == "early" and station.uid != AMIYA:
        # Reserve the first cast for the earliest exit it can reach, rather
        # than a stationary enemy that entered the same range at spawn.
        anchor = min(opportunities, key=lambda o: (o[1].due if o[1].due is not None else float("inf"), o[0]))
        opportunities = [anchor] + [o for o in opportunities if o != anchor and o[0] >= anchor[0]]
    if station.uid == AMIYA:

        def gain(candidate):
            start, t, _ = candidate
            return t.weight + sum(
                other.weight * (1 if at < start + duration else -1)
                for at, other, _ in opportunities
                if at >= start
            )

        chosen = [max(opportunities, key=gain)]
    elif strategy == "gates":
        chosen = defend_gates(opportunities, cells, ready, duration, cycle)
    else:
        chosen = select_windows(opportunities, duration, cycle, force_first=strategy == "early")
    result = []
    for at, target, p in chosen:
        result.append(
            dict(
                ready_est=ready,
                at_est=at,
                target=target.key,
                name=target.name,
                tile=coord(*p),
                duration=duration,
                cycle=cycle,
                action=dict(
                    kind="skill",
                    operator_id=station.uid,
                    frame=at,
                    when=dict(
                        start=0,
                        delay=0,
                        all=[
                            dict(type="sp_ready", actor=station.uid),
                            dict(type="enemy_at", target=target.key, row=p[0], col=p[1]),
                        ],
                    ),
                ),
            )
        )
        if cycle:
            ready = at + cycle
    return result
