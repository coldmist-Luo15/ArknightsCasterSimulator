"""从实际耗弹、收器与漏怪记录改排弹药技能。候选只交给正常整局复算。"""

from collections import defaultdict
from copy import deepcopy
from itertools import pairwise

from arkengine.natural_cost import NaturalCostClock
from tools.placement_prior import load_tables

from .axis_aphris import APHRIS, _beams, _opening, _stock
from .axis_compare import clean
from .axis_document import coord
from .axis_draft import deployment_frame
from .axis_jammer import DEVICE, _positions, _value
from .axis_search import cost, score, unique_options, verified


def isolated_group(shots, tasks, born, after, charge):
    """找同批多次一发只打一只的情况。以本批最后一只出现为信号，检查最早出门者。"""
    groups = defaultdict(set)
    for shot in shots:
        if len(shot["targets"]) == 1:
            key = shot["targets"][0]
            t = tasks.get(key)
            if t is not None and t.due is not None and key in born:
                groups[t.group[:2], t.enemy].add(key)
    options = []
    for keys in groups.values():
        if len(keys) < 2:
            continue
        last = max(keys, key=lambda k: (born[k], k))
        deadline = min(tasks[k].due for k in keys)
        if after < born[last] and born[last] + charge + 1 < deadline:
            options.append((len(keys), -deadline, last))
    return max(options, default=None)


def _stages(actions):
    """只匹配同一观察条件下的重铺，不移动普通中继。"""

    def gates(order):
        return {k: v for k, v in order.get("when", {}).items() if k != "delay"}

    stages = []
    for a in actions:
        if a.get("operator_id") != APHRIS:
            continue
        if a["kind"] == "skill":
            stages.append([a])
        elif a["kind"] == "relay_deploy" and stages and gates(a) and gates(a) == gates(stages[-1][0]):
            stages[-1].append(a)
    return stages


def _respace(group, charge, signal=None):
    """沿用费用门槛和同一触发条件，给每次中继留出操作间隔。"""
    actions = deepcopy(group)
    gate = actions[0]["when"]
    gate.pop("end", None)
    first = actions[0]["frame"]
    if signal:
        key, observed = signal
        first = observed + 1
        gate.update(start=0, delay=1)
        gate["all"].append(dict(type="enemy_spawn", target=key))
    spacing = max(1, min(30, charge // max(1, len(group) - 1)))
    for i, a in enumerate(actions):
        delay = max(a["when"]["delay"], gate["delay"] + spacing * i)
        a.update(frame=first + delay - gate["delay"], when=deepcopy(dict(gate, delay=delay)))
    return actions


def _devices(board, ctx, station, stock, first, groups, rows):
    """两轮间布置装置。只计实际保留的手牌，提前预留下一轮费用。"""
    scene = board.scene
    device = scene.recal.token_cards.get(DEVICE)
    if not device or not device["initial_count"] or station.site.slots + device["slots"] > ctx["slots"]:
        return
    opts = board.level["options"]
    timer = NaturalCostClock(opts["costIncreaseTime"], load_tables("V079").fixed_timestep())
    cost = int(device["panel"]["cost"])
    if cost > opts["maxCost"]:
        return
    opening = station.site.cost + sum(len(g) - 1 for g in groups[:-1]) * stock.cost
    remaining = (len(groups[-1]) - 1) * stock.cost
    at = deployment_frame(timer, opts["initialCost"], opening + cost, first["end"])
    if deployment_frame(timer, opts["initialCost"], opening + cost + remaining, at) > groups[-1][0]["frame"]:
        return
    blocked = {station.site.at} | {(a["row"], a["col"]) for g in groups for a in g[1:]}
    drones = {
        t.key: t for t in ctx["tasks"] if "drone" in (scene.enemies[t.enemy]["enemyTags"]["m_value"] or ())
    }
    choices = []
    for cell, shape in _positions(scene, device):
        if cell in blocked:
            continue
        rank, _ = _value(shape, drones, rows, at, scene)
        if any(rank):
            choices.append((rank, -board.estimated_exposure.get(cell, 0), cell))
    for _, _, (r, c) in sorted(choices, reverse=True)[:2]:
        yield dict(
            kind="deploy",
            operator_id=DEVICE,
            frame=at,
            row=r,
            col=c,
            direction="UP",
            when=dict(start=at - 1, delay=1, all=[dict(type="deployable", actor=DEVICE, row=r, col=c)]),
        )


def _concentrate(q, rows, ctx, station, stock, row, magazines, groups):
    if len(groups) <= len(magazines) or any("end" not in m for m in magazines[:-1]):
        return
    last = magazines[-1]
    if not last["shots"] or last["shots"][-1]["left"] != 0:
        return
    if not all(a.get("when") and len(g) > 1 for g in groups for a in g):
        return
    _, charge, _, _ = _opening(station, 0)
    tasks = {t.key: t for t in ctx["tasks"]}
    signal = isolated_group(last["shots"], tasks, row["born_at"], last["start"], charge)
    if not signal:
        return
    n, _, key = signal
    at = row["born_at"][key]
    # 首排按最快回转准备了多轮。空窗不耗弹，取离实际接敌最近的完整折线。
    used = len(magazines) - 1
    follow = min(groups[used:], key=lambda g: abs(g[0]["frame"] - at))
    earlier = [_respace(g, charge) for g in groups[:used]]
    final = _respace(follow, charge, (key, at))
    if sum(map(len, groups)) + 1 != len(q["actions"]):
        return
    windows = []
    if earlier:
        windows = list(_devices(ctx["board"], ctx, station, stock, magazines[-2], [*earlier, final], rows))
    for i, device in enumerate(windows or [None]):
        extra, action = [], ""
        if device:
            extra.append(device)
            action = f"收器后试 {coord(device['row'], device['col'])} 干扰装置，另核费用和承伤。"
        v = dict(q, actions=[q["actions"][0], *(a for g in earlier for a in g), *extra, *final])
        note = (
            f"原排 {len(groups)} 轮，实收 {len(magazines)} 轮。末轮有 {n} 只{tasks[key].name}分散耗弹。"
            f"等 {key} 出现且技力满足再开，重铺原第 {groups.index(follow) + 1} 轮的折线。{action}"
        )
        yield f"ammunition_{i + 1}", deepcopy(v), note


def _tail(q, ctx, station, stock, row, last, groups):
    """退态后普攻补不完时，再买一台普通中继。不要复制技能期的触发条件。"""
    ready = last.get("ready")
    if not ready or len(groups) > len(row["field"]["magazines"]):
        return
    if any(a["kind"] == "relay_deploy" and a["frame"] >= ready for a in q["actions"]):
        return
    if any(d["actor"] == APHRIS and d["frame"] <= ready for d in row["field"]["departures"]):
        return
    missed = {l["instance"] for l in row["leaks"] if l["frame"] > ready}
    targets = [t for t in ctx["tasks"] if t.key in missed]
    if not targets:
        return
    board = ctx["board"]
    tables = load_tables("V079")
    # 晚几帧开技可能使最后一发移到下一次普攻节拍。按连续出弹的实测间隔多留一发，
    # 再给一秒操作时间。回卡时刻用于预估，实际收器与手牌实收仍由整局检查。
    times = [shot["frame"] for shot in last["shots"]]
    interval = min((b - a for a, b in pairwise(times) if b > a), default=0)
    at = ready + interval + 30
    taken = {(a["row"], a["col"]): a["direction"] for a in q["actions"] if a["kind"] == "deploy"}
    taken.pop(station.site.at, None)
    old = {((a["row"], a["col"]), a["direction"]) for g in groups for a in g[1:]}

    def rank(beam):
        dwell = [
            sum(
                max(0, min(end, at + stock.duration) - max(start, at))
                for p, start, end in t.path
                if p in beam.cells
            )
            for t in targets
        ]
        return sum(x > 0 for x in dwell), sum(dwell), -beam.turns, beam.relays[0] in old

    beams = _beams(tables, board.scene, station, taken, stock, limit=1)
    best = max(beams, key=rank, default=None)
    if not best or not rank(best)[0]:
        return
    (((r, c), facing),) = best.relays
    hand = dict(
        kind="relay_deploy",
        operator_id=APHRIS,
        relay=f"tail_{len(q['actions'])}",
        frame=at,
        row=r,
        col=c,
        direction=facing,
        when=dict(
            start=at - 1,
            delay=1,
            all=[dict(type="deployed", actor=APHRIS), dict(type="dp", value=stock.cost)],
        ),
    )
    yield (
        "ordinary_tail",
        deepcopy(dict(q, actions=[*q["actions"], hand])),
        (
            f"末轮 F{last['end']} 收器，F{ready} 已回卡。预留 {interval} 帧防弹尽延后。"
            f"F{at} 起在 {coord(r, c)} 朝 {facing} 补普通中继，"
            f"由普攻处理 {'、'.join(sorted(missed))}，查出弹前能否击杀。"
        ),
    )


def next_attempt(seen, context):
    """保留已通过的编队。只给人数更少且确有弹药证据的分支再分配一轮。"""
    if not context or not context.get("shared"):
        return None
    batches = [b for b in seen.values() if verified(b)]
    if any(cost(b)[0] == 1 and all(map(clean, b["runs"])) for b in batches):
        return None
    for batch in sorted(batches, key=score, reverse=True):
        q = batch["request"]
        if len(q["squad"]) != 1:
            continue
        card = q["squad"][0]
        if card["operator_id"] != APHRIS or card["skill"] != 3:
            continue
        rows = batch["runs"]
        row = next((r for r in rows if r.get("first_leak") and not r.get("rejected")), None)
        if not row:
            continue
        magazines = row.get("field", {}).get("magazines")
        if not magazines or magazines[-1]["actor"] != APHRIS:
            continue
        a = q["actions"][0]
        if a.get("kind") != "deploy" or a["operator_id"] != APHRIS:
            continue
        station = next(
            (
                s
                for bank in context["banks"]
                if bank[0].pick == card
                for s in bank
                if s.site.at == (a["row"], a["col"]) and s.site.direction == a["direction"]
            ),
            None,
        )
        if station is None:
            continue
        stock = _stock(load_tables("V079"), station.site.card)
        groups = _stages(q["actions"])
        plans = list(_tail(q, context, station, stock, row, magazines[-1], groups))
        if not plans:
            plans = list(_concentrate(q, rows, context, station, stock, row, magazines, groups))
        if plans:
            options = unique_options(plans, seen, len(plans))
            if options:
                return q, options
    return None
