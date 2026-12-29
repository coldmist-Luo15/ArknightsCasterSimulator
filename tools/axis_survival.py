"""从实收部署和阵亡判断哪些火力赶不上第一轮，比较单人或双人换位。"""

from copy import deepcopy
from dataclasses import dataclass
from itertools import product
from math import ceil

from arkengine.bombardier_attack import shell_contact

from .axis_document import coord
from .axis_draft import contact
from .axis_openers import first_exposure
from .axis_reinforce import _deficits, vacant_frame
from .axis_search_log import DIRECTIONS
from .axis_tactics import _can_move, _changeable, _move
from .axis_windows import first_charge, skill_windows


@dataclass(frozen=True)
class Gap:
    index: int
    uid: str
    seen: int
    entry: int
    death: int
    until: int
    station: object


def _charge(station):
    skill = station.site.card.get("skill_row")
    if not skill or skill["skillType"] != "MANUAL":
        return
    cost = skill["spData"]
    if cost["spType"] != "INCREASE_WITH_TIME" or cost["increment"] <= 0:
        return
    first = first_charge(station)
    cycle = ceil(30 * (max(0, skill["duration"]) + cost["spCost"] / cost["increment"]))
    if first > 0:
        return first, cycle


def _gaps(q, rows, banks):
    """仅处理确已进场、首个自然技力窗口前阵亡且没按出技能的单次部署。"""
    for i, a in enumerate(q["actions"]):
        if a.get("kind", "deploy") != "deploy" or not _can_move(a):
            continue
        uid = a["operator_id"]
        related = [(k, v) for k, v in enumerate(q["actions"]) if v.get("operator_id") == uid and k != i]
        if any(v.get("kind") != "skill" or not _changeable(v, uid) for k, v in related):
            continue
        bank = banks.get(uid, ())
        old = next(
            (s for s in bank if s.site.at == (a["row"], a["col"]) and a["direction"] in s.directions), None
        )
        if not old or not (clock := _charge(old)):
            continue
        first, cycle = clock
        times = []
        for row in rows:
            field = row.get("field", {})
            orders = {v["index"]: v["frame"] for v in field.get("orders", ()) if v.get("receipt") == "已执行"}
            if i not in orders or any(k in orders for k, _ in related):
                continue
            entered = orders[i]
            death = next(
                (
                    v["frame"]
                    for v in field.get("departures", ())
                    if v["actor"] == uid and v["kind"] == "operator_defeated"
                ),
                None,
            )
            if death is None or not entered < death < entered + first:
                continue
            # 首漏已经发生后才出现的阵亡，不占用本轮优先修复首漏的换位额度。
            leaks = row.get("leaks", ())
            if not leaks or leaks[0].get("frame", 0) <= death:
                continue
            times.append((entered, death))
        if times:
            entry = max(e for e, _ in times)
            yield Gap(i, uid, len(times), entry, min(d for _, d in times), entry + first + cycle, old)


@dataclass(frozen=True)
class Option:
    gap: Gap
    station: object
    access: tuple
    risk: float
    old_risk: float
    early_hits: int
    prior_hits: int
    prior: float


def _collateral(station, rows, start, end):
    """只算上局以别人为目标的实测弹着，不能假设换位后敌方仍打原来的人。"""
    if station.receiver_radius is None:
        return 0
    return sum(
        start < f < end
        for r in rows
        for shot in r.get("field", {}).get("blasts", ())
        if shot["holder"] != station.uid
        and shell_contact(shot["point"], shot["half_size"], *station.site.at, station.receiver_radius)
        for f in shot["frames"]
    )


def _options(gap, bank, occupied, rows, tasks, needed):
    risk = first_exposure(gap.station, gap.entry, gap.until)[0]
    ready = gap.entry + _charge(gap.station)[0]
    previous = _collateral(gap.station, rows, gap.entry, ready)
    if not risk and not previous:
        return []
    choices = []
    by_tile = {}
    for s in bank:
        if s.site.at in occupied:
            continue
        if s.site.at not in by_tile:
            by_tile[s.site.at] = (
                vacant_frame(rows, s.site.at, gap.entry),
                first_exposure(s, gap.entry, gap.until)[0],
                _collateral(s, rows, gap.entry, ready),
            )
        free, cost, hits = by_tile[s.site.at]
        if free > gap.entry or (cost >= risk and hits >= previous):
            continue
        coverage = contact(s, gap.entry, tasks)
        if not any(coverage[j] for j in needed):
            continue
        choices.append(Option(gap, s, coverage, cost, risk, hits, previous, s.prior))
    return choices


def _value(moves, needed):
    """尽量让两人活过第一轮。静态接触按缺口封顶，不能把重叠输出算两次。"""
    pressure = sum(m.risk / max(1, m.old_risk) for m in moves)
    early = sum(m.early_hits for m in moves)
    access = [sum(v) for v in zip(*(m.access for m in moves), strict=True)]
    return (
        -early,
        -pressure,
        sum(min(access[i], cap) for i, cap in needed.items()),
        sum(min(t, 1) for t in access),
        sum(m.prior for m in moves),
    )


def _rewrite(q, tasks, moves, *, cast):
    revised = deepcopy(q)
    actions = revised["actions"]
    notes = []
    for m in moves:
        g, s = m.gap, m.station
        a = actions[g.index]
        actions[g.index] = _move(a, s.site.at, s.site.direction)
        notes.append(
            f"{s.site.card['name']}在 {g.seen} 局未等到预计技力回满就已阵亡，最早 F{g.death}。"
            f"{coord(a['row'], a['col'])} 移至 {coord(*s.site.at)} 朝{DIRECTIONS[s.site.direction]}，"
            f"估计 F{g.entry} 至 F{g.until} 各敌可直锁时间合计 {round(m.old_risk)}→{round(m.risk)} 帧。"
            f"按上局他人所接的实际爆点，回满前波及次数合计 {m.prior_hits}→{m.early_hits}。"
        )
    if cast:
        for m in moves:
            windows = skill_windows(m.station, m.gap.entry, tasks, strategy="early")
            if not windows:
                continue
            actions[:] = [a for a in actions if a.get("kind") != "skill" or a["operator_id"] != m.gap.uid]
            actions.extend(x["action"] for x in windows)
        actions.sort(key=lambda a: a["frame"])
    label = "_".join(str(m.gap.index) for m in moves)
    timing = "按新格的首个威胁和技力重排开技。" if cast else "先只改站位和部署条件。"
    return (
        f"survive_{label}" + ("_cast" if cast else ""),
        revised,
        "".join(notes) + timing + "检查实际承伤、召唤物溅射和其他路。",
    )


def survival_options(batch, context):
    """局部双人分配，不拆掉费用顺序、用户条件、保留人选或装备。"""
    if not context:
        return []
    q, rows, tasks = batch["request"], batch["runs"], context["tasks"]
    _, needed = _deficits(tasks, rows)
    if not needed:
        return []
    banks = {b[0].uid: b for b in context["banks"] if b and b[0].pick in q["squad"]}
    occupied = {
        (v["row"], v["col"])
        for v in q["actions"]
        if "row" in v and v.get("kind", "deploy") in ("device", "deploy")
    }
    slots = []
    for gap in sorted(_gaps(q, rows, banks), key=lambda g: (-g.seen, g.death, g.index)):
        opts = _options(gap, banks[gap.uid], occupied, rows, tasks, needed)
        if not opts:
            continue
        # 一格只取本人的首选方向，避免按地图面积平方枚举。
        per_tile = {}
        for m in sorted(opts, key=lambda x: _value((x,), needed), reverse=True):
            per_tile.setdefault(m.station.site.at, m)
        slots.append(list(per_tile.values())[:8])
        if len(slots) == 2:
            break
    if not slots:
        return []
    joint = [group for group in product(*slots) if len({m.station.site.at for m in group}) == len(group)]
    best = max(joint, key=lambda moves: _value(moves, needed)) if joint else (slots[0][0],)
    plans = [best]
    if len(slots) == 2:
        plans.extend((choices[0],) for choices in slots)
    return [_rewrite(q, tasks, moves, cast=cast) for moves in plans for cast in (False, True)]
