"""按多个真实漏怪局的缺口给保留轴补人，原输入始终整组回放。"""

from collections import Counter
from copy import deepcopy
from dataclasses import dataclass

from arkengine.caster_catalog import MORPHEUS
from arkengine.natural_cost import NaturalCostClock
from tools.axis_document import coord
from tools.placement_prior import load_tables

from .axis_capabilities import compatible
from .axis_draft import Station, contact, deployment_frame
from .axis_search_log import DIRECTIONS
from .axis_windows import skill_windows


@dataclass(frozen=True)
class Support:
    station: Station
    start: int
    at: int
    cost: int
    strength: tuple
    coverage: tuple
    order: tuple


def _deficits(tasks, rows):
    first, needed = Counter(), {}
    by_key = {t.key: i for i, t in enumerate(tasks) if t.path}
    for r in rows:
        for j, leak in enumerate(r.get("leaks", [])):
            idx = by_key.get(leak.get("instance"))
            if idx is None:
                continue
            task = tasks[idx]
            if task.enemy != leak.get("enemy") or not task.hp:
                continue
            if j == 0:
                first[idx] += 1
            # 静态估值只决定先试哪条轴。不要把站位模型的估计伤害写进战斗结果。
            ratio = (leak.get("hp") or task.hp) / (leak.get("max_hp") or task.hp)
            needed[idx] = max(needed.get(idx, 0), min(1.0, max(0.05, ratio)))
    return first, needed


def _order(strength, first, needed):
    gains = {i: min(1.0, strength[i] / frac) for i, frac in needed.items()}
    return (
        sum(weight for i, weight in first.items() if gains[i] > 0),
        min(gains[i] for i in first),
        sum(min(1.0, gains[i]) * weight for i, weight in first.items()),
        sum(gains.values()),
        sum(strength[i] for i in first),
    )


def vacant_frame(rows, cell, at):
    """估算各局各自等到目标格空闲所需的最晚一帧。实时判定仍由 deployable 负责。"""
    latest = at
    for r in rows:
        record = r.get("field", {}).get("summons")
        if not record:
            continue
        check = at - 1
        for window in record["occupied"]:
            if tuple(window["at"]) != cell:
                continue
            end = window["until"]
            if check < window["start"] or (end is not None and check >= end):
                continue
            # S3 控制期间干员可覆盖卡尔顿，仍要核对实际部署那一帧是否已经退态。
            available = end if end is not None else r["through_frame"] + 1
            for begin, until in record["replaceable"]:
                earliest = max(begin, check)
                if until is None or earliest + 1 < until:
                    available = min(available, earliest)
            check = available
        latest = max(latest, check + 1)
    return latest


def _rank(batch, context, first, needed):
    q, tasks, board = batch["request"], context["tasks"], context["board"]
    active = {x["operator_id"] for x in q["squad"]}
    opts = board.level["options"]
    occupied = {
        (a["row"], a["col"])
        for a in q["actions"]
        if "row" in a and a.get("kind", "deploy") in ("deploy", "device")
    }
    existing = {}
    for bank in context["banks"]:
        lead = bank[0]
        if lead.pick in q["squad"]:
            existing[lead.uid] = lead.site
    if active != set(existing):
        return [], 0
    free = context["slots"] - sum(s.slots for s in existing.values())
    # 用首部署总费排候选，动作须等实际费用与空位均满足后才受理。
    spent = sum(s.cost for s in existing.values())
    timer = NaturalCostClock(opts["costIncreaseTime"], load_tables("V079").fixed_timestep())
    # 给蓄力与转火留十秒。多路同时漏时先查共同覆盖，再考虑分开补。
    born = min(tasks[i].path[0][1] for i in first)
    start = max(0, int(born // 30) * 30 - 300)
    ranks = []
    for bank in context["banks"]:
        uid = bank[0].uid
        if uid in active or uid == MORPHEUS or not compatible(active, uid, shared=context["shared"]):
            continue
        if bank[0].site.slots > free or bank[0].site.cost > opts["maxCost"]:
            continue
        for s in bank:
            if s.site.at in occupied:
                continue
            cost = spent + s.site.cost
            at = deployment_frame(timer, opts["initialCost"], cost, start)
            at = vacant_frame(batch["runs"], s.site.at, at)
            if not any(hi > at for i in needed for _, _, hi in s.spans[i]):
                continue
            strength = contact(s, at, tasks)
            coverage = tuple(i for i in needed if strength[i] > 0)
            if not coverage:
                continue
            rank = (*_order(strength, first, needed), -s.exposed, s.prior, -cost)
            ranks.append(Support(s, start, at, cost, strength, coverage, rank))
    return sorted(ranks, key=lambda v: v.order, reverse=True), free


def _additions(support, tasks, *, cast=False, after=None):
    s = support.station
    row, col = s.site.at
    tests = [dict(type="deployable", actor=s.uid, row=row, col=col)]
    if after is not None:
        tests.append(dict(type="deployed_once", actor=after))
    deploy = dict(
        kind="deploy",
        operator_id=s.uid,
        frame=support.at,
        row=row,
        col=col,
        direction=s.site.direction,
        when=dict(start=support.start, delay=1, all=tests),
    )
    hands = [deploy]
    why = (
        f"{s.site.card['name']} {coord(row, col)}朝{DIRECTIONS[s.site.direction]}，"
        f"从 F{support.start} 等费和空位，预计 F{support.at} 部署，"
        "补 " + "、".join(tasks[i].key for i in support.coverage[:4])
    )
    if cast:
        windows = skill_windows(s, support.at, [tasks[i] for i in support.coverage], strategy="early")
        if windows:
            hit = windows[0]
            hands.append(hit["action"])
            why += "，" + (hit.get("timing_note") or f"等 {hit['target']} 到 {hit['tile']} 且技力就绪开技")
    return hands, why


def _variant(q, tasks, supports, *, cast=False):
    v = deepcopy(q)
    reasons = []
    previous = None
    for support in supports:
        hands, why = _additions(support, tasks, cast=cast, after=previous)
        v["squad"].append(deepcopy(support.station.pick))
        # Keep the order of every original pair of commands, including commands on the same frame.
        for hand in hands:
            i = next((i for i, a in enumerate(v["actions"]) if a["frame"] > hand["frame"]), len(v["actions"]))
            v["actions"].insert(i, hand)
        reasons.append(why)
        previous = support.station.uid
    return v, "。".join(reasons) + "。保留原轴，核对抢靶、承伤与末波。"


def _handoff(batch, context, ranked, first, needed):
    """只在敌人漏过前已有队友阵亡时，另试覆盖后半程的站位。"""
    tasks = context["tasks"]
    by_key = {tasks[i].key: i for i in needed}
    gaps = {}
    for r in batch["runs"]:
        losses = sorted(
            d["frame"] for d in r.get("field", {}).get("departures", ()) if d["kind"] == "operator_defeated"
        )
        if not losses:
            continue
        for leak in r.get("leaks", ()):
            i = by_key.get(leak.get("instance"))
            if i is None:
                continue
            # 用该实例实际漏怪帧修正累计阻挡延迟，但不把末格延迟冒充整条真实轨迹。
            due = leak["frame"]
            start = next((f for f in losses if tasks[i].path[0][1] <= f < due), None)
            if start is None:
                continue
            gaps.setdefault(i, []).append((start, due, max(0, due - tasks[i].due)))
    if not first.keys() & gaps.keys():
        return None
    choices = []
    for member in ranked:
        s = member.station
        score = {}
        side = set()
        for i, windows in gaps.items():
            t = tasks[i]
            same_lane = t.ground and any(cell == s.site.at for cell, _, _ in t.path)
            timed = []
            for start, end, delay in windows:
                # 从近战行进格以外侧打的方案与常规方案分别实测，不当作已经避开远程弹。
                lo = max(member.at, start)
                # 延迟在本格前或本格后产生都可能。分别估算并取较保守的一侧。
                duration = min(
                    sum(max(0, min(end, b + shift) - max(lo, a + shift)) for _, a, b in s.spans[i])
                    for shift in (0, delay)
                )
                timed.append(min(1, duration / max(1, end - lo)))
            if max(timed) <= 0:
                continue
            score[i] = sum(timed) / len(timed)
            if not same_lane:
                side.add(t.goal)
        if not score.keys() & first.keys():
            continue
        auto = (s.site.card.get("skill_row") or {}).get("skillType") == "AUTO"
        choices.append(((len(score), len(side), sum(score.values()), auto, member.order), member))
    if not choices:
        return None
    _, best = max(choices, key=lambda option: option[0])
    q, why = _variant(batch["request"], tasks, [best])
    first_loss = min(f for rows in gaps.values() for f, _, _ in rows)
    return "assist_relay", q, (f"F{first_loss} 起有前排退场，按漏怪前仍能接触的格子排接替。" + why)


def reinforce(batch, context):
    """生成少量互补候选，人数、位置和实际作战版本受同一配置约束。"""
    if not context:
        return []
    q, tasks = batch["request"], context["tasks"]
    room = context["max_operators"] - len(q["squad"])
    if room <= 0:
        return []
    first, needed = _deficits(tasks, batch["runs"])
    if not first:
        return []
    ranked, free = _rank(batch, context, first, needed)
    if not ranked or not set(first).intersection(ranked[0].coverage):
        return []
    lead = ranked[0]
    variants = [("assist_hold", *_variant(q, tasks, [lead]))]
    if len(needed) > 1 and room >= 2:
        pairs = []
        for other in ranked[1:]:
            a, b = lead.station, other.station
            if a.uid == b.uid or a.site.at == b.site.at or a.site.slots + b.site.slots > free:
                continue
            if not compatible(
                {x["operator_id"] for x in q["squad"]} | {a.uid}, b.uid, shared=context["shared"]
            ):
                continue
            # 延后第二人至两人费用均够，再估接触窗口，避免同时把一份费用算两遍。
            opts = context["board"].level["options"]
            timer = NaturalCostClock(opts["costIncreaseTime"], load_tables("V079").fixed_timestep())
            cost = lead.cost + b.site.cost
            at = deployment_frame(timer, opts["initialCost"], cost, lead.at)
            at = vacant_frame(batch["runs"], b.site.at, at)
            strength = other.strength if at == other.at else contact(b, at, tasks)
            cover = tuple(i for i in needed if strength[i] > 0)
            if not cover:
                continue
            combined = tuple(x + y for x, y in zip(lead.strength, strength, strict=True))
            second = Support(b, other.start, at, cost, strength, cover, other.order)
            # 先填原本无人接手的路，再把剩余火力叠到首漏目标。
            pairs.append(
                (
                    (
                        sum(combined[i] > 0 for i in needed),
                        min(combined[i] / needed[i] for i in needed),
                        *_order(combined, first, needed),
                    ),
                    second,
                )
            )
        if pairs:
            _, second = max(pairs, key=lambda p: p[0])
            variants.append(("assist_pair", *_variant(q, tasks, [lead, second])))
    relay = _handoff(batch, context, ranked, first, needed)
    if relay and all(variant != relay[1] for _, variant, _ in variants):
        variants.insert(0, relay)
    variants.append(("assist_cast", *_variant(q, tasks, [lead], cast=True)))
    other = next(
        (r for r in ranked if r.station.uid != lead.station.uid and set(first).intersection(r.coverage)), None
    )
    if other:
        variants.append(("assist_other", *_variant(q, tasks, [other], cast=True)))
    return variants
