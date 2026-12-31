"""Ifrit in an ordinary squad. Cast clocks and buff templates are the same as the solo replays."""

from .area_caster_skills import IFRIT
from .attack_range import cached_box_contact, range_cells
from .caster_cast import run_committed_cast
from .caster_equipment_traits import _trait_values
from .caster_prefabs import caster_prefab_evidence
from .caster_special_start import resolve_special_start
from .caster_start import resolve_cast_start
from .damage import HP_EPSILON
from .fixed import ONE, mul
from .ifrit_channel import ifrit_distance_factor
from .ifrit_delta import ifrit_delta_rules, scorched_earth_debuff
from .ifrit_replay import ifrit_line_attack_clock, rhine_circuit_definition
from .ifrit_scorch import ScorchBurnGroup, scorch_defense_rule, scorch_definition
from .marcil_deploy import _birth
from .skill_recovery import RecoveryTimer, deploy_skill
from .volley_damage import _raw_f32


class IfritEffects:
    """Burn clocks belong to receivers. Only a live source can deal another tick."""

    def __init__(self, arena):
        self.b = arena
        self.inside = set()
        self.burns = {}

    def aura(self, owner):
        w = self.b.b.world
        now = set()
        if owner and owner.a.alive and not owner.closed and self.b.frame > owner.start:
            at = self.b.frame
            for k in w.active[at]:
                if k in w.departed or not self.b.b.alive(k):
                    continue
                if cached_box_contact(*w.positions[at][k], self.b.b.radii[k], owner.cells):
                    now.add(k)
        for k in self.inside - now:
            self.b.receivers[k].resistance_aura = ONE
        for k in now - self.inside:
            self.b.receivers[k].resistance_aura = owner.ratio
        self.previous, self.inside = self.inside, now

    def attach(self, owner, t):
        f = self.b.frame
        k = t.id
        if k not in self.burns or self.burns[k][0] is not owner:
            group = ScorchBurnGroup(owner.life, owner.period)
            self.burns[k] = owner, group
            self.b.log("defense_delta", target=k, operator_id=IFRIT, delta=owner.skill["def"])
        else:
            _, group = self.burns[k]
            self.b.log("burn_waiting", target=k, operator_id=IFRIT, active_expires=group.expirations[0])
        group.attach(f)
        state = self.b.receiver(t)
        state.apply_scorch_defense(f, IFRIT, owner.defense)
        self.b._settle(t, state)

    def advance(self):
        f = self.b.frame
        for key, (owner, group) in tuple(self.burns.items()):
            t = self.b.targets_by_key[key]
            if t.alive:
                for _ in range(group.tick(f, owner.gauge.step)):
                    if owner.closed or not owner.a.alive:
                        self.b.log(
                            "scorch_burn_skipped",
                            target=key,
                            operator_id=IFRIT,
                            reason="source_reference_invalid",
                        )
                    else:
                        # Buff updates see the prior completed position. Direct
                        # line releases below see this frame's collision set.
                        state = self.b.receivers[key]
                        current = state.resistance_aura
                        state.resistance_aura = owner.ratio if key in self.previous else ONE
                        try:
                            owner.hit(t, "burn_tick")
                        finally:
                            state.resistance_aura = current
                if group.expirations and t.alive:
                    continue
            del self.burns[key]
            self.b.log("burn_finished", target=key, operator_id=IFRIT)


class SquadIfrit:
    external_recovery = True

    def __init__(self, arena, actor):
        self.b, self.a, self.card = arena, actor, actor.card
        t = arena.tables
        self.slot = actor.card["skill"]
        self.start = actor.deployed_frame
        self.place = actor.place
        self.face = "Back" if actor.direction == "UP" else "Front"
        self.closed = False
        self.recovery = self.start
        self.due = self.channel = None
        self.gauge, _ = deploy_skill(t, self.card, self.start)
        self.cells = frozenset(range_cells(self.card["base_range"], self.place, arena.rows, arena.cols))
        panel = self.card["panel_attributes"]
        ev = self.ev = caster_prefab_evidence(
            t,
            IFRIT,
            self.slot,
            skill_level=self.card["skill_level"],
            module_id=self.card["module"],
            module_level=self.card["module_level"],
        )
        self.delay, self.interval, _ = ifrit_line_attack_clock(t, ev, panel)
        self.search = self.start + _birth(t, self.card, ev, self.face)["born_exit_update"] + 1
        self.ratio = ONE + _raw_f32(
            next(
                b["value"]
                for talent in self.card["base_talents"]
                if talent["prefabKey"] == "1"
                for b in talent["blackboard"]
                if b["key"] == "magic_resistance"
            )
        )
        self.gain = rhine_circuit_definition(self.card, ev)
        self.pulse = RecoveryTimer(_raw_f32(self.gain["interval"]))
        self.delta = (
            ifrit_delta_rules(self.card, ev)
            if (self.card["module_info"] or {}).get("typeIcon") == "bla-d"
            else None
        )
        self.trait = _trait_values(self.card)
        self.skill = {r["key"]: r["value"] for r in self.card["skill_row"]["blackboard"]}
        if self.slot == 2:
            buff, self.skill = scorch_definition(ev)
            self.defense = scorch_defense_rule(buff, self.skill)
            self.life = (self.defense[1] + self.gauge.step - 1) // self.gauge.step
            self.period = _raw_f32(buff["triggerInterval"])
            self.cast = run_committed_cast(
                t,
                ev,
                horizon=180,
                facing=self.face,
                direction=actor.direction,
                commit_phase="before_coroutines",
            )
            (self.special,) = (e["frame"] for e in self.cast["events"] if e["kind"] == "melee_spell")
        else:
            self.debuff = scorched_earth_debuff(ev)
            self.cast = run_committed_cast(
                t,
                ev,
                horizon=round(self.card["skill_row"]["duration"] / arena.dt) + 120,
                facing=self.face,
                direction=actor.direction,
            )
            component = next(
                c["fields"] for c in ev["skill"]["components"] if c["script"] == "BuffDuringCasting"
            )
            self.self_period = _raw_f32(component["_buffs"][0]["triggerInterval"])
            self.loss = mul(_raw_f32(panel["maxHp"]), _raw_f32(self.skill["hp_ratio"]))

    def close(self):
        self.closed = True
        self.due = self.channel = None
        self.b.ifrit.aura(None)

    def press(self, phase="after_tick"):
        f = self.b.frame
        gauge = self.gauge.state
        if self.slot != 3 or f < self.recovery or gauge.points < gauge.cost:
            reason = (
                "automatic" if self.slot != 3 else "skill_active" if f < self.recovery else "insufficient_sp"
            )
            self.b.log("skill_rejected", operator_id=IFRIT, reason=reason, sp=gauge.points)
            return
        attempt = resolve_cast_start(
            self.b.tables,
            self.ev,
            frame=f,
            phase=phase,
            sp=gauge.points,
            facing=self.face,
            direction=self.a.direction,
        )
        start = attempt["cast_frame"]
        if start is None:
            self.b.log("skill_rejected", operator_id=IFRIT, reason=attempt["status"], sp=gauge.points)
            return
        self.b.log("skill_pressed", operator_id=IFRIT, skill=3, sp=gauge.points, cast_frame=start)
        gauge.points = attempt["sp_after"]
        self.channel = start
        self.until = start + self.cast["end_frame"]
        self.recovery = start + self.cast["first_unblocked_recovery_tick"]
        self.search = self.until + 1
        self.due = None
        self.drain = RecoveryTimer(self.self_period)
        self.b.skill_started(self.a, start)
        self.b.log("channel_start", operator_id=IFRIT, start=start, end=self.until)

    def hit(self, t, source):
        b, f = self.b, self.b.frame
        if not t.alive or b.b.invincible(t.id, f) or t.id in b.b.world.sleeping:
            return
        atk = b.attack(self.a)
        state = b.receiver(t)
        if self.delta and source != "burn_tick" and state.burst == "FIRE" and self.delta[0]:
            state.apply_elemental_hp(
                f, mul(atk, self.delta[0]), source="ifrit_e_003_ele", source_card=self.card
            )
        if source == "channel_hit" and t.alive:
            state.apply_scorched_earth(f, IFRIT, self.debuff)
        b._settle(t, state)
        if not t.alive:
            return
        scale = ONE
        if source != "ordinary_attack":
            scale = _raw_f32(self.skill["burn.atk_scale" if source == "burn_tick" else "atk_scale"])
        distance = (
            ifrit_distance_factor(self.place, self.trait, t.position)
            if "min_dist" in self.trait else ONE
        )
        damage = b.arts(
            self.a,
            t,
            atk,
            scale_raw=scale,
            kind=source,
            output_raw=distance,
            source_attack_q32=atk,
            distance_factor_q32=distance,
        )
        if self.delta and damage:
            offset = len(state.events)
            state.apply_module_arts(f, self.card, damage)
            b.emit_effects(t, offset)

    def _attack(self):
        f = self.b.frame
        if not self.b.targets(self.a, self.cells):
            self.search = f + 3
            return
        sp = self.gauge.state
        enhanced = self.slot == 2 and sp.points >= sp.cost
        if enhanced:
            delivery = resolve_special_start(
                self.b.tables,
                self.ev,
                frame=f,
                phase="before_coroutines",
                source="before_attack",
                sp=sp.points,
            )
            if delivery["status"] != "replacement_registered":
                raise ValueError("已充能的炎爆未在攻击起手注册")
            sp.points = delivery["sp_after"]
            self.recovery = f + self.cast["first_unblocked_recovery_tick"]
            self.b.skill_started(self.a, f)
        self.due = (f + (self.special if enhanced else self.delay), enhanced)
        self.search = f + self.interval
        self.b.log(
            "attack_start", operator_id=IFRIT, skill_attack=enhanced, release_frame=self.due[0], sp=sp.points
        )

    def _recover(self):
        f, sp = self.b.frame, self.gauge.state
        blocked = f < self.recovery
        credited = sp.advance(self.gauge.step, stopped=blocked)
        if self.pulse.advance(self.gauge.step):
            amount = int(self.gain["sp"])
            key = "ifrit_e_002[dice_sp]"
            if key + ".prob" in self.gain and self.b.rng.dice(self.gain[key + ".prob"]):
                amount += int(self.gain[key + ".sp"])
            before = sp.points
            if not blocked:
                sp.points = min(sp.maximum, before + amount)
            self.b.log(
                "rhine_circuit", operator_id=IFRIT, attempt=amount, credited=sp.points - before, sp=sp.points
            )
        if credited:
            self.b.log("natural_sp", operator_id=IFRIT, sp=sp.points)

    def _lose_hp(self):
        b, f = self.b.b, self.b.frame
        w = b.world
        unit = b.units[IFRIT]
        hp = unit["hp"] = max(0, unit["hp"] - self.loss)
        if w.incoming and IFRIT in w.incoming.units:
            w.incoming.units[IFRIT]["hp"] = hp
        if b.uid == IFRIT:
            w.hp = hp
        self.b.log("self_hp_tick", operator_id=IFRIT, hp_q32=hp)
        if hp > HP_EPSILON:
            return
        b.orders.leave(f, IFRIT, manual=False)
        if b.uid == IFRIT:
            w.remove_owner(f, b.events, "operator_defeated")
            b.clear_owner()
        else:
            if w.incoming:
                w.incoming.withdraw(IFRIT)
            self.b.log("operator_defeated", operator_id=IFRIT)
            b.leave_actor(IFRIT)

    def objects(self):
        f = self.b.frame
        if self.closed or f <= self.start:
            return
        if self.b.stunned(self.a):
            if self.channel is not None:
                self.channel = None
                self.b.log("channel_interrupted", operator_id=IFRIT, reason="stunned")
                self.recovery = f + 1
            self.due = None
            self.search = f + 1
        elif self.channel is not None and f > self.channel:
            if self.drain.advance(self.gauge.step):
                self._lose_hp()
                if self.closed:
                    return
            if f >= self.until:
                self.channel = None
                self.b.log("channel_end", operator_id=IFRIT)
        if f >= self.search:
            self._attack()
        self._recover()

    def coroutines(self):
        f = self.b.frame
        if self.closed:
            return
        if self.channel is not None and f - self.channel in self.cast["channel_pulse_frames"]:
            source = "channel_hit"
        elif self.due and self.due[0] == f:
            source = "attack_hit" if self.due[1] else "ordinary_attack"
            self.due = None
        else:
            return
        targets = sorted(
            (t for t in self.b.aura_targets(self.cells) if source != "channel_hit" or not t.airborne),
            key=lambda t: t.order,
        )
        self.b.log("line_release", operator_id=IFRIT, source=source, targets=[t.id for t in targets])
        for t in targets:
            if source == "attack_hit":
                self.b.ifrit.attach(self, t)
            self.hit(t, source)
