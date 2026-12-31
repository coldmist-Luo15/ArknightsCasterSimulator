"""战术报告只归属有来源的出手，并保留会影响阵容比较的条件。"""
from collections import Counter

from .caster_catalog import AMIYA, HAZE, IRIS, MORPHEUS, MORPHEUS_NAMES, PURGATORY
from .opening_scene import ordinary_fragment_anchor
from .recal_scene import ORIGINAL_H5, STAGE_ID
from .skill_recovery import LIN_DRAW_OPTIONS


SUPPORT_RULES = {"ally_uses_stage_receivers_and_supplied_combat_events",
                 "ally_receives_shield_and_damage_without_own_attack_schedule"}
SUPPLIED_EVENTS = {"ally_arts_impact", "ally_physical_impact", "ally_element_buildup"}
SCENARIO_INPUTS = ("marcil_entry_mana", "ally_arts_hits", "ally_physical_hits", "element_hits", "ally_heals", "ally_skill_starts",
                   "enemy_receiver_buffs", "buildup_before_attacks", "enemy_target_flags", "enemy_status_resistance",
                   "enemy_invisible", "tile_build_events", "incoming_hits", "eyja_deployment_seed", *LIN_DRAW_OPTIONS)
DEPLOY = {"deploy", "deployed", "deployment", "ally_deployed"}
CAST = {"skill_cast", "cast_commit", "morphs_skill_start", "volcano_cast", "chant_start"}
RELEASE = {"projectile_release", "attack_start", "attack_begin", "spell_release"}


def _enemy(key):
    return isinstance(key, str) and key.startswith("w") and "-f" in key and "-a" in key


def _note(event, **extra):
    fields = ("frame", "kind", "target", "receiver", "targets", "position", "servant", "holder", "source", "reason", "skill")
    return {**{k: event[k] for k in fields if k in event}, **extra}


def _roster(tables, request):
    units = tables.read("excel/character_table.json")
    aliases = {str(a).casefold(): uid for uid, unit in units.items() if uid.startswith("char_")
               for a in (unit.get("name"), unit.get("appellation")) if a}
    aliases.update(dict.fromkeys(MORPHEUS_NAMES, MORPHEUS))
    aliases.update({"sp炎熔":PURGATORY, "sp 炎熔":PURGATORY, "术士阿米娅":AMIYA, "术师阿米娅":AMIYA})
    actors = {}
    for pick in request.get("squad", ()):
        raw = str(pick.get("operator", pick.get("operator_id"))).strip()
        uid = aliases.get(raw.casefold(), raw)
        actors[uid] = dict(operator_id=uid, name=units.get(uid, {}).get("name", raw), skill=pick.get("skill"),
                           positive_hits=0, blocked=0, summons=0)
    return actors


def combat_scope(tables, request, report):
    actors = _roster(tables, request)
    crisis = request.get("stage_id") in ("crisis_v2_04-01", "crisis_v2_05-01")
    primary = report.get("operator_id")
    through = report.get("through_frame")
    limited = set(report.get("support_only_allies", ()))
    tokens = {}
    rules = {}
    seen = set()
    enemy_attacks = {}
    actions = request.get("actions", ())
    if "axis_decisions" in report:
        from .action_timeline import resolved_actions
        actions = [a for _, a in resolved_actions(actions, report["axis_decisions"], through)]
    attempted = {a.get("operator_id") for a in actions if a.get("kind", "deploy") == "deploy"
                 and (through is None or a.get("frame", 0) <= through)}

    def record_rule(e):
        name = e.get("rule")
        if not isinstance(name, str):
            return
        target, frame = e.get("target"), e.get("frame")
        identity = (name, frame, str(target), e.get("operator_id"), e.get("action"))
        if identity in seen:
            return
        seen.add(identity)
        item = rules.setdefault(name, dict(rule=name, count=0, first=dict(e)))
        item["count"] += 1
        if name in SUPPORT_RULES and isinstance(target, str) and target in actors:
            limited.add(target)
            actors[target].setdefault("limited_inputs", []).append(dict(frame=frame, action=e.get("action")))

    for e in report.get("applied_rules", ()):
        if isinstance(e, dict):
            record_rule(e)
    events = (e for e in report.get("events", ()) if isinstance(e, dict))
    for e in sorted(events, key=lambda e: e["frame"] if type(e.get("frame")) is int else float("inf")):
        kind = e.get("kind", "")
        if kind == "rule_applied":
            record_rule(e)
            continue
        source = e.get("source")
        if kind == "purgatory_sp" and e["granted"] and e["target"] != source:
            if source in actors:
                donor = actors[source]
                donor["ally_sp_granted"] = donor.get("ally_sp_granted",0)+e["granted"]
                donor.setdefault("first_ally_sp_grant", dict(_note(e), granted=e["granted"]))
            if e["target"] in actors:
                ally = actors[e["target"]]
                ally["sp_from_purgatory"] = ally.get("sp_from_purgatory",0)+e["granted"]
        if not isinstance(source, str):
            source = None
        if _enemy(source):
            if kind == "enemy_attack_start" or kind == "blocked_enemy_hit" or "damage" in e or "damage_q32" in e:
                item = enemy_attacks.setdefault(source, dict(instance=source, first=_note(e), records=0))
                item["records"] += 1
            continue
        if kind in SUPPLIED_EVENTS:
            continue
        explicit = source or e.get("operator_id")
        owner = tokens.get(explicit, explicit) if isinstance(explicit, str) else None
        if kind == "elemental_hp" and owner not in actors and e.get("operator_id") in actors:
            owner = e["operator_id"]
        if kind == "kalton_spawn" and MORPHEUS in actors:
            owner = MORPHEUS
            tokens[e["servant"]] = owner
        if kind == "servant_spawn":
            summoner = e.get("operator_id", primary if primary == "char_450_necras" else None)
            if summoner in actors:
                owner = tokens[e["servant"]] = summoner
        if kind == "register_block":
            holder = e.get("holder")
            owner = tokens.get(holder, holder)
        # Ordinary executors also write unattributed local attack events. Only use their
        # primary ID when this is a sole operator or all other actors are known recipients.
        receiver = e.get("receiver", e.get("target"))
        if owner is None and primary in actors and (actors.keys() - {primary}) <= limited:
            if (kind in DEPLOY | RELEASE | CAST or kind.startswith("morphs_attack_") or
                    (_enemy(receiver) and ("damage_q32" in e or "damage" in e))):
                owner = primary
        if owner not in actors:
            continue
        actor = actors[owner]
        if kind in DEPLOY:
            actor.setdefault("first_deploy", _note(e))
        elif kind.endswith("_rejected"):
            actor.setdefault("first_rejection", _note(e, reason=e.get("reason")))
        elif kind in CAST or crisis and kind=="skill_pressed":
            actor.setdefault("first_cast", _note(e))
        elif (kind in RELEASE or kind.endswith(("_attack_start", "_projectile_release")) or
              crisis and kind=="mostima_attack" and "release_frame" in e):
            actor.setdefault("first_attack", _note(e))
        elif kind in ("kalton_spawn", "servant_spawn"):
            actor["summons"] += 1
            actor.setdefault("first_summon", _note(e))
        elif kind == "register_block":
            actor["blocked"] += 1
            actor.setdefault("first_block", _note(e))
        loss = e.get("damage_q32", e.get("damage"))
        if _enemy(receiver) and isinstance(loss, (float, int)) and loss > 0:
            actor["positive_hits"] += 1
            actor["last_hit_frame"] = e.get("frame")
            actor.setdefault("first_hit", _note(e, receiver=receiver))

    for uid, actor in actors.items():
        observed = any(k in actor for k in ("first_attack", "first_cast", "first_hit", "first_summon", "first_block"))
        if uid not in attempted and not observed and "first_deploy" not in actor:
            actor["participation"] = "not_fielded"
        elif uid in limited:
            actor["participation"] = "support_only"
        elif observed:
            actor["participation"] = "observed"
        else:
            actor["participation"] = "unconfirmed"
    clock = request.get("clock", {})
    recal = request.get("stage_id") == STAGE_ID or crisis
    native_anchor = 0 if recal else None
    if not recal and not report.get("error") and request.get("stage_id"):
        try:
            native_anchor = ordinary_fragment_anchor(tables, request["stage_id"])
        except (KeyError, ValueError, OSError):
            pass  # Retain observed events even when the native reference clock is unavailable.
    start = 0 if recal else clock.get("fragment_start_frame")
    default_ordinary_clock = (request.get("stage_id") == ORIGINAL_H5 or primary in (MORPHEUS, IRIS, HAZE, PURGATORY) or
                              primary == AMIYA and report.get("skill") == 3 or
                              PURGATORY in actors and any(isinstance(e, dict) and e.get("kind")=="purgatory_sp"
                                                         for e in report.get("events", ())))
    if start is None and default_ordinary_clock and "fragment_start_frame" not in clock:
        start = native_anchor
    schedule = ("native_wave" if recal or default_ordinary_clock and "spawn_schedule" not in clock
                else clock.get("spawn_schedule"))
    supplied = [k for k in SCENARIO_INPUTS if k in request and request[k] not in (None, [], {})]
    if not recal:
        if "first_cost_frame" in clock:
            supplied.append("clock.first_cost_frame")
        for key, default in (("cost_model", "native_q32"), ("position_rounding", True),
                             ("cost_input_order", "cost_before_input")):
            if key in clock and clock[key] != default:
                supplied.append("clock." + key)
        movement = request.get("movement") or {}
        if "first_move_delay_frames" in movement:
            supplied.append("movement.first_move_delay_frames")
        if movement.get("first_born_tick_delay_frames", 1) != 1:
            supplied.append("movement.first_born_tick_delay_frames")
    statuses = {actor["participation"] for uid, actor in actors.items() if uid in attempted or "first_deploy" in actor}
    stop = report.get("stop", report.get("status"))
    if report.get("error") or report.get("combat_unresolved") or stop not in ("stage_victory_projected", "stage_defeat", "stage_defeated"):
        status = "unsettled"
    elif "support_only" in statuses:
        status = "partial_team"
    elif supplied or (start is not None and native_anchor is not None and start != native_anchor) or schedule not in (None, "native_wave"):
        status = "scenario_inputs"
    elif start is None or native_anchor is None or schedule is None or "unconfirmed" in statuses or "observed" not in statuses:
        status = "unconfirmed"
    else:
        status = "observed"
    return dict(status=status, model_version=tables.data_version, fragment_start_frame=start, native_fragment_start_frame=native_anchor,
                spawn_schedule=schedule, scenario_inputs=supplied, operators=list(actors.values()),
                enemies=list(enemy_attacks.values()), applied_rules=list(rules.values()),
                combat_unresolved=report.get("combat_unresolved") or report.get("error"))


def scope_counts(runs):
    counts, wins = Counter(), Counter()
    for row in runs:
        status = row.get("combat_scope", {}).get("status", "unsettled")
        counts[status] += 1
        if row["outcome"] == "win":
            wins[status] += 1
    return dict(runs_by_scope=dict(counts), wins_by_scope=dict(wins))
