"""从主攻的技能空窗组一支小队。只提名完整试验，战果仍由逐帧执行器判定。"""

from math import ceil

from arkengine.natural_cost import NaturalCostClock
from tools.placement_prior import BENCHMARK, load_tables

from .axis_capabilities import compatible
from .axis_windows import first_charge
from .eval_seeds import read_json


def _profile(station):
    return station.uid, station.pick["skill"], station.pick["module"]


def _timed(station):
    row = station.site.card.get("skill_row")
    return bool(
        row
        and row["skillType"] == "MANUAL"
        and row["duration"] > 0
        and row["spData"]["spType"] == "INCREASE_WITH_TIME"
        and row["spData"]["increment"] > 0
    )


def _schedule(station, deploy, end):
    """回转估计只划分相邻观察窗口。未达到技力要求时不发操作。"""
    row = station.site.card["skill_row"]
    info = row["spData"]
    ready = deploy + first_charge(station)
    duration = round(30 * row["duration"])
    cycle = duration + max(1, ceil(30 * info["spCost"] / info["increment"]))
    periods = []
    while ready < end:
        periods.append((ready, ready + duration))
        ready += cycle
    return periods


def _last_reinforcement(tasks, deploy, station):
    """取最晚一批可见增援的首个出生信号，给末段留足一整次技能。"""
    if not _timed(station):
        return None
    span = ceil(30 * station.site.card["skill_row"]["duration"])
    due = deploy + first_charge(station)
    signals = [
        (t.path[0][1], t)
        for t in tasks
        if t.path
        and t.path[0][1] > due + span
        and any(p in station.site.active and hi > lo for p, lo, hi in t.path)
    ]
    if not signals:
        return None
    last = max(f for f, _ in signals)
    return min((v for v in signals if v[0] >= last - min(300, span // 3)), key=lambda v: (v[0], v[1].key))


def _skills(plan, members, tasks):
    last = max((t.due or 0 for t in tasks), default=0)
    actions = plan["request"]["actions"]
    for person, (s, deploy, _) in zip(plan["people"], members, strict=True):
        start = deploy + 1
        guards = [dict(type="sp_ready", actor=s.uid)]
        if plan["strategy"] == "intercept":
            guards.append(dict(type="not_stunned", actor=s.uid))
        if plan["strategy"] == "reserve_finish" and s.uid != members[0][0].uid:
            signal = _last_reinforcement(tasks, deploy, s)
            if signal:
                when, t = signal
                actions.append(
                    dict(
                        kind="skill",
                        operator_id=s.uid,
                        frame=ceil(when),
                        when=dict(
                            start=0,
                            delay=0,
                            all=[
                                dict(type="sp_ready", actor=s.uid),
                                dict(type="enemy_spawn", target=t.key),
                            ],
                        ),
                    )
                )
                person["intents"].append(
                    dict(
                        ready_est=deploy + first_charge(s),
                        at_est=ceil(when),
                        target=t.key,
                        duration=round(30 * s.site.card["skill_row"]["duration"]),
                        timing_note=f"普攻接场。留一轮到 {t.route} 的{t.name} {t.key} 出现，技力够再开。",
                    )
                )
                continue
        for ready, end in _schedule(s, deploy, last):
            actions.append(
                dict(
                    kind="skill",
                    operator_id=s.uid,
                    frame=ready,
                    when=dict(start=start, delay=0, all=[dict(g) for g in guards]),
                )
            )
            person["intents"].append(
                dict(
                    at_est=ready,
                    ready_est=ready,
                    duration=end - ready,
                    timing_note=f"预计 F{ready}，从 F{start} 起等技力亮再开。",
                )
            )
            start = end + 1


def _partner_gap(lead, deploy, tasks):
    """为技能间仍在跑的敌人保留补射权重。按各自路线时间占比计算，避免长等待压过短冲线。"""
    windows = _schedule(lead, deploy, max(t.due or 0 for t in tasks))
    result = []
    for t in tasks:
        spans = [(max(deploy, lo), hi) for p, lo, hi in t.path if hi > deploy and hi > lo]
        total = sum(hi - lo for lo, hi in spans)
        active = sum(max(0, min(hi, b) - max(lo, a)) for lo, hi in spans for a, b in windows)
        result.append(1 + (1 - active / total if total else 0))
    return result


def compact_initiative(board, tasks, banks, required, minimum, maximum, slots, *, shared, finish=False):
    """给可全图集火的主攻预留一个小编队试验。按入场费、回转、覆盖缺口选站位和搭档。"""
    from .axis_draft import Formation, contact, deployment_frame
    from .axis_openers import first_cluster

    if minimum > 2 or len(required) > 2 or not any(t.due for t in tasks):
        return None
    area = len(board.grid)
    leads = [
        b for b in banks if _timed(b[0]) and len(b[0].site.active) == area and len(b[0].site.base) < area
    ]
    if not leads:
        return None
    damage = {
        (r["operator"], r["skill"], r["module"]): r["damage30"]["mean"]
        for r in read_json(BENCHMARK)["rows"]
        if r["method"] == "stage"
    }
    opts = board.level["options"]
    timer = NaturalCostClock(opts["costIncreaseTime"], load_tables("V079").fixed_timestep())
    cluster = first_cluster(tasks)

    def potential(bank):
        return damage.get(_profile(bank[0]), 0)

    for bank in sorted(leads, key=potential, reverse=True):
        lead = bank[0]
        missing = required - {lead.uid}
        if len(missing) > min(maximum - 1, 1) or lead.site.slots > slots or lead.site.cost > opts["maxCost"]:
            continue
        at = deployment_frame(timer, opts["initialCost"], lead.site.cost)
        if cluster and at + first_charge(lead) >= tasks[cluster[0]].due:
            continue

        # 先选本体能在技能外接触最多个体的位置，避免全图技能掩盖普攻盲区。
        def reachable(s, at=at):
            return sum(any(hi > at for _, _, hi in wave) for wave in s.spans), s.prior, -s.exposed

        lead = max(bank, key=reachable)
        main = contact(lead, at, tasks)
        if not any(main):
            continue
        members = [(lead, at, main)]
        cost, occupied = lead.site.cost, lead.site.slots
        if maximum >= 2:
            gaps = _partner_gap(lead, at, tasks)
            for support in sorted(banks, key=potential, reverse=True):
                base = support[0]
                if (
                    base.uid == lead.uid
                    or missing - {base.uid}
                    or not _timed(base)
                    or not compatible({lead.uid}, base.uid, shared=shared)
                    or base.site.slots + occupied > slots
                    or base.site.cost > opts["maxCost"]
                ):
                    continue
                second = deployment_frame(timer, opts["initialCost"], cost + base.site.cost, at)
                options = []
                for s in support:
                    if s.site.at == lead.site.at:
                        continue
                    vec = contact(s, second, tasks)
                    merit = sum(
                        g * (min(1, x + y) - min(1, x)) for g, x, y in zip(gaps, main, vec, strict=True)
                    )
                    if merit > 0:
                        # 末段留技的搭档在其余时间仅有普攻，先比能接触的敌人数。
                        rank = (sum(x > 0 for x in vec), merit) if finish else (merit,)
                        options.append((rank, s, vec))
                if options:
                    _, mate, vec = max(options, key=lambda o: (o[0], o[1].prior))
                    members.append((mate, second, vec))
                    cost += mate.site.cost
                    occupied += mate.site.slots
                    break
        if len(members) < minimum or not required <= {s.uid for s, _, _ in members}:
            continue
        if finish and (len(members) < 2 or not _last_reinforcement(tasks, members[1][1], members[1][0])):
            continue
        strengths = tuple(map(sum, zip(*(v for _, _, v in members))))
        return Formation(
            tuple(members), cost, occupied, sum(min(1, v) for v in strengths) / len(strengths), strengths
        )
    return None


def blocker_initiatives(board, tasks, banks, required, slots, reserve):
    """给能用召唤物阻挡的单人配置保留独立试验。普攻估计并未包含召唤物。"""
    from .axis_draft import (
        Formation,
        contact,
        deployment_frame,
        tactical_value,
        task_weights,
    )

    opts = board.level["options"]
    timer = NaturalCostClock(opts["costIncreaseTime"], load_tables("V079").fixed_timestep())
    first, weights = task_weights(tasks)
    trials = []
    for bank in banks:
        lead = bank[0]
        if (
            required - {lead.uid}
            or lead.site.card["branch"] != "soulcaster"
            or lead.site.slots > slots
            or lead.site.cost > opts["maxCost"]
        ):
            continue
        at = deployment_frame(timer, opts["initialCost"], lead.site.cost)
        if first and at >= first:
            continue
        for s in bank:
            vec = contact(s, at, tasks)
            if not any(vec):
                continue
            # 普攻面积相同时优先试覆盖更远的技能，普攻本身能守住时另试不按技能。
            merit = tactical_value(vec, weights) + 0.025 * s.prior
            trials.append(Formation(((s, at, vec),), s.site.cost, s.site.slots, merit, vec))
    if not trials:
        return []
    active = max(
        trials,
        key=lambda f: (
            sum(v > 0 for v in f.strengths),
            len(f.members[0][0].site.active - f.members[0][0].site.base),
            f.score,
        ),
    )

    def hold(form):
        # 只把地面轨迹穿过合法空格当作阻挡机会。不能把整条路线算成已被挡住。
        # 单人守多路时，即便有一条短到只有一发的射界，也要保留它的风险。
        s, at, _ = form.members[0]
        ground = sum(
            t.ground and any(p in s.site.landings and hi > at for p, lo, hi in spans)
            for t, spans in zip(tasks, s.spans, strict=True)
        )
        dwell = [sum(hi - max(at, lo) for _, lo, hi in spans if hi > at) for spans in s.spans]
        panel = s.site.card["panel_attributes"]
        interval = 30 * panel["baseAttackTime"] * 100 / max(1, panel["attackSpeed"])
        return (
            sum(t > 0 for t in dwell),
            ground,
            sum(t >= interval for t in dwell),
            round(sum(min(v, 1) for v in form.strengths), 6),
            -s.exposed,
            form.score,
        )

    ranked = sorted(trials, key=hold, reverse=True)
    standby = ranked[0]
    selected = standby.members[0][0]
    # 同一张卡、同样只落地一手，另一格会改变仆役候选格，影响随机局的抗压。
    # 保留两个互不重复的落点，实际回放仍受总预算限制。
    positions = {selected.site.at}
    for alt in ranked[1:]:
        s = alt.members[0][0]
        if s.pick != selected.pick or s.site.at in positions:
            continue
        positions.add(s.site.at)
        reserve.append(alt)
        if len(positions) == 3:
            break
    return [(active, "blocker"), (standby, "coverage")]


def _core_starts(choices, capacity):
    """保住首发、分路、换核心和避险开局。其余才按原排序补位。"""
    if len(choices) <= capacity:
        return choices
    kept = {0}
    for mode in ("gates", "alternate", "early"):
        if len(kept) >= capacity:
            break
        match = next((i for i, (_, s) in enumerate(choices) if s == mode), None)
        if match is not None:
            kept.add(match)
    for i in range(len(choices)):
        if len(kept) >= capacity:
            break
        kept.add(i)
    return [choices[i] for i in sorted(kept)]


def diversify(
    board, tasks, banks, required, choices, minimum, maximum, slots, limit, *, shared, modern, reserve
):
    """保持每版同一预算，首发不变，另给不同作战方式留名额。"""
    if not modern and minimum == maximum == 1 and len(banks) == 1:
        from .axis_aphris import APHRIS, mapping_start
        sample = banks[0][0]
        if sample.uid == APHRIS and sample.pick["skill"] == 1 and sample.site.slots <= slots:
            # This loadout's true attack range includes a token. A straight
            # line with no overlap must not eliminate a usable relay origin.
            mapped = mapping_start(board, tasks, banks[0])
            if mapped:
                others = [(f, mode) for f, mode in choices if f.key != mapped.key]
                return [(mapped, "relay"), *others[:limit-1]]
    if not choices or limit < 2 or modern:
        return choices
    if not shared:
        if minimum != 1 or limit < 3:
            return choices
        from .axis_aphris import relay_solo

        experiments = blocker_initiatives(board, tasks, banks, required, slots, reserve)
        if (beam := relay_solo(board, tasks, banks, required, slots)):
            experiments = [(beam, "relay"), *experiments]
        # 先确定留给原分工的名额。新增单人不能替掉弥补重复开局的换人方案。
        tail = []
        for f, strategy in experiments:
            if len(tail) >= min(3, limit - 2):
                break
            core = _core_starts(choices, limit - len(tail) - 1)
            if any(
                old.key == f.key and (mode == "coverage") == (strategy == "coverage") for old, mode in core
            ):
                continue
            tail.append((f, strategy))
        return [*_core_starts(choices, limit - len(tail)), *tail]

    from .axis_aphris import relay_solo

    short = compact_initiative(board, tasks, banks, required, minimum, maximum, slots, shared=True)
    beam = relay_solo(board, tasks, banks, required, slots) if minimum == 1 and limit >= 3 else None
    closing = None
    if short and limit >= 4 and len(short.members) > 1:
        closing = compact_initiative(
            board, tasks, banks, required, minimum, maximum, slots, shared=True, finish=True
        )
    tail = []
    if beam:
        tail.append((beam, "relay"))
    if short:
        tail.append((short, "compact"))
    if closing:
        choices = [choices[0], (closing, "reserve_finish"), *choices[1:]]
    return [*choices[: limit - len(tail)], *tail]


def complete(plan, form, board, tasks):
    from .axis_jammer import intercept

    # 替换起排时机，保持自然时钟、当前费用、锁格和实际可用的地图卡。
    plan["request"]["actions"] = [a for a in plan["request"]["actions"] if a["kind"] == "deploy"]
    for person in plan["people"]:
        person["intents"] = []
    _skills(plan, form.members, tasks)
    plan["tactics"] = [
        "全图主攻与第二人的普攻相互接手。每轮随技力回满启动，核对接敌空窗。"
        if len(form.members) > 1
        else "全图主攻独立接敌，核对技能空窗和普攻漏网目标。"
    ]
    if plan["strategy"] == "reserve_finish":
        plan["tactics"] = ["全图主攻按技力回转，搭档先用普攻接手，留一次技能应对末段增援。"]
    intercept(plan, form, board, tasks)
    plan["request"]["actions"].sort(key=lambda a: a["frame"])
