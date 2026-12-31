"""Use observed Mystic Caster charges to test different skill starts in ordinary stages."""

from copy import deepcopy

from arkengine.action_timeline import MYSTIC_OPERATORS, stored_energy

from .axis_tactics import _changeable


def storage_watch(actions):
    """Watch only an unambiguous opening with the standard ready or contact instructions."""
    result = {}
    for i, a in enumerate(actions):
        uid = a.get("operator_id")
        if uid not in MYSTIC_OPERATORS or uid in result or a.get("kind") != "skill":
            continue
        own = [k for k, item in enumerate(actions) if item.get("operator_id") == uid]
        if sum(actions[k].get("kind", "deploy") == "deploy" for k in own) != 1 or i != next(
            k for k in own if actions[k].get("kind") == "skill"
        ):
            continue
        rule = a.get("when", {})
        simple = (
            set(rule) == {"start", "delay", "all"}
            and rule["start"] in (0, 1)
            and rule["delay"] == 0
            and rule["all"] == [dict(type="sp_ready", actor=uid)]
        )
        if a.get("phase", "after_tick") != "after_tick" or not (_changeable(a, uid) or simple):
            continue
        if any(k > i and actions[k].get("kind") == "skill" and not _changeable(actions[k], uid) for k in own):
            continue
        result[uid] = dict(index=i, ready={}, peak=0)
    return result


def observe_storage(trace, battle, frame, receipts):
    for uid, rec in trace.items():
        if uid not in battle.orders.placed:
            continue
        count = stored_energy(battle, uid)
        if count is None:
            continue
        rec["peak"] = max(rec["peak"], count)
        pressed = receipts.get(rec["index"])
        if pressed is None or frame <= pressed:
            rec["prior_peak"] = max(rec.get("prior_peak", 0), count)
        state = battle.external_sp_gauge(frame, uid)
        if state and not state[1] and state[0].points >= state[0].cost and not battle.stunned(uid, frame):
            rec["ready"].setdefault(count, frame)
        if frame == receipts.get(rec["index"]):
            rec["at_press"] = count


def storage_proposals(q, board, trace, row):
    receipts = {d["index"]: d for d in row.get("axis_decisions", ())}
    for uid, rec in trace.get("storage", {}).items():
        i = rec["index"]
        decision = receipts.get(i, {})
        if decision.get("status") not in ("waiting", "triggered", "fixed") or not rec["peak"]:
            continue
        frame = decision.get("frame")
        when = q["actions"][i]["when"]
        was_simple = len(when["all"]) == 1
        # A ready-only button may be accepted before the observer's first unlocked tick.
        # Use a later observed stock as a hypothesis, never as future information for the action.
        current = rec.get("at_press", 0)
        prior = [v for v, f in rec["ready"].items() if v > 0 and (frame is None or f < frame)]
        if not prior and not was_simple:
            continue
        if was_simple:
            threshold = max(1, current + 1)
            # S2/S3 may accelerate storage. Only try a larger jump already reached before activation.
            levels = [threshold, rec.get("prior_peak", 0)]
        else:
            levels = [max(prior), min(prior)]
        for value in dict.fromkeys(levels):
            if value > rec["peak"] or (was_simple and value <= current):
                continue
            candidate = deepcopy(q)
            checks = [
                dict(type="sp_ready", actor=uid),
                dict(type="not_stunned", actor=uid),
                dict(type="stored_energy", actor=uid, value=value),
            ]
            candidate["actions"][i]["when"] = dict(start=when["start"], delay=0, all=checks)
            when_ready = rec["ready"].get(value)
            evidence = (
                f"原轴 F{when_ready} 技力已够，存有 {value} 份能量。"
                if when_ready is not None
                else f"首漏前最多观察到 {rec['peak']} 份能量，需重放验证是否赶得上。"
            )
            why = f"{board.names[uid]}{evidence}第 {i + 1} 手试等技力和 {value} 份储能，保留其他操作，同组整局比较。"
            yield f"storage_{i}_{value}", candidate, why


def normal_controls(q, trace, options, storage):
    """Separate an idle energy gate from the actual cost of using a manual skill."""
    for uid, rec in trace.get("storage", {}).items():
        i = rec["index"]
        if not any(name.startswith(f"storage_{i}_") for name, _, _ in storage):
            continue
        if sum(a.get("kind") == "skill" and a["operator_id"] == uid for a in q["actions"]) != 1:
            continue
        variant = deepcopy(q)
        variant["actions"].pop(i)
        note = f"去掉第 {i + 1} 手，仅保留该干员普攻和储能，核对未开技本身对整局的影响。"
        yield f"normal_{i}", variant, note
        for name, other, _ in options:
            if name != "return" or q["squad"] != other["squad"]:
                continue
            extra = [a for a in other["actions"] if a not in q["actions"]]
            if len(extra) != 1 or extra[0].get("kind") != "deploy" or extra[0].get("operator_id") != uid:
                continue
            if [a for a in other["actions"] if a not in extra] != q["actions"]:
                continue
            combined = deepcopy(other)
            combined["actions"].remove(q["actions"][i])
            yield f"normal_return_{i}", combined, note + "另在同一条件下返场，逐局和单改返场对照。"
