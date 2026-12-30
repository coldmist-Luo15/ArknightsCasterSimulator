"""从同一合约的既有整局输入中取开局，保留目标队伍与后续操作。"""

from collections import defaultdict
from copy import deepcopy
from itertools import groupby, pairwise

from tools.axis_compare import environment
from tools.axis_solve import audit_options
from tools.eval_seeds import fingerprint


def _boundaries(actions):
    """按整帧处理。简单边界只用于提名，不能据此认定费用、出手和存活相同。"""
    live = {}
    per_actor = defaultdict(list)
    for frame, group in groupby(actions, key=lambda a: a["frame"]):
        for a in group:
            uid = a["operator_id"]
            kind = a.get("kind", "deploy")
            per_actor[uid].append(kind)
            if kind == "deploy":
                live[uid] = (a["row"], a["col"])
            elif kind == "withdraw":
                live.pop(uid, None)
        progress = tuple(sorted((uid, tuple(kinds)) for uid, kinds in per_actor.items()))
        yield progress, (frame, dict(live))


def _guard_suffix(orders, count, live):
    """同一批仍在场的人接回旧轴时，开技回转和卡尔顿落格可能不同。

    观察窗口止于下一次同类指令或离场前，不能抢后一次的技能。
    保留连携的中继和吟唱整组操作，避免只改关联按键中的第一手。
    """
    actions = deepcopy(orders)
    actors = set(live)
    linked = {
        a["operator_id"]
        for a in actions[count:]
        if a.get("kind") in ("relay_withdraw", "relay_deploy", "chant_stop")
    }
    adjusted = []
    for index in range(count, len(actions)):
        a = actions[index]
        uid = a["operator_id"]
        if uid not in actors:
            continue
        kind = a.get("kind", "deploy")
        if kind in ("deploy", "withdraw"):
            actors.discard(uid)
            continue
        if uid in linked or a.get("phase", "after_tick") != "after_tick":
            continue
        if kind == "skill":
            tests = [dict(type="sp_ready", actor=uid)]
        elif kind == "servant_withdraw":
            tests = [dict(type="summon_at", actor=uid, row=a["row"], col=a["col"])]
        else:
            continue
        next_order = next(
            (
                b["frame"]
                for b in actions[index + 1 :]
                if b["operator_id"] == uid
                and b.get("kind", "deploy") in (kind, "withdraw", "deploy", "skill")
            ),
            None,
        )
        start = a["frame"]
        if next_order is not None and next_order <= start:
            continue
        rule = dict(start=start, delay=0, all=tests)
        if next_order is not None:
            rule["end"] = next_order - 1
        a["when"] = rule
        adjusted.append(index)
    return actions, adjusted


def openings(target, history):
    """只读同版同约且已具体化的按法。不同种子一律用目标请求重跑。"""
    target, history = map(audit_options, (target, history))
    if environment(target) != environment(history):
        raise ValueError("开局参照与目标的关卡、词条或环境约束不同")
    old = history["actions"]
    current = target["actions"]
    for actions in (old, current):
        if any("when" in a for a in actions):
            raise ValueError("开局衔接需要已实收的操作序列，请先导出完整回放的输入")
        if any(a["frame"] > b["frame"] for a, b in pairwise(actions)):
            raise ValueError("开局衔接的实收请求须按帧排列")
    ours = {u["operator_id"]: u for u in target["squad"]}
    theirs = {u["operator_id"]: u for u in history["squad"]}
    seen = {fingerprint(current)}
    # 先按每名干员实际操作的次序对齐，再核两边的交接帧。
    # 仅按同一时刻的在场名单拼接，会二次发动已用技能，或吞掉原先提前撤退的一手。
    target_steps = dict(_boundaries(current))
    fixed = []
    watched = []
    for progress, (at, same_source) in _boundaries(old):
        if progress not in target_steps or not same_source:
            continue
        cursor, same_target = target_steps[progress]
        if same_target.keys() != same_source.keys():
            continue
        prefix = [a for a in old if a["frame"] <= at]
        suffix = [a for a in current if a["frame"] > cursor]
        if not suffix:
            break
        if suffix[0]["frame"] <= at:
            continue
        actors = {a["operator_id"] for a in prefix}
        if any(theirs.get(uid) != ours.get(uid) for uid in actors):
            break
        new = prefix + suffix
        digest = fingerprint(new)
        if digest in seen:
            continue
        seen.add(digest)
        q = deepcopy(target)
        q["actions"] = deepcopy(new)
        moved = sorted(uid for uid in same_target if same_source[uid] != same_target[uid])
        row = dict(
            frame=at,
            target_frame=cursor,
            count=len(prefix),
            resume=suffix[0]["frame"],
            changed_tiles=moved,
            guarded=[],
            request=q,
        )
        fixed.append(row)
        changed, guarded = _guard_suffix(new, len(prefix), same_source)
        if guarded and fingerprint(changed) not in seen:
            seen.add(fingerprint(changed))
            watched.append(dict(row, guarded=guarded, request=dict(q, actions=changed)))
    # 先提供最晚且完整的交接，以便小预算也能比较原时序与观察条件。
    for row in reversed(fixed):
        yield row
        yield from (w for w in watched if w["count"] == row["count"])
