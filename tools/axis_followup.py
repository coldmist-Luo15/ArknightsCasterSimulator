"""Find a real firing opportunity when a later reservation never triggered."""

from copy import deepcopy


def waiting_orders(actions, row, focus, shapes, following):
    """Only reconsider an unused default press. Do not overwrite a successful action."""
    from .axis_tactics import _can_move, _changeable

    if not focus.get("target") or not following:
        return ()
    leaks = {e["instance"]: e["frame"] for e in row.get("leaks", ()) if e.get("instance") in following}
    if not leaks:
        return ()
    decisions = {d["index"]: d for d in row.get("axis_decisions", ())}
    plans = []
    for i in shapes:
        placement = actions[i]
        if not _can_move(placement):
            continue
        uid = placement["operator_id"]
        owned = [j for j, a in enumerate(actions) if j != i and a.get("operator_id") == uid]
        if not owned or any(
            actions[j].get("kind") != "skill" or not _changeable(actions[j], uid) for j in owned
        ):
            continue
        # A successful later press or a pending chain with a missed early
        # reservation is not an idle trailing window.
        pending = next((j for j in owned if decisions.get(j, {}).get("status") == "waiting"), None)
        if pending is None or any(
            decisions.get(j, {}).get("status") != "waiting" for j in owned if j > pending
        ):
            continue
        used = [decisions.get(j, {}) for j in owned if j < pending]
        if not used or any(d.get("receipt") != "已执行" or d.get("frame") is None for d in used):
            continue
        previous = actions[pending]["when"]["all"][1]["target"]
        reserved = {actions[j]["when"]["all"][1]["target"] for j in owned if j != pending}
        birth = row.get("born_at", {}).get(previous)
        if birth is None:
            continue
        for key, deadline in leaks.items():
            if key in reserved or birth >= deadline:
                continue  # do not spend an unseen later wave's reservation
            if actions[pending]["when"]["all"][1] == dict(type="enemy_in_base_range", target=key):
                continue
            after = max(focus["until"], max(d["frame"] for d in used))
            if after + 1 < deadline:
                plans.append(
                    dict(
                        index=pending,
                        owner=uid,
                        target=key,
                        previous=previous,
                        after=after,
                        deadline=deadline,
                    )
                )
    return tuple(plans)


def observe(order, battle, f, reader, placed):
    """The same live target check as the player action, without simulating a button."""
    if not order["after"] < f < order["deadline"]:
        return
    uid = order["owner"]
    if uid not in placed or not reader._matches(battle, f, dict(type="sp_ready", actor=uid)):
        return
    if reader.ordinary:
        if battle.stunned(uid, f) or not battle.timeline._can_request_skill(battle, f, uid, 0):
            return
    order.setdefault("ready", f)
    if not reader._matches(battle, f, dict(type="enemy_in_base_range", target=order["target"]), owner=uid):
        return
    if "first" not in order:
        order["first"] = order["last"] = f
    elif order["last"] + 1 == f:
        order["last"] = f


def followup_proposals(q, board, trace):
    options = [r for r in trace.get("later_contacts", ()) if "first" in r]
    options.sort(key=lambda r: (r["deadline"], r["first"], -r["last"], r["index"]))
    for r in options[:2]:
        i, uid, key = r["index"], r["owner"], r["target"]
        variant = deepcopy(q)
        button = variant["actions"][i]
        button["when"]["all"][1] = dict(type="enemy_in_base_range", target=key)
        button["frame"] = r["first"]
        variant["actions"].sort(key=lambda a: a["frame"])
        reason = (
            f"{board.names[uid]} 第 {i + 1} 手等 {r['previous']} 到结算未触发。"
            f"首漏后 F{r['ready']} 观察到可开技，下一只漏敌 {key} 在 F{r['first']}–{r['last']} 进入基础射程，"
            f"原局 F{r['deadline']} 离场。只把这次预约改等它入射程和技力就绪，保留后面的操作。"
            "核对原先的首漏、后续伤亡及整局结果。"
        )
        yield f"followup_{i}_{key}", variant, reason


def lost_rotation(q, index, proposed, contact, history):
    """Return a reason to try another tile. Changed skill timing can still rescue the turn."""
    uid = proposed["operator_id"]

    def layout(orders):
        return [o for o in orders if o.get("kind", "deploy") != "skill"]

    route = layout([proposed if i == index else o for i, o in enumerate(q["actions"])])
    evidence = None
    for past in history:
        old = past["request"]
        if (
            old.get("stage_id") != q.get("stage_id")
            or old["squad"] != q["squad"]
            or layout(old["actions"]) != route
        ):
            continue
        ix = next(i for i, a in enumerate(old["actions"]) if a == proposed)
        losses = []
        for row in past["runs"]:
            if row.get("outcome") != "loss" or row.get("combat_unresolved"):
                return None
            field = row.get("field", {})
            start = next(
                (
                    o["frame"]
                    for o in field.get("orders", ())
                    if o["index"] == ix and o["receipt"] == "已执行"
                ),
                None,
            )
            if start is None:
                return None
            death = next(
                (
                    o["frame"]
                    for o in field.get("departures", ())
                    if o["actor"] == uid and o["kind"] == "operator_defeated" and start < o["frame"] < contact
                ),
                None,
            )
            if death is None:
                return None
            shot = next(
                (
                    (a["source"], r["frame"])
                    for a in field.get("attacks", ())
                    for r in a.get("releases", ())
                    if r.get("target") == uid
                    and r.get("impact_frame") == death
                    and (r.get("hit") or {}).get("hp_after") == 0
                ),
                None,
            )
            losses.append(
                dict(frame=death, source=shot[0] if shot else None, release=shot[1] if shot else None)
            )
        if losses and evidence is None:
            evidence = dict(
                index=index,
                operator_id=uid,
                direction=proposed["direction"],
                contact=contact,
                earliest=min(x["frame"] for x in losses),
                latest=max(x["frame"] for x in losses),
                count=len(losses),
                example=losses[0],
                request_sha256=past.get("request_sha256"),
            )
    return evidence
