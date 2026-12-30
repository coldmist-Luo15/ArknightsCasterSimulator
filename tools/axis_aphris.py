"""谬因的折线路线与中继器手牌。用原生规则判合法性及转向，候选一律交回整局。"""

from copy import deepcopy
from dataclasses import dataclass
from math import ceil

from arkengine.aphris_relays import AphrisRelays
from arkengine.area_caster_skills import APHRIS
from arkengine.caster_prefabs import caster_prefab_evidence
from arkengine.caster_ranges import DIRECTION, skill_range_cells
from arkengine.natural_cost import NaturalCostClock
from tools.placement_prior import load_tables

from .axis_document import coord
from .axis_windows import first_charge


@dataclass(frozen=True)
class Beam:
    relays: tuple
    cells: tuple
    turns: int


def _stock(tables, card):
    ev = caster_prefab_evidence(
        tables,
        APHRIS,
        card["skill"],
        skill_level=card["skill_level"],
        module_id=card["module"],
        module_level=card["module_level"],
    )
    return AphrisRelays(tables, card, ev)


def _unit(p, direction, key=None):
    unit = dict(row=p[0], col=p[1], direction=direction)
    if key is not None:
        unit["relay"] = key
    return unit


def _legal(scene, station, reserved, model):
    """用战斗中的手牌检查空地，不猜测哪些特殊地块能放。"""
    host = _unit(station.site.at, station.site.direction)
    allowed = set()
    for r, row in enumerate(scene.level["mapData"]["map"]):
        for c in range(len(row)):
            token = _unit((r, c), "UP", "trial")
            trial = deepcopy(model)
            trial.deploy(0, token, scene, host, model.cost, reserved)
            if token["relay"] in trial.active:
                allowed.add((r, c))
    return allowed


def _beams(tables, scene, station, allies, stock, *, limit=None):
    """只在现有射线上延长或拐弯，保留原生判定中的顺向、回环和地图边界。"""
    site = station.site
    grid = scene.level["mapData"]["map"]
    start = _unit(site.at, site.direction)
    allowed = _legal(scene, station, set(allies), stock)
    peers = [_unit(p, d) for p, d in allies.items()]
    turns = stock.capacity + stock.extra
    if site.card["skill"] == 2:
        turns = stock.capacity
    if limit is not None:
        turns = min(turns, limit)

    def extend(chosen, offset, incoming):
        units = [_unit(p, d, str(i)) for i, (p, d) in enumerate(chosen)]
        area = skill_range_cells(
            tables,
            site.card,
            dict(
                rows=len(grid),
                cols=len(grid[0]),
                placement=start,
                relays=units,
                allied_turns=[*peers, *units],
            ),
        )
        cells = tuple(map(tuple, area["cells"]))
        if chosen:
            yield Beam(chosen, cells, area["dir_change_times"][-1])
        if len(chosen) >= turns:
            return
        for idx in range(offset + 1, len(cells)):
            pos = cells[idx]
            if pos not in allowed:
                continue
            delta = (pos[0] - cells[idx - 1][0], pos[1] - cells[idx - 1][1])
            for direction, step in DIRECTION.items():
                if step == (-delta[0], -delta[1]):
                    continue
                if step == delta and incoming == direction and site.card["skill"] == 2:
                    continue
                yield from extend((*chosen, (pos, direction)), idx, direction)

    yield from extend((), 0, site.direction)


def _coverage(tasks, start, until):
    by_cell = {}
    for i, t in enumerate(tasks):
        for pos, lo, hi in t.path:
            ticks = min(hi, until) - max(lo, start)
            if ticks > 0:
                by_cell.setdefault(pos, []).append((i, ticks))
    return by_cell


def _best(beam_options, tasks, start, until):
    """兼顾当轮必须处理的目标、同一折线经过的人数、停留时间和转折延迟。"""
    lookup = _coverage(tasks, start, until)
    required = {i for i, t in enumerate(tasks) if t.due and start < t.due <= until}
    urgent = {i for i in required if tasks[i].due <= start + 300}
    if not lookup:
        return None

    def rank(beam):
        exposure = {}
        for p in beam.cells:
            for i, ticks in lookup.get(p, ()):
                exposure[i] = exposure.get(i, 0) + ticks
        hits = exposure.keys()
        # 一次施法可以覆盖整条折线上的多只敌人；不把总覆盖当作实际伤害。
        value = sum(min(1, v / 90) * tasks[i].weight ** 0.5 for i, v in exposure.items())
        return (len(hits & urgent), len(hits & required), len(hits), value, -len(beam.relays), -beam.turns)

    winner = max(beam_options, key=rank, default=None)
    if not winner:
        return None
    value = rank(winner)
    if not value[2]:
        return None
    return value, winner


def _opening(station, at):
    card = station.site.card
    params = {v["key"]: v["value"] for v in card["skill_row"]["blackboard"]}
    charge = ceil(30 * params.get("charge_time", 0))
    interval = card["panel_attributes"]["baseAttackTime"] + params.get("base_attack_time", 0)
    count = int(params.get("attack@trigger_time", 0))
    active = ceil(30 * (interval * count if count else card["skill_row"]["duration"]))
    refill = ceil(30 * card["skill_row"]["spData"]["spCost"])
    return at + first_charge(station) + 1, charge, active, refill


def relay_solo(board, tasks, banks, required, slots):
    """直线覆盖很差的安全格也能通过折线接敌；给最佳折线一次独立的开局机会。"""
    from .axis_draft import Formation, contact, deployment_frame

    if required - {APHRIS}:
        return None
    tables = load_tables("V079")
    opts = board.level["options"]
    timer = NaturalCostClock(opts["costIncreaseTime"], tables.fixed_timestep())
    options = []
    for bank in banks:
        sample = bank[0]
        if (
            sample.uid != APHRIS
            or sample.site.slots > slots
            or sample.site.cost > opts["maxCost"]
            or sample.pick["skill"] not in (2, 3)
        ):
            continue
        stock = _stock(tables, sample.site.card)
        at = deployment_frame(timer, opts["initialCost"], sample.site.cost)
        ready, charge, active, refill = _opening(sample, at)
        for s in bank:
            beams = _beams(tables, board.scene, s, {}, stock)
            best = _best(beams, tasks, ready + charge, ready + charge + active + refill)
            if not best:
                continue
            key, _ = best
            options.append((key, -s.exposed, s.prior, s, at))
    if not options:
        return None
    _, _, _, station, at = max(options, key=lambda x: x[:3])
    vec = contact(station, at, tasks)
    return Formation(((station, at, vec),), station.site.cost, station.site.slots, 0.0, vec)


def _sp_order(uid, at, start, gates, delay):
    return dict(
        operator_id=uid,
        frame=at + delay - 1,
        when=dict(start=start, delay=delay, all=[dict(t) for t in gates]),
    )


def _describe(beam):
    arrows = {"DOWN": "下", "UP": "上", "LEFT": "左", "RIGHT": "右"}
    return " → ".join(coord(*p) + "朝" + arrows[d] for p, d in beam.relays)


def complete(plan, form, board, tasks):
    """同一个观察信号发出一组操作。技能真正就绪才开，同时安排挂载后的按序重铺。"""
    owner = next(((i, s, f) for i, (s, f, _) in enumerate(form.members) if s.uid == APHRIS), None)
    if not owner:
        return
    index, s, deploy = owner
    if s.pick["skill"] not in (2, 3):
        return
    tables = load_tables("V079")
    stock = _stock(tables, s.site.card)
    opts = board.level["options"]
    timer = NaturalCostClock(opts["costIncreaseTime"], tables.fixed_timestep())
    others = {a.site.at: a.site.direction for a, _, _ in form.members if a.uid != APHRIS}
    beams = list(_beams(tables, board.scene, s, others, stock))
    if not beams:
        return
    person = plan["people"][index]
    notes = []
    actor = form.members[-1][0].uid
    owner_ready, charge, active, refill = _opening(s, deploy)
    end = max((t.due or 0 for t in tasks), default=0)
    issued = []
    cost = 0
    if s.pick["skill"] == 2:
        # S2 引导按队友与中继器的实际朝向转折，普通中继器不享受弹药形态的上限提升。
        if stock.cost > opts["maxCost"]:
            return
        first = max(
            form.members[-1][1] + 1, timer.credit_frame(form.cost + stock.cost - opts["initialCost"]) + 1
        )
        if first >= end:
            return
        best = _best(beams, tasks, max(first, owner_ready), first + stock.duration)
        if not best:
            return
        _, beam = best
        point, facing = beam.relays[0]
        gates = [dict(type="deployed", actor=APHRIS), dict(type="dp", value=stock.cost)]
        if actor != APHRIS:
            gates.append(dict(type="deployed_once", actor=actor))
        for n, at in enumerate(range(first, ceil(end), stock.duration + stock.cooldown + 1)):
            issued.append(
                dict(
                    kind="relay_deploy",
                    **_unit(point, facing, f"line{n + 1}"),
                    **_sp_order(APHRIS, at, at - 1, gates, 1),
                )
            )
            cost += stock.cost
        notes.append(f"谬因 S2 先在 {_describe(beam)} 布线，按持续与回收冷却重铺。开技后同时核对队友方向。")
    else:
        # 同一组的开技、中继器均在帧末观察。开技延迟一帧，其他手等待挂载清场及下一帧出卡。
        # 首轮可把部分回费与蓄力重叠。此处不预支其他干员的费用，副手未落地时宁可等。
        intents = []
        ready = owner_ready
        previous = []
        # 轮次上限来自最后到门时间。真实退态以弹药和现场技力为准。
        for n in range(ceil(end / max(1, charge + active + refill))):
            start = max(form.members[-1][1], ready - 1)
            if start + charge >= end:
                break
            # 弹药在没有目标时不消耗。第二轮的最早回转可能远早于实收，
            # 后续折线须覆盖到末波，不能只为早已走掉的敌人排路。
            horizon = end if n else min(end, start + 1 + charge + active + refill)
            best = _best(beams, tasks, start + charge, horizon)
            if not best:
                break
            _, beam = best
            total = len(beam.relays) * stock.cost
            reserve = total
            if not n:
                while reserve > stock.cost and timer.credit_frame(total - reserve + 1) + 4 < charge:
                    reserve -= 1
            if reserve > opts["maxCost"]:
                break
            at = max(start + 1, timer.credit_frame(form.cost + cost + reserve - opts["initialCost"]) + 1)
            if at + charge >= end:
                break
            gates = [dict(type="sp_ready", actor=APHRIS), dict(type="dp", value=reserve)]
            if actor != APHRIS:
                gates.append(dict(type="deployed_once", actor=actor))
            if previous:
                # 上轮推迟至本轮时，整组放弃。避免两次开技和两批中继器共用一次技力。
                cutoff = start - max(a["when"]["delay"] for a in previous) - 1
                if cutoff < previous[0]["frame"] - 1:
                    break
                for action in previous:
                    action["when"]["end"] = cutoff
            group_start = len(issued)
            issued.append(dict(kind="skill", **_sp_order(APHRIS, at, start, gates, 1)))
            delay = 3
            for j, (point, facing) in enumerate(beam.relays, 1):
                missing = j * stock.cost - reserve
                delay = max(delay + 1, timer.credit_frame(missing) + 2 if missing > 0 else 0)
                issued.append(
                    dict(
                        kind="relay_deploy",
                        **_unit(point, facing, f"beam{n + 1}_{j}"),
                        **_sp_order(APHRIS, at, start, gates, delay),
                    )
                )
            previous = issued[group_start:]
            cost += total
            note = (
                f"第 {n + 1} 轮从 F{start} 等技力和至少 {reserve} 费。开技回收旧器后，"
                f"按 {_describe(beam)} 重铺，预算 {total} 费。"
            )
            intents.append(
                dict(
                    at_est=at,
                    ready_est=ready,
                    duration=active,
                    timing_note=note,
                    beam_est=[coord(*p) for p in beam.cells],
                )
            )
            ready = at + charge + active + refill
        if not issued:
            return
        plan["request"]["actions"] = [
            a for a in plan["request"]["actions"] if a["operator_id"] != APHRIS or a["kind"] != "skill"
        ]
        person["intents"] = intents
        notes.append("弹尽时整组撤回。能否赶上下一轮以实际退态、回费和技力为准。")
    plan["cost"] += cost
    plan.setdefault("tactics", []).extend(notes)
    plan["request"]["actions"].extend(issued)
    plan["request"]["actions"].sort(key=lambda a: a["frame"])
