"""返场交接失败时，在落地前找可见的击杀差异，验证一条现场分支。"""

from collections import Counter
from copy import deepcopy

from .axis_compare import clean
from .axis_search import verified
from .axis_tactics import _changeable, _next_entry


def _orders(row):
    return {
        d["index"]: d
        for d in row.get("axis_decisions", ())
        if d.get("receipt") == "已执行" and d.get("frame") is not None
    }


def _early(d, at):
    return d and d.get("status") == "triggered" and d.get("observed") == at - 1 and d["frame"] == at


def _fatal(row):
    """仅采用能把锁定、直击和实际阵亡归到一起的弹道。"""
    field = row.get("field", {})
    defeats = {
        (e["actor"], e["frame"]) for e in field.get("departures", ()) if e["kind"] == "operator_defeated"
    }
    hits = []
    for event in field.get("attacks", ()):
        source = event.get("source")
        for shot in event.get("releases", ()):
            victim = shot.get("target")
            hit = shot.get("hit") or {}
            death = hit.get("frame")
            if (
                source
                and victim in (event.get("targets") or ())
                and hit.get("hp_after") == 0
                and (victim, death) in defeats
                and event["frame"] <= shot["frame"] <= death
            ):
                hits.append((event["frame"], death, victim, source))
    return sorted(hits)


def _before(row, enemy, at):
    killed = row.get("killed_at", {}).get(enemy)
    return killed is not None and killed <= at


def _signals(good, bad, watch):
    """两边都已出场的敌人。所有需保护的局必须满足同一种早下条件。"""
    for enemy, born in bad.get("born_at", {}).items():
        if born > watch or any(r.get("born_at", {}).get(enemy, watch + 1) > watch for r in good):
            continue
        now = _before(bad, enemy, watch)
        if all(_before(x, enemy, watch) != now for x in good):
            yield enemy, now


def _turn(actions, row, orders, uid, at):
    # 接手人死于本次返场之后的直击，另一名在场队友稍后承受同来源致命一发。
    # 可以试在后一次敌人锁定后落地。候选必须从 F0 验证改变仇恨后的实际时序。
    hits = _fatal(row)
    leak = (row.get("first_leak") or {}).get("frame")
    if not leak or at >= leak:
        return
    for lock, death, actor, source in hits:
        if actor != uid or not at <= lock <= death < leak:
            continue
        for late, impact, holder, origin in hits:
            if origin != source or holder == uid or not death < late <= impact < leak:
                continue
            entries = [
                orders[i]["frame"]
                for i, a in enumerate(actions)
                if i in orders
                and a.get("kind", "deploy") == "deploy"
                and a.get("operator_id") == holder
                and orders[i]["frame"] <= impact
            ]
            if len(entries) != 1 or entries[0] >= at:
                continue
            yield death, source, late, holder, impact
            return


def _cooldown(request, uid):
    from arkengine.deployment import redeploy_frames
    from arkengine.fixed import ONE
    from arkengine.volley_damage import _raw_f32
    from tools.axis_native import combat_version
    from tools.placement_prior import load_profile, load_tables

    pick = next((p for p in request["squad"] if p["operator_id"] == uid), None)
    if pick is None:
        return 0
    tables = load_tables(combat_version(request))
    panel = load_profile(tables, pick)["panel_attributes"]
    return redeploy_frames(_raw_f32(panel["respawnTime"]), int(tables.fixed_timestep() * ONE))


def _close_first_tours(actions):
    """只给有第二次专用按钮的自动到格手补截止，避免两次部署共用一次按键。"""
    for uid in dict.fromkeys(a.get("operator_id") for a in actions if a.get("operator_id")):
        at = _next_entry(actions, uid)
        if not at:
            continue
        for a in actions:
            if (
                a.get("kind") == "skill"
                and a.get("operator_id") == uid
                and a["frame"] < at
                and _changeable(a, uid)
            ):
                a["when"]["end"] = at - 1


def branch_options(batch):
    if not verified(batch):
        return []
    rows = batch["runs"]
    # 优先挽救失败。如果全部关卡通过，则保护全守、诊断扣点。
    passes = [r for r in rows if r["outcome"] == "win"]
    good = passes if len(passes) < len(rows) else [r for r in rows if clean(r)]
    if not good or len(good) == len(rows):
        return []
    protected = {id(row) for row in good}
    q = batch["request"]
    actions = q["actions"]
    found = {}
    counts = Counter()
    for i, a in enumerate(actions):
        uid = a.get("operator_id")
        if not uid or a.get("kind", "deploy") != "deploy":
            continue
        at = _next_entry(actions, uid)
        if not at or at != a["frame"] or not all(_early(_orders(x).get(i), at) for x in good):
            continue
        for row in rows:
            if id(row) in protected:
                continue
            orders = _orders(row)
            if not _early(orders.get(i), at):
                continue
            for death, source, turn, holder, impact in _turn(actions, row, orders, uid, at):
                for enemy, gone in _signals(good, row, at - 1):
                    key = i, enemy, gone, turn
                    counts[key] += 1
                    found.setdefault(key, (death, source, holder, impact))
    out = []
    for key in sorted(found, key=lambda k: (-counts[k], found[k][0], k[3], k[1], k[0])):
        i, enemy, gone, turn = key
        death, source, holder, impact = found[key]
        v = deepcopy(q)
        _close_first_tours(v["actions"])
        a = v["actions"][i]
        late = deepcopy(a)
        # 早落成功后，即便落地当帧阵亡，回转也赶不上这段晚落窗口。
        # 若当时格子被占、费用或部署位不足，继续等原有条件，不盲下。
        last = a["frame"] + _cooldown(q, a["operator_id"]) - 2
        if turn > last:
            continue
        late["frame"] = turn + 1
        late["when"].update(start=turn, end=last)
        v["actions"].append(late)
        w = a["when"]
        signal = (
            dict(type="group_kills_below", targets=[enemy], value=1)
            if gone
            else dict(type="dead", target=enemy)
        )
        w["all"].append(signal)
        w["end"] = w["start"]
        v["actions"].sort(key=lambda a: a["frame"])
        condition = "未击杀" if gone else "已击杀"
        why = (
            f"原第 {i + 1} 手 {a['operator_id']} 返场，F{death} 被 {source} 击倒。原局 F{turn} 同一敌人锁定 {holder}，F{impact} 命中。"
            f"F{w['start']} 观察 {enemy}，{condition}且可落地则下一帧部署，否则 F{turn} 至 F{last} 再等费用和空位。首轮到格开技在返场前截止。"
            f"早落条件在 {len(good)} 个保护局中都成立，对照证据 {counts[key]} 局。"
            "击杀差异只是分流依据，检查两次观察的受理、转火和末波。"
        )
        out.append((f"handoff_{i}_{len(out) + 1}", v, why))
        if len(out) == 2:
            break
    return out
