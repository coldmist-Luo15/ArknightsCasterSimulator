"""普通关卡中莫斯提马的同场施法、减速、位移及技力光环。"""

from math import floor, hypot

from .attack_range import cached_box_contact
from .caster_start import resolve_cast_start
from .fixed import ONE
from .forced_motion import enemy_push_profile, start_push, step_push
from .mostima_aura import effect_expiry, set_period
from .recal_mostima import MOSTIMA, MostimaCombat
from .skill_recovery import _divide
from .volley_damage import _raw_f32


class TimeField:
    """The field may end while its pushes are still in progress."""

    def __init__(self, arena):
        self.arena = arena
        self.b = arena.b
        self.bodies = {}
        self.pushes = {}
        self.applied = {}
        self.deltas = {}
        flags = self.b.world.wave.flags
        for span in self.b.request.get("enemy_target_free", ()):
            key = span.get("target", span.get("id"))
            if key not in self.b.states or span["start_frame"] > span["end_frame"]:
                raise ValueError("不可选状态需要实际目标和闭区间")
            flags.spans[key].append(dict(span, flag="TARGET_FREE"))

    def caster(self):
        a = self.arena.allies[MOSTIMA]
        return a.handler if a.alive else None

    def bonus(self, actor):
        h = self.caster()
        return h.sp_bonus(actor) if h else 0

    def update_sp(self):
        # Live handlers that implement their own recovery rate read arena.sp_rate().
        # The original, unmodified timers (including Morpheus) change period in place.
        b = self.b
        for uid in tuple(self.applied.keys() - b.orders.placed.keys()):
            del self.applied[uid]
        for uid in b.orders.placed:
            actor = self.arena.allies.get(uid)
            if not actor:
                continue
            bonus = self.bonus(actor)
            previous = self.applied.get(uid)
            if not bonus and previous is None or previous == (actor.deployed_frame, bonus):
                continue
            current = b.external_sp_gauge(b.frame, uid)
            if not current:
                continue
            gauge, blocked = current
            if gauge.timer is None:
                continue
            if actor.handler is None or getattr(actor.handler, "external_recovery", False):
                combined = getattr(actor.handler, "recovery_period", None)
                period = combined(bonus) if combined else _divide(ONE, ONE + _raw_f32(bonus))
                set_period(gauge, period, stopped=blocked)
            self.applied[uid] = actor.deployed_frame, bonus
            self.arena.log("mostima_recovery", operator_id=MOSTIMA, target=uid, bonus=bonus, locked=blocked)

    def before_walks(self, frame):
        # Read the completed positions from the previous frame, including new
        # arrivals and invisible targets. A stationary wait keeps its own timer.
        b = self.b
        w = b.world
        h = self.caster()
        if not h or not frame:
            self.deltas.clear()
            return
        boosted = h.slot == 3 and h.mode is not None and h.mode <= frame < h.finish
        area = h.ranges[boosted]
        moving = {row["instance_id"] for _, row in w.history.get(frame - 1, ()) if "active_ticks" in row}
        for key in sorted(w.active[frame - 1], key=lambda k: w.births[k]["order"]):
            if not b.alive(key) or key in w.departed:
                self.deltas.pop(key, None)
                continue
            p = w.positions[frame - 1].get(key)
            if p is None:
                continue
            inside = cached_box_contact(*p, b.radii[key], area)
            delta = h.multipliers[inside, boosted] - 1
            if delta != self.deltas.get(key, 0):
                self.arena.log(
                    "mostima_slow",
                    operator_id=MOSTIMA,
                    target=key,
                    inside=inside,
                    boosted=boosted,
                    ratio_delta=delta,
                )
            self.deltas[key] = delta
            if delta and key not in b.walks and key in moving:
                b.control(key, frame - 1, delta)

    def push(self, actor, enemy, force):
        b = self.b
        key = enemy.id
        w = b.world
        if key not in self.bodies:
            self.bodies[key] = enemy_push_profile(b.tables, w.stats[key]["prefab"])
        body = self.bodies[key]
        pos = enemy.position
        prior = self.pushes.get(key)
        snow = b.snow_motion
        if snow and key in snow.motions:
            prior = snow.motions[key][1]
        motion = start_push(
            b.tables,
            body,
            pos,
            (pos[0] - actor.row, pos[1] - actor.col),
            force_level=force,
            weight=b.shared_board.mass(key),
            frame=b.frame,
            previous=prior,
            move_multiplier=w.scene.level["options"]["moveMultiplier"],
        )
        if not motion:
            return
        b.control(key, b.frame)
        if snow:
            self.pushes.pop(key, None)
            snow.apply_push(key, b.frame, body, motion)
        else:
            self.pushes[key] = motion
        self.arena.log("push", operator_id=actor.uid, target=key, force=force)

    def motion(self, key, frame):
        prior = self.pushes.get(key)
        if prior is None:
            return None
        b = self.b
        scene = b.world.scene
        motion = step_push(b.tables, self.bodies[key], prior, frame=frame, scene=scene, continuous=True)
        cell = tuple(floor(v + 0.5) for v in motion.position)
        if scene.tile(*cell)["tileKey"] == "tile_hole":
            b.states[key].hp = 0
            self.arena.log("fall", operator_id=MOSTIMA, target=key, hp_after_q32=0)
            del self.pushes[key]
            return None
        if motion.active:
            self.pushes[key] = motion
        else:
            del self.pushes[key]
        return dict(forced_position=motion.position)


class SquadMostima(MostimaCombat):
    slots = (1, 2, 3)

    def __init__(self, arena, actor):
        self.slot = actor.card["skill"]
        super().__init__(arena, actor)
        self.pulses = set()
        self.interruptions = {}
        self.disabled = -1
        self.disarmed = False
        self.channeling = False
        if self.slot == 2:
            channel = next(
                p["fields"]
                for p in self.evidence["skill"]["components"]
                if p["script"] == "ChannelingMeleeAttack"
            )
            self.stun = round(channel["_activeBuffs"][0]["lifeTime"] / arena.dt)
            self.pulse_scale = _raw_f32(self.board[channel["_atkScaleKey"]])
        for e in arena.b.request.get("owner_channel_events", ()):
            if e.get("operator_id", MOSTIMA) == MOSTIMA:
                self.interruptions.setdefault(e["frame"], []).append(e)

    @property
    def recovery(self):
        return self.recover_from

    def _interrupt(self, frame, until, cause):
        self.disabled = max(until, self.disabled)
        self.poll = self.disabled + 1
        self.pending = None
        self.attack_clock.reset()
        if self.slot == 2 and self.mode is not None and frame < self.finish:
            self.mode = self.finish = None
            self.channeling = False
            self.pulses.clear()
            self.recover_from = frame + 1
            self._log("channel_interrupted", cause=cause)

    def _control(self, frame, after):
        for e in self.interruptions.get(frame, ()):
            if (e.get("phase") == "after_pulse") != after:
                continue
            kind = e["kind"]
            if kind in ("disarm_on", "disarm_off"):
                self.disarmed = kind == "disarm_on"
                if self.disarmed:
                    self.pending = None
                    self.attack_clock.reset()
                else:
                    self.poll = frame + 1
            elif kind in ("stunned", "frozen", "levitated", "palsying", "doze", "interrupt"):
                self._interrupt(frame, e.get("end_frame", frame), kind)

    def objects(self):
        if self.closed:
            return
        b = self.battle.b
        f = b.frame
        self._control(f, False)
        if b.stunned(MOSTIMA, f):
            self._interrupt(f, f, "stunned")
        rate = self.battle.sp_rate(self.actor)
        set_period(self.gauge.state, _divide(ONE, _raw_f32(rate)), stopped=f < self.recover_from)
        if f >= self.recover_from:
            self.gauge.state.advance(self.gauge.step)
        if self.mode is not None and f in (self.mode, self.finish):
            starting = f == self.mode
            self.active = self.slot == 3 and starting
            self.channeling = self.slot == 2 and starting
            name = (
                ("mostima_key_mode" if starting else "mostima_key_ended")
                if self.slot == 3
                else ("mostima_mode" if starting else "mostima_end")
            )
            self._log(name, skill=self.slot)
            if not starting:
                self.mode = self.finish = None
            if self.slot != 1:
                self.poll = f + 1
                self.pending = None
                self.attack_clock.reset()
                return
        if (
            self.channeling
            or self.disarmed
            or f <= self.disabled
            or (self.slot != 1 and self.mode is not None and f < self.mode)
        ):
            return
        if (
            self.poll is not None
            and f >= self.poll
            or self.attack_clock.cooldown
            and self.attack_clock.ready_in_objects(f, self._timing().cooldown_period)
        ):
            self._search()

    def _ability_targets(self, area):
        rows = [
            t
            for t in self.battle.live.values()
            if not t.hidden and (area is None or cached_box_contact(t.row, t.col, t.radius, area))
        ]
        return sorted(rows, key=lambda e: e.order)

    def _impact(self, primary, boosted):
        # The release rechecks the live hit box. An ordinary attack keeps its
        # locked centre. S3 may include that target after it left the box.
        if boosted:
            rows = self._ability_targets(self.ranges[1])
            if not primary.hidden and primary not in rows:
                rows.append(primary)
        else:
            if primary.hidden:
                self._log("mostima_target_lost", target=primary.id)
                self._search()
                return
            rows = [
                t
                for t in self._ability_targets(None)
                if t is primary or hypot(t.row - primary.row, t.col - primary.col) <= self.splash + t.radius
            ]
        amplified = boosted or (
            self.slot == 1 and self.mode is not None and self.mode <= self.battle.frame < self.finish
        )
        attack = self.battle.attack(self.actor, self.board["atk"] if amplified else 0)
        kind = "mostima_key_hit" if boosted else "mostima_buff_hit" if amplified else "mostima_ordinary_hit"
        for target in rows:
            self.battle.arts(self.actor, target, attack, kind=kind, primary=primary.id)
            if boosted and target.alive and not target.airborne:
                self.battle.time_field.push(self.actor, target, self.force)

    def coroutines(self):
        if self.closed:
            return
        frame = self.battle.frame
        if frame in self.pulses:
            self.pulses.remove(frame)
            rows = self._ability_targets(self.ranges[0])
            self._log("mostima_pulse", targets=[r.id for r in rows])
            for target in rows:
                self.battle.arts(
                    self.actor,
                    target,
                    self.battle.attack(self.actor),
                    scale_raw=self.pulse_scale,
                    kind="channel_hit",
                )
                if target.alive:
                    self.battle.stun(target, self.stun, start=frame + 1)
        self._control(frame, True)
        if self.channeling or self.disarmed or frame <= self.disabled:
            return
        if self.pending and self.pending[0] == frame:
            _, primary, boosted = self.pending
            self.pending = None
            self._impact(primary, boosted)
        if self.attack_clock.finish_in_coroutines(frame):
            self._search()

    def press(self):
        frame = self.battle.frame
        if self.closed or self.mode is not None or frame <= self.disabled:
            self._log("skill_rejected", reason="inactive_or_busy")
            return False
        state = "born" if frame < self.born_end else "attack" if self.pending else "idle"
        cast = resolve_cast_start(
            self.battle.tables,
            self.evidence,
            frame=frame,
            phase="after_tick",
            facing=self.face,
            direction=self.actor.direction,
            owner_state=state,
            sp=self.gauge.state.points,
        )
        commit = cast["cast_frame"]
        mode = commit if self.slot == 2 else cast["spell_frame"]
        if commit is None or mode is None:
            self._log("skill_rejected", reason=cast["status"], sp=self.gauge.state.points)
            return False
        self.gauge.state.points = cast["sp_after"]
        self.mode = mode
        self.finish = effect_expiry(self.card, self.battle.dt, mode, commit + self.clock["end_frame"])
        self.recover_from = commit + self.clock["first_unblocked_recovery_tick"]
        self.pulses = {commit + t for t in self.clock.get("channel_pulse_frames", ())}
        if self.slot != 1:
            self.poll = None
            self.pending = None
            self.attack_clock.reset()
        if mode == frame:
            self.channeling = self.slot == 2
            self.active = self.slot == 3
            if self.active:
                self.poll = frame + 1
        self.battle.skill_started(self.actor, commit)
        self._log("skill_pressed", skill=self.slot, mode_frame=self.mode, expire_frame=self.finish)
        return True
