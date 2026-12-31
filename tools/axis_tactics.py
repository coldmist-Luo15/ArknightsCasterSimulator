"""把实际回放中的技力、经过格与弹道转成可由现场条件触发的假设。"""

from copy import deepcopy
from itertools import combinations

from arkengine.action_timeline import LOCKS, _cell
from arkengine.attack_range import cached_box_contact, range_cells
from arkengine.fixed import ONE
from tools.axis_document import coord
from tools.axis_roster import Roster
from tools.threat_audit import attacks, hit_points


def exchange(events, focus):
    """留住锁定、离手和结算三个时点。一次攻击可有多枚弹道，不按出现顺序强行配对。"""
    key = focus["target"]
    shots = []
    locks = []
    incoming = []
    defeated = []
    hits = []
    for e in events:
        k = e.get("kind", "")
        f = e["frame"]
        if k in LOCKS:
            for actor in dict.fromkeys([e.get("target"), e.get("holder"), *(e.get("targets") or ())]):
                if actor:
                    locks.append(dict(frame=f, actor=actor, source=e.get("source")))
        if k == "operator_defeated":
            defeated.append(dict(frame=f, actor=e.get("operator_id"), dp=e.get("dp")))
        # 领域伤害、地面法术等不一定以 _hit 结尾。锁定、离手、控制和零伤事件不能当作伤害。
        source = e.get("source") or e.get("operator_id")
        damage = (
            e.get("damage_q32", 0) / ONE if isinstance(e.get("damage_q32"), (int, float)) else e.get("damage")
        )
        if e.get("target") and source and isinstance(damage, (int, float)) and damage > 0:
            hits.append(dict(frame=f, actor=source, target=e["target"], damage=round(damage, 4)))
        if e.get("target") == key or key in (e.get("targets") or ()):
            if "damage_q32" in e or "damage" in e or k.endswith(("_start", "_release", "_hit", "_lock")):
                item = dict(frame=f, source=e.get("source", e.get("operator_id")), kind=k)
                for field in ("damage", "hp_after"):
                    if isinstance(e.get(field + "_q32"), (int, float)):
                        item[field] = round(e[field + "_q32"] / ONE, 4)
                    elif isinstance(e.get(field), (int, float)):
                        item[field] = round(e[field], 4)
                shots.append(item)
        if k.startswith(
            (
                "cocktail_",
                "crossbow_",
                "enemy_attack_",
                "enemy_spell_",
                "artillery_",
                "enemy_melee_",
                "egun_",
                "cliff_",
                "bombardier_",
                "heat_vent_ally_damage",
                "blocked_enemy_hit",
            )
        ):
            incoming.append(
                dict(
                    frame=f,
                    kind=k,
                    source=e.get("source"),
                    target=e.get("holder", e.get("target", e.get("operator_id"))),
                    targets=e.get("targets"),
                    impact_frame=e.get("impact_frame"),
                    release_frame=e.get("release_frame"),
                    hp_after=hit_points(e),
                    damage=damage,
                )
            )
    return dict(
        target=key,
        shots=shots,
        locks=sorted(locks, key=lambda e: e["frame"]),
        incoming=incoming,
        defeated=defeated,
        hits=hits,
        chains=attacks(events),
    )


def _changeable(a, uid):
    """仅接替自己生成的到格条件。尊重已有的手动时机、状态分支和保费条件。"""
    rule = a.get("when", {})
    tests = rule.get("all", [])
    return (
        a.get("phase", "after_tick") == "after_tick"
        and set(rule) == {"start", "delay", "all"}
        and rule["start"] == 0
        and rule["delay"] == 0
        and len(tests) == 2
        and tests[0] == dict(type="sp_ready", actor=uid)
        and tests[1]["type"] in ("enemy_at", "enemy_in_base_range")
    )


def ready_action(action, uid, at):
    action["frame"] = at
    action["when"] = dict(start=at, delay=0, all=[dict(type="sp_ready", actor=uid)])


def _last_chance(field, uid, planned, earliest, threat):
    """原定帧晚于阵亡时，找实际打中本人的首漏敌人和致命弹的锁定帧。"""
    deaths = [
        d["frame"]
        for d in field.get("departures", ())
        if d["actor"] == uid and d["kind"] == "operator_defeated" and earliest < d["frame"] <= planned
    ]
    if len(deaths) != 1:
        return
    (death,) = deaths
    for attack in field.get("attacks", ()):
        lock = attack["frame"]
        if not earliest + 1 < lock < death:
            continue
        for shot in attack.get("releases", ()):
            blast = shot.get("blast", {}).get("hits", {}).get(uid)
            hit = blast or (shot.get("hit") if shot.get("target") == uid else None)
            if not hit or not lock <= hit["frame"] <= death:
                continue
            offender = attack.get("source")
            if offender and (offender == threat or hit["frame"] == death):
                yield (offender == threat, lock, offender), (death, shot.get("target"), hit["frame"])


def _defensive_options(q, warnings):
    by_priority = sorted(warnings.items(), key=lambda z: (-len(z[1]), not z[0][1], z[0][2], z[0][0]))
    for (i, same, lock, source), events in by_priority:
        variant = deepcopy(q)
        action = variant["actions"][i]
        actor = action["operator_id"]
        old = action["frame"]
        ready_action(action, actor, lock - 1)
        death, target, impact = events[0]
        role = "首漏敌人" if same else "阵亡帧命中的敌人"
        why = (
            f"{len(events)} 局第 {i + 1} 手原定 F{old} 已来不及。{role} {source} 在 F{lock} 锁定 {target}，"
            f"一例中 F{impact} 实际命中 {actor}，该干员 F{death} 离场。"
            f"从锁定前一帧 F{lock - 1} 起等技力，复核本发、下一发承伤和末段覆盖。"
        )
        yield f"before_lock_{i}_{lock}", variant, why


def _next_entry(actions, uid):
    """推导第二次最早可落地帧。未知逻辑用 0 标记，不跨这类轴改写按钮。"""
    own = [a for a in actions if a.get("operator_id") == uid]
    entries = [a for a in own if a.get("kind", "deploy") == "deploy"]
    if len(entries) < 2:
        return None
    if len(entries) != 2 or any(a.get("kind") == "withdraw" for a in own):
        return 0
    second = entries[1]
    at = second["frame"]
    expected = dict(
        start=at - 1,
        delay=1,
        all=[
            dict(type="deployable", actor=uid, row=second.get("row"), col=second.get("col")),
            dict(type="deployed_once", actor=uid),
        ],
    )
    if second.get("when") != expected:
        return 0
    # 只有实际成功部署两次后才可用的按钮是明确的返场预约。
    if not any(
        a.get("kind") == "skill"
        and a.get("when", {}).get("all")
        == [dict(type="deployments", actor=uid, value=2), dict(type="sp_ready", actor=uid)]
        for a in own
    ):
        return 0
    return at


def tour_options(batch):
    """对照同一个人第一次和第二次在场。只动原始的到格开技，不覆盖用户编写的状态分支。"""
    from .axis_compare import settled

    q = batch["request"]
    actions = q["actions"]
    for uid in dict.fromkeys(a["operator_id"] for a in actions if a.get("kind", "deploy") == "deploy"):
        at = _next_entry(actions, uid)
        if not at:
            continue
        second = next(
            i
            for i, a in enumerate(actions)
            if a.get("kind", "deploy") == "deploy" and a["operator_id"] == uid and a["frame"] == at
        )
        stale = {}
        missed = {}
        for row in batch["runs"]:
            if not settled(row):
                continue
            leak = row.get("first_leak")
            orders = {d["index"]: d for d in row.get("axis_decisions", ())}
            later = orders.get(second, {})
            for j, a in enumerate(actions):
                if not (
                    a.get("kind") == "skill"
                    and a.get("operator_id") == uid
                    and a["frame"] < at
                    and _changeable(a, uid)
                ):
                    continue
                command = orders.get(j, {})
                f = command.get("frame")
                if f is None:
                    continue
                if later.get("receipt") == "已执行" and later.get("frame") is not None and f >= later["frame"]:
                    if any(r["index"] == j for r in row.get("rejected", ())):
                        stale.setdefault(j, (f, later["frame"]))
                    continue
                if (
                    leak
                    and f < leak["frame"]
                    and f < at
                    and command.get("receipt") == "已执行"
                    and a["when"]["all"][1]["target"] == leak["instance"]
                ):
                    missed.setdefault(j, (f, leak["instance"], leak["frame"]))
        if not stale:
            continue
        evidence = "、".join(
            f"第 {j + 1} 手原定 F{actions[j]['frame']}，F{entry} 返场后 F{f} 被拒"
            for j, (f, entry) in sorted(stale.items())
        )
        if missed:
            note = "、".join(
                f"第 {j + 1} 手 F{f} 按出，到格条件所指的 {victim} 仍于 F{leak} 首漏"
                for j, (f, victim, leak) in sorted(missed.items())
            )
            v = deepcopy(q)
            v["actions"] = [a for j, a in enumerate(v["actions"]) if j not in missed and j not in stale]
            yield (
                f"hold_{uid}",
                v,
                (
                    f"{uid} 的{note}。{evidence}。试撤掉这些输入，给下一次到格留技。"
                    "到格不代表实际锁到，核对后续按钮、后段选靶与通关。"
                ),
            )
        v = deepcopy(q)
        for j in stale:
            v["actions"][j]["when"]["end"] = at - 1
        yield (
            f"expire_{uid}",
            v,
            (
                f"{uid} 的{evidence}。将这批旧按钮的截止设为最早返场前 F{at - 1}，"
                "保留用部署次数约束的返场按钮，核对第二轮实收与同帧冲突。"
            ),
        )


def stun_options(batch):
    """只处理真实发生的眩晕拒绝，保留原观察窗、预约和其他条件。"""
    from .axis_compare import settled

    q = batch["request"]
    candidates = {}
    for row in batch["runs"]:
        if not settled(row):
            continue
        for event in row.get("rejected", ()):
            if event.get("kind") != "skill" or event.get("reason") != "拒绝 · stunned":
                continue
            i = event["index"]
            a = q["actions"][i]
            uid = a.get("operator_id")
            w = a.get("when", {})
            tests = w.get("all", [])
            if (
                not uid
                or uid != event.get("operator_id")
                or a.get("kind") != "skill"
                or w.get("delay", 1) != 0
                or w.get("fallback", "skip") != "skip"
                or dict(type="sp_ready", actor=uid) not in tests
                or dict(type="not_stunned", actor=uid) in tests
            ):
                continue
            candidates.setdefault(i, []).append(event["frame"])
    for i, frames in sorted(candidates.items(), key=lambda v: (-len(v[1]), v[0])):
        v = deepcopy(q)
        cmd = v["actions"][i]
        uid = cmd["operator_id"]
        cmd["when"]["all"].append(dict(type="not_stunned", actor=uid))
        yield (
            f"unstunned_{i}",
            v,
            (
                f"第 {i + 1} 手 {uid} 在 {len(frames)} 局技力已满但眩晕被拒，最早 F{min(frames)}。"
                "在原窗口同时检查在场且未眩晕，不估算解除帧，核对实际按键和后续回转。"
            ),
        )


def retry_windows(batch):
    """以实际首漏之前的触发回执为准，找出落空或大幅滞后的连续开技计划。"""
    from .axis_compare import clean, settled

    q = batch["request"]
    actions = q["actions"]
    misses, warnings = {}, {}
    renewals = {
        a.get("operator_id"): _next_entry(actions, a.get("operator_id"))
        for a in actions
        if a.get("kind", "deploy") == "deploy"
    }
    for row in batch["runs"]:
        leak = row.get("first_leak")
        if not leak or not settled(row) or clean(row):
            continue
        decisions = {d["index"]: d for d in row.get("axis_decisions", ())}
        for i, a in enumerate(actions):
            uid = a.get("operator_id")
            if a.get("kind") != "skill" or not _changeable(a, uid) or i not in decisions:
                continue
            d = decisions[i]
            limit = renewals.get(uid)
            if limit is not None and (a["frame"] >= limit or (d.get("frame") or 0) >= limit):
                continue
            # 不提前处理费用、部署位或前置操作尚未完成的问题。
            if not any(
                p.get("kind", "deploy") == "deploy"
                and p.get("operator_id") == uid
                and (f := decisions.get(j, {}).get("frame")) is not None
                and f < leak["frame"]
                for j, p in enumerate(actions)
            ):
                continue
            at = d.get("frame")
            if at is None and d.get("status") in ("waiting", "skipped"):
                gap = leak["frame"] - a["frame"]
                # 不跨撤退、再部署或同一人的未解决前置技能，不据锁定对象猜溅射范围。
                own = [(j, v) for j, v in enumerate(actions) if v.get("operator_id") == uid]
                earlier = [decisions.get(j, {}).get("frame") for j, v in own if v["frame"] < a["frame"]]
                if (
                    sum(v.get("kind", "deploy") == "deploy" for _, v in own) == 1
                    and not any(v.get("kind") == "withdraw" for _, v in own)
                    and earlier
                    and all(f is not None for f in earlier)
                ):
                    for key, event in _last_chance(
                        row.get("field", {}),
                        uid,
                        min(a["frame"], leak["frame"] - 1),
                        max(earlier),
                        leak.get("instance"),
                    ):
                        warnings.setdefault((i, *key), []).append(event)
            elif at is not None and at - a["frame"] >= 30:
                gap = min(at, leak["frame"]) - a["frame"]
            else:
                continue
            # 原按钮排在首漏之后时，只能依据首漏前已经打中的弹道倒排，不生成无效的原时点催技。
            if gap <= 0:
                continue
            counts = misses.setdefault(uid, {})
            counts.setdefault(i, []).append(gap)

    yield from _defensive_options(q, warnings)

    def importance(item):
        return sum(len(v) for v in item[1].values()), sum(sum(v) for v in item[1].values())

    for uid, counts in sorted(misses.items(), key=importance, reverse=True):
        # 同一人的上一轮没按会改变下一轮是否就绪，先试一并更换，再做单手对照。
        ids = sorted(counts, key=lambda i: (-len(counts[i]), -sum(counts[i]), i))
        for selected in ([ids] if len(ids) > 1 else []) + [[i] for i in ids]:
            variant = deepcopy(q)
            evidence = []
            for i in selected:
                action = variant["actions"][i]
                ready_action(action, uid, action["frame"])
                if end := renewals.get(uid):
                    action["when"]["end"] = end - 1
                evidence.append(f"第 {i + 1} 手 F{action['frame']}（{len(counts[i])} 局）")
            name = "ready_window_" + "_".join(map(str, sorted(selected)))
            why = (
                "、".join(evidence) + "在失守局未触发或迟了一秒以上。各自从原定帧开始，"
                "首次技力就绪即按。整局检查实际受理、后续回转和其他路线。"
            )
            if end := renewals.get(uid):
                why += f"旧按钮仅等到最早返场前 F{end - 1}。"
            yield name, variant, why


def _lost_charges(q, trace, row, shapes):
    """只取死前连续保有、实际一次也没按出去的最后一段就绪窗口。"""
    actions = q["actions"]
    orders = {d["index"]: d for d in row.get("axis_decisions", ())}
    for i in shapes:
        uid = actions[i]["operator_id"]
        own = [(j, a) for j, a in enumerate(actions) if a.get("operator_id") == uid]
        if any(j != i and (a.get("kind") != "skill" or not _changeable(a, uid)) for j, a in own):
            continue
        placed = trace.get("presence", {}).get(i, ())
        windows = trace.get("skill_ready", {}).get(i, ())
        if len(placed) != 1 or not windows:
            continue
        lo, hi = windows[-1]
        if hi != placed[0][1] or not any(
            d["actor"] == uid and d["frame"] == hi + 1 for d in trace["exchange"]["defeated"]
        ):
            continue
        fired = [orders.get(j, {}).get("frame") for j, _ in own if j != i]
        if any(f is not None and f >= lo for f in fired):
            continue
        waiting = [(j, a) for j, a in own if j != i and orders.get(j, {}).get("status") == "waiting"]
        if waiting:
            j, a = min(waiting, key=lambda p: (p[1]["frame"], p[0]))
            yield j, uid, lo, hi, a["when"]["all"][1]["target"]


def healing_options(q, board, trace, row, shapes):
    """治疗依赖攻击，按缺口能容纳一次面板治疗时的实际受击拟案。"""
    if board.shared or "char_164_nightm" not in board.squad_ids:
        return
    for j, uid, lo, hi, _ in _lost_charges(q, trace, row, shapes):
        if uid != "char_164_nightm":
            continue
        roster = Roster(q, board)
        card = roster.loadout(uid, roster.record(uid))
        if card["skill"] != 1:
            continue
        bb = {v["key"]: v["value"] for v in card["skill_row"]["blackboard"]}
        panel = card["panel_attributes"]
        heal = panel["atk"] * bb["attack@heal_scale"]
        hp = panel["maxHp"]
        limit = int(100 * (hp - heal) / hp)
        if not 0 < limit < 100:
            continue
        hits = [e for e in trace["exchange"].get("incoming", ())
                if e.get("target") == uid and e["frame"] <= hi and (e.get("damage") or 0) > 0
                and 0 < (e.get("hp_after") or 0) * 100 <= limit * hp]
        if not hits:
            continue
        v = deepcopy(q)
        a = v["actions"][j]
        ready_action(a, uid, lo)
        a["frame"] = max(lo, hits[0]["frame"])
        a["when"]["all"].extend((
            dict(type="operator_hp", actor=uid, value=limit),
            dict(type="enemies_in_base_range", value=1),
            dict(type="not_stunned", actor=uid),
        ))
        v["actions"].sort(key=lambda b: b["frame"])
        why = (
            f"夜魔 F{lo}–{hi} 就绪却未按，F{hi + 1} 阵亡。按面板每次治疗 {heal:g}，生命上限 {hp:g}，"
            f"原局 F{hits[0]['frame']} 受伤后可容纳一次完整治疗。生命 ≤ {limit}% 且技力就绪、"
            "未眩晕、基础射程内有可选敌人时开技。核对下一次攻击、回血前的致命弹和后续漏敌。"
        )
        yield f"heal_on_attack_{j}", v, why


def lock_options(q, board, trace, row, shapes):
    """待命至阵亡时，把同一段技力内可见的点名转为开技信号。"""
    actors = set(board.squad_ids)
    options = []
    for j, uid, lo, hi, expected in _lost_charges(q, trace, row, shapes):
        seen = set()
        for lock in trace["exchange"].get("locks", ()):
            actor = lock["actor"]
            if actor not in actors or actor in seen or not lo <= lock["frame"] <= hi:
                continue
            # 现场只看谁被锁。若两个敌人先后锁定同一人，只能取第一发作证据。
            seen.add(actor)
            rank = (lock.get("source") != expected, actor != uid, lo - hi, lock["frame"], j)
            options.append((rank, j, uid, lo, hi, lock))
    for _, j, uid, lo, hi, lock in sorted(options, key=lambda p: p[0]):
        v = deepcopy(q)
        a = v["actions"][j]
        ready_action(a, uid, lo)
        actor = lock["actor"]
        a["when"]["all"].append(dict(type="targeted", actor=actor))
        v["actions"].sort(key=lambda b: b["frame"])
        why = (
            f"原第 {j + 1} 手一直等到{board.names[uid]} F{hi + 1} 阵亡。F{lo}–{hi} 持续就绪，"
            f"F{lock['frame']} 见 {lock.get('source') or '敌人'} 锁定{board.names[actor]}。"
            f"从 F{lo} 起，在技能就绪且{board.names[actor]}被任一敌人锁定时按。"
            "比较本发、下次转火和尾波得失。"
        )
        yield f"lock_skill_{j}_{actor}", v, why


def idle_skill_options(q, board, trace, shapes):
    """在失守前确有技力窗口，但整条轴都没给这个人留按钮。"""
    roster = Roster(q, board)
    actions = q["actions"]
    choices = []
    for i in shapes:
        a = actions[i]
        uid = a["operator_id"]
        if any(j != i and v.get("operator_id") == uid for j, v in enumerate(actions)):
            continue
        windows = trace.get("skill_ready", {}).get(i)
        placed = trace.get("presence", {}).get(i)
        if not windows or not placed or len(placed) != 1:
            continue
        card = roster.loadout(uid, roster.record(uid))
        if (card.get("skill_row") or {}).get("skillType") != "MANUAL":
            continue
        entered = placed[0][0]
        lo, hi = windows[0]
        if not entered <= lo <= hi <= placed[0][1]:
            continue
        # 少一名队友可能令入场提前整张卡的费用。分别试实际就绪和
        # 维持原计划的蓄力时长，后者不会把原本留给下一波的技能一律提前。
        scheduled = a["frame"] + lo - entered
        if lo < scheduled <= hi:
            choices.append((True, hi - lo, i, scheduled, card["name"], entered, lo, hi))
        choices.append((False, hi - lo, i, lo, card["name"], entered, lo, hi))
    for planned, _, i, at, name, entry, lo, hi in sorted(choices, key=lambda v: (not v[0], -v[1], v[2])):
        uid = actions[i]["operator_id"]
        cmd = dict(kind="skill", operator_id=uid)
        ready_action(cmd, uid, at)
        variant = deepcopy(q)
        variant["actions"].append(cmd)
        variant["actions"].sort(key=lambda v: v["frame"])
        how = "按原定部署帧加上本局实际蓄力时长" if planned else "按本局首次就绪帧"
        why = (
            f"{name} F{entry} 已进场，F{lo} 到 F{hi} 观察到可开技，原轴没有该干员的技能输入。"
            f"{how}，从 F{at} 起等实际就绪。核对本人、接手人和后段，不假定能直击首漏。"
        )
        yield f"restore_skill_{i}_{at}", variant, why


def _cycle_gap(skill):
    """仅自然恢复、定长手动技能。表内时长是提案依据，实际触发仍须等技力。"""
    from math import ceil

    data = skill.get("spData") or {}
    if (
        skill.get("skillType") != "MANUAL"
        or skill.get("duration", 0) <= 0
        or data.get("spType") != "INCREASE_WITH_TIME"
        or data.get("increment", 0) <= 0
        or data.get("spCost", 0) <= 0
        or data.get("maxChargeTime", 1) != 1
    ):
        return None
    return ceil(30 * skill["duration"]) + ceil(30 * data["spCost"] / data["increment"])


def cycle_options(q, board, trace, row, shapes):
    """实际按过一轮后，若下一次连续就绪足够长，尝试多开一次，不删末轮预约。"""
    from arkengine.caster_catalog import AMIYA

    from .axis_chant import MARCIL

    roster = Roster(q, board)
    actions = q["actions"]
    heard = {
        d["index"]: d["frame"]
        for d in row.get("axis_decisions", ())
        if d.get("receipt") == "已执行" and d.get("frame") is not None
    }
    choices = []
    for i in shapes:
        a = actions[i]
        uid = a["operator_id"]
        if uid in (AMIYA, MARCIL) or not _can_move(a):
            continue
        windows = trace.get("skill_ready", {}).get(i, [])
        presence = trace.get("presence", {}).get(i, [])
        if len(presence) != 1 or not windows:
            continue
        own = [j for j, k in enumerate(actions) if j != i and k.get("operator_id") == uid]
        if len(own) < 2 or any(
            actions[j].get("kind") != "skill" or not _changeable(actions[j], uid) for j in own
        ):
            continue
        card = roster.loadout(uid, roster.record(uid))
        gap = _cycle_gap(card.get("skill_row") or {})
        if not gap:
            continue
        entered, departed = presence[0]
        for lo, hi in windows:
            if not entered <= lo < hi <= departed or hi - lo <= gap:
                continue
            past = [j for j in own if actions[j]["frame"] < lo]
            future = [j for j in own if actions[j]["frame"] >= lo]
            if not past or not future or not all(entered <= heard.get(j, -1) < lo for j in past):
                continue
            if any(heard.get(j, hi) < hi for j in future):
                continue
            # 给后续预约留出表内回转和一个边界帧，技力迟到就放弃新增手。
            end = min(hi - gap - 1, min(actions[j]["frame"] for j in future) - 1)
            if end >= lo:
                choices.append((end - lo, i, card["name"], lo, end, hi, gap))
    for _, i, name, lo, end, hi, gap in sorted(choices, key=lambda v: (-v[0], v[1], v[3])):
        uid = actions[i]["operator_id"]
        extra = dict(kind="skill", operator_id=uid)
        ready_action(extra, uid, lo)
        extra["when"]["end"] = end
        variant = deepcopy(q)
        variant["actions"].append(extra)
        variant["actions"].sort(key=lambda c: c["frame"])
        why = (
            f"{name}已开过一轮，F{lo} 到 F{hi} 持续就绪。按持续和回转约 {gap} 帧倒推，"
            f"F{lo} 至 F{end} 见技力可用再加开一次，保留后续到格预约。整局核对实收和末轮。"
        )
        yield f"cycle_{i}_{lo}", variant, why


def _skill_mask(board, card, deploy, ordinary):
    """Return an activation opportunity, not an assertion of the actual target."""
    from .placement_geometry import purpose

    if purpose(card) == "global_safe":
        return None
    if card.get("skill_range"):
        grid = board.scene.level["mapData"]["map"]
        return frozenset(range_cells(card["skill_range"], deploy, len(grid), len(grid[0])))
    return ordinary


def _casting(q, board, focus, trace, row, shapes, paths):
    roster = Roster(q, board)
    actions = q["actions"]
    actual = {d["index"]: d.get("frame") for d in row.get("axis_decisions", [])}
    chances = []
    for i, trajectory in paths.items():
        deploy = actions[i]
        uid = deploy["operator_id"]
        indices = [j for j, a in enumerate(actions) if a.get("kind") == "skill" and a["operator_id"] == uid]
        if not all(_changeable(actions[j], uid) for j in indices):
            continue
        spent = [actual[j] for j in indices if actual.get(j) is not None and actual[j] <= focus["until"]]
        pending = [j for j in indices if actual.get(j) is None or actual[j] > focus["until"]]
        # Keep every later reservation. Only redirect the nearest pending
        # window of this operator, then verify whether the next charge survives.
        old = min(pending, key=lambda j: abs(actions[j]["frame"] - focus["until"]), default=None)
        card = roster.loadout(uid, roster.record(uid))
        skill = card.get("skill_row") or {}
        if skill.get("skillType") != "MANUAL":
            continue
        mask = _skill_mask(board,card,deploy,shapes[i][0][deploy["direction"]])
        ready = trace["skill_ready"].get(i, [])
        choice = next(
            (
                (f, _cell(*pos[:2]))
                for f, pos in trajectory
                if (mask is None or _cell(*pos[:2]) in mask)
                and any(lo <= f <= hi and lo > max(spent, default=-1) for lo, hi in ready)
            ),
            None,
        )
        if not choice:
            continue
        at, (r, c) = choice
        trigger = dict(type="enemy_at", target=focus["target"], row=r, col=c)
        button = dict(
            kind="skill",
            operator_id=uid,
            frame=at,
            when=dict(start=0, delay=0, all=[dict(type="sp_ready", actor=uid), trigger]),
        )
        if any(actions[j]["when"] == button["when"] for j in indices):
            continue
        # 若该格重复经过，现场条件可能在更早的一次生效，必须重新完整回放。
        variant = deepcopy(q)
        if old is not None:
            variant["actions"].pop(old)
        variant["actions"].append(button)
        variant["actions"].sort(key=lambda a: a["frame"])
        verb = "替换原本未赶上首漏的开技条件" if old is not None else "补一次开技"
        why = (
            f"{board.names[uid]}原局在 F{at} 已具备技力，目标 {focus['target']} 到 {coord(r, c)}。"
            f"{verb}，只在该目标到格且技力足时按。检查实际受理、命中和下一波的技能缺口。"
        )
        if mask is None:
            why += "首漏目标可作为全图技能的现场信号。核对实际索敌、飞行和分流。"
        chances.append((at, ("global_contact_" if mask is None else "contact_") + str(i), variant, why))
    for _, name, variant, why in sorted(chances, key=lambda x: x[:2]):
        yield name, variant, why


def _can_move(a):
    if "when" not in a:
        return True
    rule = a["when"]
    tests = rule.get("all", [])
    return bool(
        set(rule) == {"start", "delay", "all"}
        and rule["delay"] == 1
        and len(tests) in (1, 2)
        and tests[0] == dict(type="deployable", actor=a["operator_id"], row=a["row"], col=a["col"])
        and all(t["type"] in ("deployed", "deployed_once") for t in tests[1:])
    )


def _move(a, tile, direction):
    result = deepcopy(a)
    result.update(row=tile[0], col=tile[1], direction=direction)
    if "when" in result:
        result["when"]["all"][0].update(row=tile[0], col=tile[1])
    return result


def _swap(q, board, focus, trace, shapes, paths):
    """尝试两名已在场且同类部署的干员交换任务。保留费用顺序，并移动各自的部署条件。"""
    from .axis_plan import _reserved

    actions = q["actions"]
    grid = board.scene.level["mapData"]["map"]
    reserved = _reserved(actions)
    choices = []
    for left, right in combinations(paths, 2):
        a, b = actions[left], actions[right]
        if not _can_move(a) or not _can_move(b):
            continue
        if any(reserved[x["row"], x["col"]] != 1 + ("when" in x) for x in (a, b)):
            continue
        u, v = a["operator_id"], b["operator_id"]
        if any(other.get("kind") == "withdraw" and other.get("operator_id") in (u, v) for other in actions):
            continue
        replacement = []
        gain = 0
        for index, own, other in ((left, a, b), (right, b, a)):
            tile = (other["row"], other["col"])
            raw = board.t.read("excel/range_table.json")[shapes[index][1]]

            def duration(mask, index=index):
                return sum(cached_box_contact(*pos, mask) for _, pos in paths[index])

            before = duration(shapes[index][0][own["direction"]])

            def score(direction):
                a = _move(own, tile, direction)
                mask = frozenset(range_cells(raw, a, len(grid), len(grid[0])))
                return duration(mask), direction == other["direction"]

            direction = max(shapes[index][0], key=score)
            gain += score(direction)[0] - before
            replacement.append(_move(own, tile, direction))
        if gain > 0:
            choices.append((gain, left, right, replacement))
    if choices:
        gain, i, j, replacement = max(choices, key=lambda item: item[0])
        variant = deepcopy(q)
        variant["actions"][i], variant["actions"][j] = replacement
        names = [board.names[actions[idx]["operator_id"]] for idx in (i, j)]
        yield (
            "swap",
            variant,
            (
                f"{names[0]}与{names[1]}互换格位并调整朝向，部署顺序不动。"
                f"按原局路径两人合计多接触首漏目标 {gain} 帧，检验两路火力、仇恨和后续开技。"
            ),
        )


def proposals(q, board, focus, trace, row, shapes, paths, journey, vacancies):
    from .axis_chant import upgrade_options
    from .axis_followup import followup_proposals
    from .axis_relief import relief
    from .axis_retarget import retarget

    if not board.shared:
        yield from upgrade_options(q, focus)

    yield from retarget(q, board, focus, trace, row, shapes, paths, vacancies)
    yield from relief(q, board, focus, trace, shapes, journey, vacancies)
    yield from idle_skill_options(q, board, trace, shapes)
    yield from healing_options(q, board, trace, row, shapes)
    yield from lock_options(q, board, trace, row, shapes)
    yield from cycle_options(q, board, trace, row, shapes)
    yield from _casting(q, board, focus, trace, row, shapes, paths)
    yield from _swap(q, board, focus, trace, shapes, paths)
    yield from followup_proposals(q, board, trace)
