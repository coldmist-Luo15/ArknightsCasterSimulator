"""Evaluate fixed H5-1 input variants on one seed, splitting at the first different input."""
from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass
import json

from .recal_battle import RecalBattle, actions_by_frame
from .recal_marcil import is_chant_button, next_chant_button
from .replay_scope import combat_scope


def input_status(action, events):
    kind = action.get("kind", "deploy")
    for event in reversed(events):
        name = event["kind"]
        if event.get("operator_id", action["operator_id"]) != action["operator_id"]:
            continue
        if name in (kind + "_rejected", "skill_button_rejected", "skill_rejected", "discard_rejected"):
            return "rejected:" + str(event.get("reason", name))
        if name == kind or name in ("skill_pressed", "chant_start", "discard_ammo", "skill_cast", "cast_commit"):
            return "accepted"
        if name == "skill_button":
            outcome = event.get("outcome")
            if outcome is None or outcome.startswith("cast_and_") or outcome in ("cast_reached_ability_specific_spell", "discarded"):
                return "accepted"
            return "rejected:" + outcome
    return "unconfirmed"


class _TimingBattle(RecalBattle):
    def observe_readiness(self):
        # At the native input phase, including any preceding action on this frame.
        for key in self.watched_gauges:
            actor = self.operators.get(key)
            gauge = getattr(actor.handler, "gauge", None) if actor else None
            if gauge is None or gauge.state.points < gauge.state.cost:
                self.sp_ready_since.pop(key, None)
            elif key not in self.sp_ready_since:
                self.sp_ready_since[key] = self.frame
        for tile_key, action in self.watched_deployments.items():
            reason = self.deployment_terms(action)[-1]
            if reason is None:
                self.deployable_since.setdefault(tile_key, self.frame)
            else:
                self.deployable_since.pop(tile_key, None)

    def player(self, action):
        if self.frame not in self.watched_frames:
            return super().player(action)
        kind = action.get("kind", "deploy")
        uid = action["operator_id"]
        key = action.get("instance_id", uid)
        actor = self.operators.get(key)
        handler = actor.handler if actor else None
        record = dict(frame=self.frame, operator_id=uid, kind=kind)
        if kind == "deploy" and self.watched_deployments:
            record["deployable_since"] = self.deployable_since.get((uid, action["row"], action["col"]))
        if kind == "deploy" and uid in self.ready_at:
            record["redeploy_ready_frame"] = self.ready_at[uid]
            record["frames_after_redeploy_ready"] = self.frame - self.ready_at[uid]
        if kind in ("skill", "chant_stop"):
            gauge = getattr(handler, "gauge", None)
            if gauge is not None:
                record.update(sp_before=gauge.state.points, sp_cost=gauge.state.cost)
                ready = self.sp_ready_since.get(key)
                record["sp_ready_since"] = ready
                record["frames_after_sp_ready"] = None if ready is None else self.frame - ready
        # A second Marcille press can resolve a callback already booked by the first.
        chant = getattr(handler, "chant", None) if is_chant_button(action) else None
        previous = self.input_states[self.frame]
        booked = ()
        if chant and not any("chant_repress" in r for r in previous):
            booked = [e["kind"] for e in chant["events"] if e["frame"] == self.frame
                      and e["kind"] in ("additional_chant_stopped", "repress_unavailable")]
        start = len(self.events)
        super().player(action)
        record["status"] = input_status(action, self.events[start:])
        if booked:
            record["chant_repress"] = booked[0]
            record["status"] = "accepted" if booked[0] == "additional_chant_stopped" else "rejected:repress_unavailable"
        if kind == "withdraw" and record["status"] == "accepted" and uid in self.ready_at:
            record["redeploy_ready_frame"] = self.ready_at[uid]
        previous.append(record)

    def fork(self):
        # Versioned assets and static map navigation are read-only during combat.
        # deepcopy preserves aliases among both RNG streams, handlers, in-flight hits and actors.
        shared = [self.tables, self.scene, self.cards, *self.cards.values(), self.navigation, self.clocks,
                  self.schedule, self.spawns, self.tiles, self.actions, self.request, *self.tables._cache.values()]
        if self.snow is not None:
            shared.append(self.snow)
        for handler in self.handlers:
            for field in ("ev", "evidence", "characters"):
                value = getattr(handler, field, None)
                if value is not None:
                    shared.append(value)
        memo = {id(value): value for value in shared}
        memo[id(self.events)] = self.events.copy()  # historical events are append-only
        return deepcopy(self, memo)


@dataclass
class _Branch:
    variants: tuple
    frame: int | None = None
    children: tuple = ()


class RecalVariants:
    def __init__(self, requests, watches=None, *, deployment_readiness=False):
        self.schedules = [actions_by_frame(q["actions"]) for q in requests]
        self.actions = [q["actions"] for q in requests]
        self.watches = watches
        self.watched_frames = frozenset(frame for groups in (watches or ()) for group in groups for frame, _ in group)
        self.watched_gauges = set()
        self.watched_deployments = {}
        for schedule, groups in zip(self.schedules, watches or ()):
            for group in groups:
                for frame, position in group:
                    action = schedule[frame][position]
                    if action.get("kind") in ("skill", "chant_stop"):
                        self.watched_gauges.add(action.get("instance_id", action["operator_id"]))
                    elif deployment_readiness and action.get("kind", "deploy") == "deploy":
                        key = (action["operator_id"], action["row"], action["col"])
                        self.watched_deployments[key] = action
        frames = sorted(set().union(*self.schedules))
        signatures = []
        for schedule in self.schedules:
            # Marcille books the next chant press when the earlier chant starts.
            # A changed repress therefore splits at that earlier button, even with identical past inputs.
            signatures.append({f: (json.dumps(items, sort_keys=True), next_chant_button(schedule, f)
                                   if any(map(is_chant_button, items)) else None) for f, items in schedule.items()})

        def split(indices, start):
            for position in range(start, len(frames)):
                frame = frames[position]
                groups = defaultdict(list)
                for i in indices:
                    groups[signatures[i].get(frame)].append(i)
                if len(groups) > 1:
                    return _Branch(tuple(indices), frame, tuple(split(group, position + 1) for group in groups.values()))
            return _Branch(tuple(indices))

        self.root = split(range(len(requests)), 0)

    def run(self, tables, scene, *, include_scope=False):
        rows = [None] * len(self.actions)
        try:
            battle = _TimingBattle(tables, scene)
        except ValueError as exc:
            return [dict(error=str(exc)) for _ in rows]
        battle.watched_frames = self.watched_frames
        battle.watched_gauges = self.watched_gauges
        battle.sp_ready_since = {}
        battle.watched_deployments = self.watched_deployments
        battle.deployable_since = {}
        battle.input_states = defaultdict(list)

        def visit(state, node):
            first = node.variants[0]
            state.actions = self.schedules[first]
            state.request = dict(scene, actions=self.actions[first])
            observe = state.observe_readiness if self.watched_gauges or self.watched_deployments else None
            try:
                if node.frame is None:
                    stop = state.advance(observe_inputs=observe)
                elif state.frame < node.frame:
                    stop = state.advance(node.frame - 1, observe_inputs=observe)
                else:
                    stop = "requested_frame"
            except ValueError as exc:
                for i in node.variants:
                    rows[i] = dict(error=str(exc))
                return
            if stop == "requested_frame":
                state.frame = node.frame
                for child in node.children[:-1]:
                    visit(state.fork(), child)
                visit(state, node.children[-1])
                return
            for i in node.variants:
                result = dict(stop=stop, through_frame=state.frame, remaining_life=state.life)
                if include_scope:
                    request = dict(scene, actions=self.actions[i])
                    result["combat_scope"] = combat_scope(tables, request, dict(result, events=state.events))
                if self.watches is not None:
                    result["inputs"] = [[state.input_states[f][order] if f <= state.frame else dict(status="not_reached", frame=f)
                                         for f, order in group] for group in self.watches[i]]
                rows[i] = result

        visit(battle, self.root)
        return rows
