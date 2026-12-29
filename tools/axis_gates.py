"""两路几乎同时进门时，按第二人的费用、攻击间隔和可用的编队增益另排一条首轴。"""

from math import ceil

from arkengine.eyja_aura import EYJA, FlameBreath
from arkengine.fixed import ONE
from tools.axis_capabilities import compatible
from tools.axis_document import coord
from tools.axis_openers import first_cluster, measured_profiles, opener_value
from tools.placement_prior import load_tables


def front_groups(tasks):
    """首个十秒区间内最急的两个不同终点，各自延伸到同一批下一只。"""
    urgent = first_cluster(tasks)
    gates = list(dict.fromkeys(tasks[i].goal for i in urgent))
    if len(gates) < 2:
        return []
    result = []
    for gate in gates[:2]:
        lead = next(tasks[i] for i in urgent if tasks[i].goal == gate)
        group = sorted(
            (t.due, i)
            for i, t in enumerate(tasks)
            if t.goal == gate
            and t.due is not None
            and (i in urgent or t.group == lead.group and t.due <= lead.due + 300)
        )
        result.append([i for _, i in group])
    return result


def basic_turns(station, deploy, tasks, indices):
    """只估普攻可用次数。共用一条攻击时钟，优先给先到门的敌人。

    入场和攻击前摇加飞行各留约一秒。用经过格估算，忽略弹体半径和取消，
    只作为初筛依据。最终受理、伤害及切目标都由正式回放重算。
    """
    panel = station.site.card["panel_attributes"]
    period = max(1, round(30 * panel["baseAttackTime"] * 100 / max(1, panel["attackSpeed"])))
    ready = deploy + 30
    turns = []
    for i in indices:
        t = tasks[i]
        times = []
        per_hit = panel["atk"] * max(0.05, 1 - t.res / 100)
        # 先按无辅助的击杀需求保守分配，不让已结束的目标耗掉整段火力。
        required = ceil(t.total_hp / max(1, per_hit))
        for _, lo, hi in station.spans[i]:
            at = max(ready, ceil(lo))
            while at < hi and at + 30 < t.due and len(times) < required:
                times.append(at)
                ready = at + period
                at = ready
        turns.append((i, tuple(times), per_hit))
    return turns


def _coverage(turns, tasks, bonus=0):
    return [len(times) * power * (1 + bonus) / max(1, tasks[i].total_hp) for i, times, power in turns]


def _flame(s):
    if s.uid != EYJA:
        return 0.0
    flame = FlameBreath.from_card(load_tables("V079"), s.site.card)
    return flame.bonus("CASTER", owner_on_field=False) / ONE


def split_opening(first_forms, tasks, banks, required, max_members, slots, timer, opts):
    """先保住第一道门的主攻，再核第二道门能否在第三人落地前守住。"""
    from .axis_draft import Formation, contact, deployment_frame, tactical_value

    groups = front_groups(tasks)
    if not groups or max_members < 2 or slots < 2 or len(required) > 3:
        return None
    main, side = groups
    ratings = measured_profiles()

    def first_rank(form):
        s, at, _ = form.members[0]
        return (opener_value(s, at, tasks, main, ratings), len(s.site.landings), form.score)

    permitted = [f for f in first_forms if not required or f.ids[0] in required]
    if not permitted:
        return None
    lead = max(permitted, key=first_rank)
    if not first_rank(lead)[0] or all(lead.strengths[i] >= 1 for i in side):
        return None
    primary = lead.members[0][0]
    weights = [max(1, t.weight) ** 0.5 for t in tasks]
    weight = sum(weights)
    weights = [w / weight for w in weights]
    supports = []
    for bank in banks:
        head = bank[0]
        if head.uid in lead.ids or not compatible(set(lead.ids), head.uid):
            continue
        if lead.slots + head.site.slots > slots or head.site.cost > opts["maxCost"]:
            continue
        if len(required - {*lead.ids, head.uid}) > min(max_members, 3) - 2:
            continue
        cost = lead.cost + head.site.cost
        at = deployment_frame(timer, opts["initialCost"], cost, lead.members[0][1])
        if at >= tasks[side[0]].due:
            continue
        for s in bank:
            if s.site.at == primary.site.at:
                continue
            turns = basic_turns(s, at, tasks, side)
            if not turns[0][1]:
                continue
            raw = _coverage(turns, tasks)
            # 守第二路优先看最接近门的一只及相邻下一只，不把不同位置的火力相加。
            rank = (min(raw), sum(min(1, v) for v in raw), -cost, -s.exposed, s.prior)
            supports.append((rank, s, at, cost, turns))
    if not supports:
        return None
    _, second, at, cost, turns = max(supports, key=lambda p: p[0])
    used = lead.slots + second.site.slots
    active = {*lead.ids, second.uid}
    current = [*lead.members, (second, at, contact(second, at, tasks))]
    strength = tuple(a + b for a, b in zip(lead.strengths, current[-1][2], strict=True))
    before = _coverage(turns, tasks)
    # 若相邻两只需多打一发，试找在第二人入场前就能生效的编队增益。
    bonus = _flame(primary) + _flame(second)
    if max_members >= 3 and (min(before) * (1 + bonus) < 1 or required - active):
        choices = []
        for bank in banks:
            head = bank[0]
            if head.uid in active or not compatible(active, head.uid) or required - active - {head.uid}:
                continue
            if used + head.site.slots > slots or head.site.cost > opts["maxCost"]:
                continue
            ratio = _flame(head)
            if not ratio and not required - active:
                continue
            third = deployment_frame(timer, opts["initialCost"], cost + head.site.cost, at)
            for s in bank:
                if s.site.at in (primary.site.at, second.site.at):
                    continue
                vec = contact(s, third, tasks)
                if not any(vec):
                    continue
                total = tuple(a + b for a, b in zip(strength, vec, strict=True))
                # 第二人靠编队增益才能踩过击杀线时，单人很难应对紧跟其后的高压批次。
                # 优先给这扇门安排接手，兼顾其他路线，最后比较全图覆盖。
                relief = {tasks[i].goal for i, value in enumerate(vec) if value > 0}
                support = any(
                    vec[i] > 0 and t.goal == tasks[side[0]].goal and i not in side for i, t in enumerate(tasks)
                )
                score = tactical_value(total, weights)
                rank = (
                    min(_coverage(turns, tasks, bonus + ratio)),
                    s.site.card["skill_row"]["skillType"] != "MANUAL",
                    support,
                    len(relief),
                    sum(x > 0 for x in vec),
                    score,
                    s.prior,
                )
                choices.append((rank, s, third, vec, bonus + ratio, total))
        if choices:
            _, third, when, vec, bonus, strength = max(choices, key=lambda p: p[0])
            current.append((third, when, vec))
            used += third.site.slots
            cost += third.site.cost
    if not required.issubset({s.uid for s, _, _ in current}):
        return None
    notes = []
    for i, times, attack in turns:
        notes.append(
            dict(
                instance=tasks[i].key,
                goal=coord(*tasks[i].goal),
                actor=second.uid,
                attacks_est=list(times),
                hp=tasks[i].total_hp,
                damage_est=round(len(times) * attack, 2),
                deck_bonus=round(bonus, 5),
                with_bonus_est=round(len(times) * attack * (1 + bonus), 2),
            )
        )
    return Formation(tuple(current), cost, used, tactical_value(strength, weights), strength, tuple(notes))
