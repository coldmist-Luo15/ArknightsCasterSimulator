"""用低档回放预测断点，用实际过格和选靶反推操作窗口。"""
from collections import defaultdict


def forecast(low, high, replay, enemy):
    """Only the LOW battle has run. Read HIGH configuration without advancing its battle."""
    from arkengine.natural_cost import NaturalCostClock
    from arkengine.opening_scene import PinnedTables
    from arkengine.recal_scene import load_recal_scene

    tables = PinnedTables()
    scenes = [load_recal_scene(tables, req["stage_id"], req["recal_rune_ids"]) for req in (low, high)]
    old, new = scenes
    if new.recal.score <= old.recal.score:
        raise ValueError("第二份请求的已选分数须高于第一份")
    options = new.level["options"]
    candidates = []
    limits = []
    events = replay["events"]
    if len(high["squad"]) > new.recal.squad_limit:
        candidates.append(dict(frame=0, reason="squad_limit", required=len(high["squad"]), available=new.recal.squad_limit))
    price_rules = {"char_cost_mul", "char_attribute_add", "char_attribute_mul", "char_attribute_additive_mul"}
    def costs(scene):
        return [row for row in scene.recal.char_modifiers if row[0] in price_rules and
                (row[0] == "char_cost_mul" or "cost" in row[2])]
    if costs(old) == costs(new):
        clock = NaturalCostClock(options["costIncreaseTime"], tables.fixed_timestep(),
                                 high.get("clock", {}).get("cost_model", "native_q32"))
        dp, cap = options["initialCost"], options["maxCost"]
        by_frame = defaultdict(list)
        for event in events:
            if event["kind"] in ("device_cost", "deploy", "deploy_rejected", "player_input"):
                by_frame[event["frame"]].append(event)
        for frame in range(replay["through_frame"] + 1):
            if dp < cap:
                dp = min(cap, dp + clock.advance(frame))
            blocked = False
            for event in by_frame.get(frame, ()):
                if event["kind"] == "device_cost":
                    if event["cost_after"] == 0 and dp != event["cost_before"]:
                        limits.append(f"F{frame} 装置扣费触底，后续费用未外推")
                        blocked = True
                        break
                    dp = max(0, dp + event["cost_after"] - event["cost_before"])
                    continue
                if event["kind"] == "deploy":
                    if event["paid"] > dp:
                        candidates.append(dict(frame=frame, operator_id=event["operator_id"], reason="insufficient_dp",
                                               required=event["paid"], available=dp))
                        blocked = True
                        break
                    dp -= event["paid"]
                    continue
                if event["kind"] == "deploy_rejected":
                    if event["reason"] == "insufficient_dp" and dp >= event["cost"]:
                        limits.append(f"F{frame} 原本被拒的部署已够费，后续需重算")
                        blocked = True
                        break
                    continue
                action = event["action"]
                if action.get("kind", "deploy") == "deploy":
                    continue
                delta = event["dp_after"] - event["dp_before"]
                if action.get("kind") == "withdraw" and event["dp_after"] == cap and dp != event["dp_before"]:
                    limits.append(f"F{frame} 返费封顶，后续费用未外推")
                    blocked = True
                    break
                dp = max(0, min(cap, dp + delta))
            if blocked:
                break
    else:
        limits.append("卡费规则改变，不能沿用低档实付价格")
    spawn = next((e for e in events if e["kind"] == "spawn" and e.get("target") == enemy), None)
    if spawn and spawn["enemy"] in new.enemies:
        def max_hp(scene):
            return scene.enemies[spawn["enemy"]]["attributes"]["maxHp"]["m_value"]
        def immune(scene, attr):
            return scene.enemies[spawn["enemy"]]["attributes"].get(attr, {}).get("m_value", False)
        for state, attr in (("stunned", "stunImmune"), ("frozen", "frozenImmune"), ("feared", "fearedImmune")):
            if immune(new, attr) and not immune(old, attr):
                first = next((e for e in events if e["kind"] == "enemy_control_state"
                              and e.get("target") == enemy and e.get(state)), None)
                if first:
                    candidates.append(dict(frame=first["frame"], reason="control_immunity", target=enemy, control=state))
        hp = max_hp(new)
        if hp > max_hp(old):
            packets = [e for e in events if e.get("receiver", e.get("target")) == enemy
                       and isinstance(e.get("damage"), (int, float)) and "hp_after" in e]
            death = next((e for e in events if e["kind"] == "enemy_killed" and e.get("target") == enemy), None)
            if death and packets:
                damage = sum(e["damage"] for e in packets if e["frame"] <= death["frame"])
                if damage < hp:
                    candidates.append(dict(frame=death["frame"], reason="survives_old_kill", target=enemy,
                                           required=hp, recorded_damage=damage, conditional_gap=hp-damage))
    candidates.sort(key=lambda p: p["frame"])
    return dict(low_score=old.recal.score, high_score=new.recal.score, first=candidates[0] if candidates else None,
                candidates=candidates, limits=limits,
                basis="高档只读配置。费用沿用旧轴成功输入和装置收支，血量按已记录的原伤害包估算。其他词条、索敌、治疗和行动变化仍可能更早使旧轴失效。")


def verify_forecast(prediction, replay):
    results = []
    for p in prediction["candidates"]:
        f = p["frame"]
        if f > replay["through_frame"]:
            status = "unreached"
        elif p["reason"] == "insufficient_dp":
            matches = [e for e in replay["events"] if e["frame"] == f and e.get("operator_id") == p["operator_id"]]
            status = "confirmed" if any(e["kind"] == "deploy_rejected" and e["reason"] == p["reason"] for e in matches) else "not_confirmed"
        elif p["reason"] == "survives_old_kill":
            events = [e for e in replay["events"] if e.get("target") == p["target"] and e["frame"] <= f]
            if any(e["kind"] == "enemy_killed" for e in events):
                status = "not_confirmed"
            elif any(e["kind"] == "enemy_escaped" for e in events):
                status = "target_left"
            elif any(e["kind"] == "spawn" for e in events):
                status = "confirmed"
            else:
                status = "unobserved"
        elif p["reason"] == "control_immunity":
            events = [e for e in replay["events"] if e.get("target") == p["target"] and e["frame"] <= f]
            states = [e for e in events if e["kind"] == "enemy_control_state"]
            if not states or any(e["kind"] in ("enemy_killed", "enemy_escaped") for e in events):
                status = "unobserved"
            else:
                status = "not_confirmed" if states[-1][p["control"]] else "consistent"
        else:
            status = "not_confirmed"
        results.append(dict(prediction=p, status=status))
    return results


def backplan(replay, enemy, goal):
    """Invert measured cell occupancy into input windows for one specified enemy event."""
    cell, kind = goal["cell"], goal["kind"]
    if not isinstance(cell, list) or len(cell) != 2 or any(type(x) is not int for x in cell):
        raise ValueError("目标 cell 需要 [行, 列]")
    lead = goal["lead_frames"]
    if type(lead) is not int or lead < 0 or not isinstance(kind, str) or not kind:
        raise ValueError("需要目标事件 kind 和非负整数 lead_frames")
    deadline = goal.get("deadline", replay["through_frame"])
    if type(deadline) is not int or deadline < 0:
        raise ValueError("deadline 需要非负整数帧")
    if enemy not in replay.get("traced_enemy_ids", ()):
        return dict(status="no_cell_trace", windows=[], achieved=None, proposals=[])
    actor = goal.get("operator_id")
    ally = goal.get("locked_ally")
    seen, hits, windows, rivals = False, [], [], []
    stop = min(deadline, replay["through_frame"])
    start = None
    terminal = False
    for e in replay["events"]:
        f = e["frame"]
        if f > stop:
            break
        targets = e.get("targets")
        targets = targets if isinstance(targets, (list, tuple)) else []
        if e["kind"] == "enemy_cell" and e.get("target") == enemy:
            seen = True
            at_goal = e["cell"] is not None and list(e["cell"]) == cell
            if start is not None and not at_goal:
                windows.append((start, f - 1))
                start = None
            if at_goal and start is None:
                start = f
        if start is not None:
            received = e.get("receiver", e.get("target")) == enemy or enemy in targets
            outgoing = e.get("source") == enemy
            if e["kind"] == kind and (not actor or e.get("operator_id") == actor):
                allied_target = ally in targets or e.get("target") == ally or e.get("operator_id") == ally
                if (outgoing and allied_target if ally else received or outgoing):
                    hits.append(f)
                elif (actor or (ally and outgoing)) and (e.get("target") or targets):
                    rivals.append(dict(frame=f, targets=targets or [e["target"]]))
        if e.get("target") == enemy and e["kind"] in ("enemy_escaped", "enemy_killed"):
            terminal = True
            if start is not None:
                windows.append((start, f))
                start = None
    if start is not None:
        windows.append((start, stop))
    projected = []
    for a, b in windows:
        if b >= a:
            projected.append(dict(effect_frames=[a, b], input_frames=[max(0, a-lead), b-lead] if b >= lead else None))
    proposals = []
    if rivals:
        first = rivals[0]
        options = []
        if not ally:
            for event in replay["events"]:
                uid = event.get("operator_id")
                receiver = event.get("receiver", event.get("target"))
                if (uid and uid != actor and receiver in first["targets"] and
                        (event.get("damage", 0) > 0 or event.get("damage_q32", 0) > 0)):
                    options.append(dict(operator_id=uid, action=event["kind"], target=receiver, frame=event["frame"]))
                    break
        proposals.append(dict(setup="让预定接招者在锁定前可选，核对原目标的仇恨" if ally else "在主力索敌前清开竞争目标，并核对其实际优先级",
                              setup_by_frame=first["frame"], evidence=first, observed_helper_hits=options,
                              followup="等实际锁定预定接招者后执行后手" if ally else "在可行窗口内让主力重新索敌"))
    rejections = [e for e in replay["events"] if actor and e.get("operator_id") == actor
                  and e["kind"].endswith("_rejected") and e["frame"] <= stop]
    if rejections and projected:
        e = rejections[-1]
        proposals.append(dict(setup="先解决这次输入失败的条件", reason=e.get("reason"), frame=e["frame"],
                              followup="把出手安排在能命中指定格的操作窗口，复查技力和费用"))
    if not hits and projected and not proposals:
        window = next((w for w in projected if w["input_frames"] is not None), None)
        if window:
            proposals.append(dict(setup="在操作窗口前准备接招干员及其可选条件" if ally else "在操作窗口前落实来源的部署与技力，并让指定敌人可选",
                                  operator_id=actor, locked_ally=ally, input_frames=window["input_frames"],
                                  followup=f"在目标格观察 {kind}，复查后续命中或接控", effect_frames=window["effect_frames"]))
    finished = replay.get("stop") in ("stage_defeat", "stage_victory_projected")
    complete = terminal or finished or ("deadline" in goal and stop == deadline)
    achieved = True if hits else False if complete else None
    return dict(status="observed" if seen else "instance_not_seen", achieved=achieved, matches=hits,
                windows=projected, lead_frames=lead, proposals=proposals)
