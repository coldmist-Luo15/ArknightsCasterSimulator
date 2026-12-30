"""从已部署却未观察到出手的分支生成新请求。旧局的战果不参与评分。"""

from copy import deepcopy

from arkengine.recal_scene import H5_STAGES

from .axis_chant import MARCIL, chant_window, live_windows
from .axis_compare import complete_context, settled
from .axis_search import full_series, simplify
from .axis_search_log import DIRECTIONS
from .axis_tactics import _changeable, ready_action


def inactive_deployment(q, r, *, only_idle=False):
    """单局有唯一待核成员时，以执行回执确认其唯一的部署区间。"""
    if not complete_context(r) or r.get("rejected"):
        return
    if r.get("scope_status") != "unconfirmed" or len(r.get("unconfirmed", ())) != 1:
        return
    (name,) = r["unconfirmed"]
    field = r.get("field", {})
    ids = [uid for uid, n in field.get("names", {}).items() if n == name]
    if len(ids) != 1:
        return
    (uid,) = ids
    plans = [
        (i, a)
        for i, a in enumerate(q["actions"])
        if a.get("kind", "deploy") == "deploy" and a["operator_id"] == uid
    ]
    if len(plans) != 1:
        return
    index, _ = plans[0]
    start = next(
        (
            v["frame"]
            for v in field.get("orders", ())
            if v["index"] == index and v.get("receipt") == "已执行"
        ),
        None,
    )
    if type(start) is not int or not 0 <= start < r["through_frame"]:
        return
    if only_idle:
        skills = {
            j
            for j, a in enumerate(q["actions"])
            if a.get("kind") == "skill" and a.get("operator_id") == uid
        }
        if any(c.get("actor") == uid for c in field.get("casts", ())):
            return
        if any(o.get("receipt") == "已执行" and o["index"] in skills for o in field.get("orders", ())):
            return
    end = next((v["frame"] for v in field.get("departures", ()) if v["actor"] == uid), r["through_frame"])
    if type(end) is not int or not start < end <= r["through_frame"]:
        return
    return uid, (index, start, end, name)


def inactive(batch, *, only_idle=False):
    """同批修轴只接受同一人的可定位问题，批内有拒绝时先处理拒绝。"""
    if not full_series(batch):
        return
    cases = {}
    for r in batch["runs"]:
        if r.get("rejected"):
            return
        if settled(r):
            continue
        evidence = inactive_deployment(batch["request"], r, only_idle=only_idle)
        if not evidence:
            return
        uid, interval = evidence
        cases.setdefault(uid, []).append(interval)
    if len(cases) == 1:
        (uid,) = cases
        return uid, cases[uid]


def _chant(q, context, evidence):
    index, _, _, _ = evidence[0]
    a = q["actions"][index]
    old = [v for v in q["actions"] if v.get("operator_id") == MARCIL and v.get("kind", "deploy") != "deploy"]
    if len(old) > 1 or any(v.get("kind") != "skill" for v in old):
        return []
    deploy = max(t[1] for t in evidence)
    until = min(t[2] for t in evidence)
    options = []
    for bank in context["banks"]:
        if bank[0].uid != MARCIL or bank[0].pick["skill"] != 3 or bank[0].pick not in q["squad"]:
            continue
        for station in bank:
            if station.site.at != (a["row"], a["col"]):
                continue
            window = chant_window if q["stage_id"] in H5_STAGES else live_windows
            match = window(station, deploy, context["tasks"], until=until)
            if not match:
                continue
            plan = match[0]
            changed = deepcopy(q)
            direction = station.site.direction
            changed["actions"][index]["direction"] = direction
            actions = [v for v in changed["actions"] if v not in old]
            changed["actions"] = sorted([*actions, *(row["action"] for row in match)], key=lambda v: v["frame"])
            text = (
                f"玛露西尔原格朝{DIRECTIONS[direction]}，按上局 F{until} 离场前完成最后一爆倒排。"
                + plan["timing_note"]
            )
            options.append((plan["contacts_est"], direction == a["direction"], direction, changed, text))
    return [(d, v, why) for _, _, d, v, why in sorted(options, key=lambda o: o[:3], reverse=True)]


def repairs(batches, context, config, *, require_window=False):
    for n, (h, batch) in enumerate(batches.items(), 1):
        issue = inactive(batch, only_idle=True)
        if not issue:
            continue
        uid, evidence = issue
        name = evidence[0][3]
        note = (
            f"分支 {h[:12]} 中 {len(evidence)} 局的{name}已部署但未确认出手，只取问题线索，重算整局及每人回执。"
        )
        q = batch["request"]
        timed = False
        # 先恢复原队，限制在自己生成的“就绪并到格”。既有手动、费用、延迟等条件保留。
        for i, a in enumerate(q["actions"]):
            if (
                a.get("kind") != "skill"
                or a.get("operator_id") != uid
                or not _changeable(a, uid)
                or not all(begin < a["frame"] < end for _, begin, end, _ in evidence)
            ):
                continue
            changed = deepcopy(q)
            ready_action(changed["actions"][i], uid, a["frame"])
            timed = True
            yield (
                f"repair_{n}_ready_{i}",
                changed,
                (
                    note + f"第 {i + 1} 手原定 F{a['frame']}，先保留该下限，技力足够即按。"
                    f"核对 F{min(e[2] for e in evidence)} 前是否已生效，并复查下一轮。"
                ),
            )
            break
        if not context:
            continue
        chant = _chant(q, context, evidence) if uid == MARCIL else []
        if require_window and not (timed or chant):
            # 首版已经完整结算时，不为没有可动手时点的未确认旁支抢占修正预算。
            continue
        for kind, changed, _ in simplify(q, config.get("min_operators", 1), config.get("required", ())):
            if kind == "drop_" + uid:
                yield f"repair_{n}_omit", changed, note + "去掉该成员，按剩余卡费和部署顺序重新接力。"
                break
        for direction, v, why in chant:
            yield f"repair_{n}_{direction}", v, note + why
