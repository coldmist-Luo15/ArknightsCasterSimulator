"""按首漏的实际受伤记录重试同一技能的模组和首次释放机会。"""

from copy import deepcopy

from tools.axis_compare import pair


def _alternatives(context, pick, place):
    """Only change the equipment within the stations certified for this solve."""
    saved = {k: v for k, v in pick.items() if k != "module"}
    seen = {pick.get("module")}
    for bank in context.get("banks", ()):
        if not bank:
            continue
        alt = bank[0].pick
        module = alt.get("module")
        if not module or module in seen or saved != {k: v for k, v in alt.items() if k != "module"}:
            continue
        if not any(
            s.site.at == (place["row"], place["col"]) and s.site.direction == place["direction"] for s in bank
        ):
            continue
        seen.add(module)
        yield alt


def _first_button(actions, uid, decisions, last):
    # Only rewrite a generated first contact, without replacing a manual clock or another condition.
    for i, a in enumerate(actions):
        if a.get("operator_id") != uid or a.get("kind") != "skill":
            continue
        rule = a.get("when", {})
        tests = rule.get("all", ())
        if (
            set(rule) - {"start", "delay", "all", "stable_frames"}
            or rule.get("start") != 0
            or rule.get("delay") != 0
            or len(tests) != 2
            or tests[0] != dict(type="sp_ready", actor=uid)
            or tests[1]["type"] != "enemy_at"
            or a.get("phase", "after_tick") != "after_tick"
        ):
            return
        record = decisions.get(i, {})
        if record.get("status") == "waiting" or (
            record.get("status") == "triggered" and record.get("frame", 0) > last
        ):
            return i
        return


def finishing_options(batch, context, meta):
    """Generate crossed controls for the largest contributor still within one observed packet."""
    focus = meta.get("focus", {})
    key, hp = focus.get("target"), focus.get("hp")
    if not context or not key or not hp or hp <= 0 or not meta.get("sample"):
        return []
    row = next((r for r in batch["runs"] if tuple(pair(r)) == tuple(meta["sample"])), None)
    if not row:
        return []
    trace = meta.get("trace", {})
    q = batch["request"]
    actions = q["actions"]
    decisions = {d["index"]: d for d in row.get("axis_decisions", ())}
    hits = {}
    for h in trace.get("exchange", {}).get("hits", ()):
        if h.get("target") == key and 0 < h.get("damage", 0) and h["frame"] <= focus["until"]:
            hits.setdefault(h["actor"], []).append(h)
    ranked = sorted(hits, key=lambda k: (-sum(h["damage"] for h in hits[k]), k))
    for uid in ranked:
        peak = max(h["damage"] for h in hits[uid])
        if hp > peak:
            continue
        entries = [
            (i, a)
            for i, a in enumerate(actions)
            if a.get("operator_id") == uid and a.get("kind", "deploy") == "deploy"
        ]
        if len(entries) != 1:
            continue
        i, place = entries[0]
        seats = [(j, p) for j, p in enumerate(q["squad"]) if p.get("operator_id") == uid]
        if len(seats) != 1:
            continue
        seat, pick = seats[0]
        original = pick.get("module")
        swaps = list(_alternatives(context, pick, place))
        last = max(h["frame"] for h in hits[uid])
        windows = trace.get("skill_ready", {})
        ready = windows.get(i, windows.get(str(i), ()))
        button = _first_button(actions, uid, decisions, last) if any(lo <= last for lo, hi in ready) else None
        if not swaps and button is None:
            continue
        why = (
            f"首漏 {key} 余 {hp:.2f}，{uid} 在 F{last} 及以前命中 {len(hits[uid])} 次，"
            f"最大一段 {peak:g}。保留全队站位、技能和练度，逐局比较补杀与后段丢失。"
        )
        options = []

        def propose(alt, early):
            v = deepcopy(q)
            stem = "finish_" + str(i)
            reason = why
            if alt:
                v["squad"][seat] = deepcopy(alt)
                stem += "_" + alt["module"]
                reason += f"用同级 {alt['module']} 替换 {original}。"
            if early:
                v["actions"][button]["when"]["all"][1] = dict(type="enemies_in_base_range", value=1)
                stem += "_contact"
                reason += f"第 {button + 1} 手就绪且基础射程内有可选敌人即按，保持原连续观察帧数。"
            options.append((stem, v, reason))

        if button is not None and swaps:
            propose(swaps[0], True)
        if swaps:
            propose(swaps[0], False)
        if button is not None:
            propose(None, True)
        for alt in swaps[1:]:
            propose(alt, False)
            if button is not None:
                propose(alt, True)
        return options
    return []
