"""若第二轮仍在接手前被击倒，按实际转火顺序重排未开技的返场部分。"""

from collections import Counter, defaultdict
from copy import deepcopy
from math import ceil

from arkengine.fixed import ONE
from tools.placement_prior import load_tables

from .axis_draft import contact
from .axis_reinforce import _deficits, vacant_frame
from .axis_returns import Return, _commands, _funds, _reserve
from .axis_survival import _collateral


def _next_lock(field, uid, entered, death, until):
    """必须有击倒回执、可追踪的同一来源和随后改锁其他单位的实证。"""
    for attack in field.get("attacks", ()):
        after = attack.get("next_lock") or {}
        targets = after.get("targets") or []
        if not targets or uid in targets or not entered <= attack["frame"] < death < after["frame"] < until:
            continue
        for shot in attack.get("releases", ()):
            splash = shot.get("blast", {}).get("hits", {}).get(uid)
            hit = splash or (shot.get("hit") if shot.get("target") == uid else None)
            if hit and hit.get("frame") == death and hit.get("hp_after") == 0:
                yield after["frame"], attack["source"], uid, targets[0]


def _second(a):
    uid = a["operator_id"]
    return (
        a.get("kind") == "deploy"
        and a.get("phase", "after_tick") == "after_tick"
        and a.get("when")
        == dict(
            start=a["frame"] - 1,
            delay=1,
            all=[
                dict(type="deployable", actor=uid, row=a["row"], col=a["col"]),
                dict(type="deployed_once", actor=uid),
            ],
        )
    )


def _button(a):
    uid = a["operator_id"]
    return (
        a.get("kind") == "skill"
        and a.get("phase", "after_tick") == "after_tick"
        and a.get("when")
        == dict(
            start=a["frame"],
            delay=0,
            all=[dict(type="deployments", actor=uid, value=2), dict(type="sp_ready", actor=uid)],
        )
    )


def _changes(batch):
    entries = defaultdict(list)
    q = batch["request"]
    for i, a in enumerate(q["actions"]):
        if a.get("kind", "deploy") == "deploy":
            entries[a["operator_id"]].append(i)
        elif a["kind"] != "skill":
            return {}, []
    repeated = {uid: idx[1] for uid, idx in entries.items() if len(idx) == 2 and _second(q["actions"][idx[1]])}
    if not repeated or any(len(ix) > 1 and uid not in repeated for uid, ix in entries.items()):
        return {}, []
    evidence = []
    change = {}
    for uid, i in repeated.items():
        found = []
        for row in batch["runs"]:
            field = row.get("field", {})
            orders = [z for z in field.get("orders", ()) if z.get("receipt") == "已执行"]
            placed = next((z["frame"] for z in orders if z["index"] == i), None)
            if placed is None:
                continue
            # 已经按出过技能的接手人先不改。不能推断换位或延后会保住这次开技。
            if any(
                z["frame"] >= placed
                and q["actions"][z["index"]].get("operator_id") == uid
                and q["actions"][z["index"]].get("kind") == "skill"
                for z in orders
            ):
                found = []
                break
            leak = row.get("first_leak")
            if not leak:
                continue
            for e in field.get("departures", ()):
                if (
                    e["actor"] == uid
                    and e["kind"] == "operator_defeated"
                    and placed < e["frame"] < leak["frame"]
                ):
                    found.extend(_next_lock(field, uid, placed, e["frame"], leak["frame"]))
        if found:
            evidence.extend(found)
            change[uid] = i
    return change, evidence


def _strip(batch, change):
    q = deepcopy(batch["request"])
    removed = set(change.values())
    for i, a in enumerate(q["actions"]):
        if a.get("operator_id") in change and _button(a):
            removed.add(i)
    q["actions"] = [a for i, a in enumerate(q["actions"]) if i not in removed]
    return q, removed


def _select_site(group, uid, ready, tasks, rows, needed, goal, occupied, spread):
    choices = []
    end = max(t["frame"] for r in rows for t in r.get("leaks", ()))
    for s in group[uid]:
        tile = s.site.at
        if tile in occupied:
            continue
        at = vacant_frame(rows, tile, ready)
        if at >= end:
            continue
        starts = [max(at, ceil(lo)) for j in needed for _, lo, hi in s.spans[j] if hi > at and lo < end]
        if not starts:
            continue
        contact_at = min(starts)
        access = contact(s, at, tasks)
        coverage = sum(access[j] for j in needed)
        if not coverage:
            continue
        blast = _collateral(s, rows, at, contact_at)
        dist = abs(tile[0] - goal[0]) + abs(tile[1] - goal[1])
        nearest = min((abs(tile[0] - p[0]) + abs(tile[1] - p[1]) for p in occupied), default=3)
        # 比较终点两格内的交叉火力与分散站位。不得因为旧局未命中就认定新格安全。
        rank = (-blast, nearest > 1 if spread else dist <= 2, coverage, -dist, s.prior)
        choices.append((rank, at, contact_at, access, blast, s))
    return max(choices, key=lambda v: v[0], default=None)


def regroup(batch, context):
    """按从头回放的阵亡与下一发证据重排。实际转火提前、推后都须整局重验。"""
    if not context:
        return []
    change, evidence = _changes(batch)
    if not change:
        return []
    base = batch["request"]
    banks = {p[0].uid: p for p in context["banks"] if p and p[0].pick in base["squad"]}
    if set(banks) != {m["operator_id"] for m in base["squad"]}:
        return []
    rows = batch["runs"]
    tasks = context["tasks"]
    first, needed = _deficits(tasks, rows)
    if not first:
        return []
    goal = Counter(tasks[j].goal for j in first).most_common(1)[0][0]
    needed = {j for j in needed if tasks[j].goal == goal}
    turn, source, holder, following = max(evidence)
    q, removed = _strip(batch, change)
    tick = load_tables("V079").fixed_timestep()
    opts = context["board"].level["options"]
    available = list(_reserve(batch, banks, int(tick * ONE), skip=removed, tail=True))
    if not set(change) <= set(uid for uid, *_ in available):
        return []
    # 已经在守的阵地不能占用。计划替换的成员只在确实离场后的返场批次调位。
    free = {entry[0] for entry in available}
    occupied = {
        (a["row"], a["col"])
        for a in q["actions"]
        if a.get("kind", "deploy") == "deploy" and a["operator_id"] not in free
    }
    pending = [item for item in available if item[2] <= turn + 1]
    late = [item for item in available if item[2] > turn + 1]
    late.sort(key=lambda item: (item[2], item[3], item[0]))
    pending.sort(key=lambda item: (item[3], item[2], item[0]))
    plans = []
    for name, replace, spread in [("cost", True, False), ("keep", False, False), ("wide", True, True)]:
        taken = set(occupied)
        funds = list(_funds(batch, banks, opts, tick, skip=removed))
        if not funds:
            break
        early = pending[: len(change)] if replace else [item for item in pending if item[0] in change]
        members = []
        for uid, death, ready, price, charge in early + late:
            if price > opts["maxCost"]:
                continue
            at = max(turn + 1, ready, max(b.earliest(price) for b in funds))
            opt = _select_site(banks, uid, at, tasks, rows, needed, goal, taken, spread)
            if not opt:
                continue
            _, at, contact_at, access, blast, station = opt
            taken.add(station.site.at)
            for budget in funds:
                budget.spend(at, price)
            members.append(Return(station, at, price, death, charge, contact_at, blast, access))
        if not members:
            continue
        revised, why = _commands(dict(request=q), members, cast=True, immediate=True)
        note = (
            f"{source} 命中 {holder} 致其退场，原局 F{turn} 改锁 {following}。"
            "以这一发的旧抬手帧作下限，返场后技力就绪即开。转火只是预估，复核新局的下一发。"
        )
        plans.append(("regroup_" + name, revised, note + why))
    return plans
