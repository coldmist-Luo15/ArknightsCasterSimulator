"""从实际回执倒推连续开技，保留首漏以后才出现的可操作窗口。"""

from copy import deepcopy

from arkengine.phalanx_skills import CARN


def rotations(actions, row, shapes):
    """须有一轮已成功，后续均未触发。自定义条件、上场切换和附属指令不动。"""
    from .axis_tactics import _can_move, _changeable

    receipts = {r["index"]: r for r in row.get("axis_decisions", ())}
    for i in shapes:
        deploy = actions[i]
        if not _can_move(deploy):
            continue
        uid = deploy["operator_id"]
        owned = [j for j, a in enumerate(actions) if a.get("operator_id") == uid and j != i]
        if len(owned) < 2 or any(
            actions[j].get("kind") != "skill" or not _changeable(actions[j], uid) for j in owned
        ):
            continue
        split = next((k for k, j in enumerate(owned) if receipts.get(j, {}).get("status") == "waiting"), None)
        if not split or any(receipts.get(j, {}).get("status") != "waiting" for j in owned[split:]):
            continue
        done = [receipts.get(j, {}) for j in owned[:split]]
        if any(r.get("receipt") != "已执行" or r.get("frame") is None for r in done):
            continue
        at = [r["frame"] for r in done]
        if any(a >= b for a, b in zip(at, at[1:])):
            continue
        # 仅在实收之后仍有漏敌的局里探索。不要挪用更早已完成的轮次。
        missed = [r["frame"] for r in row.get("leaks", ()) if r["frame"] > at[-1]]
        if not missed:
            continue
        yield dict(
            owner=uid,
            buttons=owned[split - 1 :],
            pressed=at[-1],
            start=at[-2] + 1 if split > 1 else 0,
            deadline=min(missed),
            last=max(missed),
        )


def observe_rotation(r, battle, f):
    """只读原战斗的当前技力。用已释放手的回执划分前后两次回转。"""
    if f < r["start"] or f == r["pressed"] or f >= r["last"]:
        return
    uid = r["owner"]
    if uid not in battle.orders.placed or battle.stunned(uid, f):
        return
    state = battle.external_sp_gauge(f, uid)
    if not state or state[1]:
        return
    gauge = state[0]
    if gauge.points < gauge.cost or not battle.timeline._can_request_skill(battle, f, uid, 0):
        return
    key = "before" if f < r["pressed"] else "after"
    r.setdefault(key, f)
    if gauge.points >= getattr(gauge, "maximum", gauge.cost):
        r.setdefault(key + "_full", f)


def rotation_proposals(q, board, trace):
    """试验提前上一手能否带动后段，也单独比较后手与等接敌。"""
    for r in trace.get("rotations", ()):
        if "before" not in r or "after" not in r:
            continue
        uid = r["owner"]
        first, *later = r["buttons"]
        # 全部试验基于同一份未改动的输入。每手仍在本局验证技力和锁定。
        tests = [
            ("ready", "sp_ready", False, True),
            ("contact", "sp_ready", True, True),
            ("next", "sp_ready", False, False),
        ]
        if uid == CARN:
            tests.append(("full", "sp_full", False, True))
        for mode, signal, contact, previous in tests:
            candidate = deepcopy(q)
            start = r["start"] if previous else r["pressed"] + 1
            for j in r["buttons"] if previous else later:
                clauses = [dict(type=signal, actor=uid)]
                if contact:
                    clauses.append(dict(type="enemies_in_base_range", value=1))
                candidate["actions"][j]["when"] = dict(start=start, delay=0, all=clauses)
            choice = {
                "ready": "上一手与后续各手均按实际就绪",
                "contact": "连同上一手改等技力及基础射程内接敌",
                "next": "保留上一手，只催后面未触发的预约",
                "full": "上一手与后续各手均等满充",
            }[mode]
            why = (
                f"{board.names[uid]} F{r['before']} 已就绪，F{r['pressed']} 实收，"
                f"下一轮 F{r['after']} 已有技力但未按，期间失守从 F{r['deadline']} 开始。"
                f"{choice}。复查此前击杀、首漏和后段，不以首轮提前判优。"
            )
            yield f"rotation_{first}_{mode}", candidate, why
