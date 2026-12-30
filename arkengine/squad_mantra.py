"""真言的普通图入口，与队友共用麻痹层数、弹道目标和施法回调。"""

from math import floor

from .attack_range import cached_box_contact
from .elemental_casters import MANTRA
from .elemental_projectiles import stationary_cast_mounts
from .mantra_battle import apply_mantra_hit, mantra_bounce_profile
from .mantra_chain_stage import _next_receiver
from .mystic_timing import fixed_wait_frames
from .recal_mantra import MantraCombat
from .skill_recovery import RecoveryTimer
from .trace_motion import ordinary_trace_step
from .volley_damage import _raw_f32


class PalsyDecay:
    """The resistance timer belongs to the enemy even after the caster leaves."""

    def __init__(self, board):
        self.board = board
        tables = board.tables
        definition = tables.read("buff_table.json")["palsy[stack]"]
        graph = tables.read("battle/buff_template_data.json")["palsy_resistance_timer"]
        (update,) = graph["eventToActions"]["ON_BUFF_START"]
        key = "palsy_resistance_timer." + update["_baseIntervalKey"]
        (self.base,) = (r["value"] for r in definition["blackboard"] if r["key"] == key)
        self.minimum = update["_minInterval"]
        self.timers = {}
        self.step = _raw_f32(board.dt)

    def advance(self):
        b, f = self.board.b, self.board.frame
        flags = b.world.wave.flags
        for key in sorted(b.world.active[f], key=lambda k: b.world.births[k]["order"]):
            s = b.states[key]
            if not s.palsy_stacks or not b.alive(key):
                self.timers.pop(key, None)
                continue
            timer = self.timers.get(key)
            if timer and not timer.advance(self.step):
                continue
            # Merely changing the duration multiplier does not add the status.
            if not flags or "STATUS_RESISTANCE" not in flags.at(key, f):
                self.timers.pop(key, None)
                continue
            if timer:
                s.palsy_stacks -= 1
                self.board.log("palsy_stack_decay", target=key, stacks=s.palsy_stacks)
                if not s.palsy_stacks:
                    del self.timers[key]
                    continue
            period = _raw_f32(max(self.minimum, self.base * b.resistance(key, f)))
            if timer:
                timer.change_period(period)
            else:
                self.timers[key] = RecoveryTimer(period)
                # A grant in the caster's OBJECTS tick ran after the previous check.
                if (
                    f
                    and "STATUS_RESISTANCE" in flags.at(key, f - 1)
                    and not any(e["kind"] == "palsy_stack_grant" and e["frame"] == f for e in s.events[-1:])
                ):
                    self.timers[key].advance(self.step)


class SquadMantra(MantraCombat):
    def __init__(self, arena, actor):
        self.slot = actor.card["skill"]
        self.place = actor.place
        super().__init__(arena, actor)
        self.world = arena.b.world
        self.rows = arena.targets_by_key
        self.blasts = []
        self.cast_pending = None
        self.recycle = fixed_wait_frames(1.0 / arena.dt)
        self.deaths = {}
        self.revealed = set()
        self.last_positions = {}
        self.ext = {}
        for event in arena.b.request.get("ally_skill_starts", ()):
            self.ext.setdefault(event["frame"], []).append(event)

    def _attacks(self, t, parts):
        if self.slot == 3:
            return super()._attacks(t, parts)
        self.chain = mantra_bounce_profile(t, self.card, self.ev)
        self.skill = None
        key = self.normal["_projectileKey"]
        (speed,) = (
            c["fields"]["_speed"]
            for c in self.ev["projectiles"][key]["logic"]["components"]
            if c["script"] == "AdvancedMovement"
        )
        self.speeds = {key: speed}
        self.first_delay = None

    def _entry_tick(self):
        f = self.b.frame
        selected = self.entry["selected_start_tile"]
        if not self.closed and selected is not None:
            for kind, row in self.world.history.get(f, ()):
                if kind != "born_default_requested":
                    continue
                key = row["instance_id"]
                pos = self.world.positions[f].get(key)
                start = self.world.births[key]["route_start"]
                if (
                    self.b.receivers[key].palsy_immune
                    or pos is None
                    or selected != (start["row"], start["col"])
                    or tuple(floor(x + 0.5) for x in pos) != selected
                ):
                    continue
                self.contacts[key] = RecoveryTimer(_raw_f32(self.entry["first_trigger_interval_seconds"]))
        for key, timer in tuple(self.contacts.items()):
            if timer.advance(self.step):
                del self.contacts[key]
                target = self.rows[key]
                if target.alive:
                    state = self.state(target)
                    state.add_palsy(f, 1, "mantra_t_2")
                    self.b._settle(target, state)

    def _members(self):
        flags = self.world.wave.flags
        f = self.b.frame
        cells = frozenset(self.wide)
        live = {}
        if self.active:
            for key in self.world.births:
                target = self.rows[key]
                if not target.alive or self.b.b.invincible(key, f):
                    continue
                if flags and flags.at(key, f).intersection(
                    ("TARGET_FREE", "INVINCIBLE", "TOWER_TARGET_FREE")
                ):
                    continue
                p = self.world.receiver_at(key, f)
                if p and cached_box_contact(p["row"], p["col"], target.radius, cells):
                    live[key] = target
                    self.last_positions[key] = (p["col"], p["row"], 0.0)
        for key in sorted(self.revealed - live.keys(), key=lambda k: self.world.births[k]["order"]):
            self.b.log("field_detached", operator_id=MANTRA, target=key)
        for key in live:
            if key not in self.revealed:
                self.b.log("field_attached", operator_id=MANTRA, target=key, revealed=True)
        if flags:
            flags.revealed.difference_update(self.revealed)
            flags.revealed.update(live)
        self.revealed = set(live)
        return live

    def _overflow(self, e, s, position=None):
        # A disappearing / escaped receiver no longer has a position in this frame.
        if e.id not in self.world.positions[self.b.frame]:
            position = self.last_positions[e.id]
        super()._overflow(e, s, position)

    def grant(self, actor=None):
        if self.slot == 3 and not self.closed:
            super().grant(actor)

    def _field(self):
        if self.slot == 3:
            super()._field()
            if self.active:
                for a in self.ext.pop(self.b.frame, ()):
                    if (a["row"], a["col"]) in self.wide:
                        self.grant()

    def atk(self):
        return self.b.attack(self.a, self.board.get("atk", 0) if self.active else 0)

    def _control_ticks(self, e):
        from math import ceil

        return ceil(self.control * self.b.b.resistance(e.id, self.b.frame))

    def interrupt_enemy(self, frame, key, position=None):
        target = self.rows[key]
        if not self.b.b.alive(key) or not self.interrupt(target):
            return True
        incoming = self.world.incoming
        if incoming and key in incoming.enemies:
            incoming.stun(key, target.stun_until)
        self.b.b.control(key, frame)
        return False

    def delay_for(self, key):
        return self.delay if self.can_interrupt(self.rows[key]) else None

    def objects(self):
        f = self.b.frame
        if self.end == f:
            self.cast_pending = None
            self.b.log("mantra_mode_end", operator_id=MANTRA, skill=self.slot)
        if self.mode == f:
            self.b.log("mantra_mode_start", operator_id=MANTRA, skill=self.slot)
        super().objects()

    def close(self):
        self.cast_pending = None
        super().close()

    def _attack_tick(self, f):
        if self.slot == 2:
            # S2 selects the next locked target in OBJECTS before the previous
            # chain connects. Dead locks restart the search on release.
            self._poll(f)
            self._flights()
        else:
            super()._attack_tick(f)

    def _poll(self, f):
        if self.slot != 2 or not self.active:
            return super()._poll(f)
        if self.poll == f:
            self._chain_start(f, False)

    def _chain_start(self, f, completed):
        if completed:
            cells = frozenset(self.base)
            rows = [self.world.receiver_at(k, f) for k, e in self.b.live.items() if not e.hidden]
            rows = [
                r
                for r in rows
                if r and cached_box_contact(r["row"], r["col"], self.rows[r["id"]].radius, cells)
            ]
            row = self.world.select(rows, f, frame_by_target={r["id"]: f for r in rows}) if rows else None
            primary = self.rows[row["id"]] if row else None
        else:
            candidates = self.b.targets(self.a, self.base)
            primary = candidates[0] if candidates else None
        if not primary:
            self.poll = f + 3
            return
        if primary.col != self.a.col:
            self.sign = 1 if primary.col > self.a.col else -1
        origin, _ = self.geometry(self.row(primary))
        release = f + self.chain["delay"] - int(not completed)
        self.cast_pending = dict(target=primary.id, born=release, position=origin, visited=[])
        self.poll = f + self.chain["period_frames"]
        self.b.log("mantra_chain_start", operator_id=MANTRA, target=primary.id, release_frame=release)

    def geometry(self, row):
        sign = self.sign if row["col"] == self.place["col"] else (1 if row["col"] > self.place["col"] else -1)
        return stationary_cast_mounts(
            self.b.tables,
            MANTRA,
            dict(action="Attack", first_key_seconds=0, playback_speed=1),
            self.place,
            row,
            self.face,
            static_mode_clips=("Default", "Idle", "Skill_2_Begin", "Skill_2_Loop", "Skill_2_End"),
            caster_face_sign=sign,
        )

    def coroutines(self):
        super().coroutines()
        f = self.b.frame
        shot = self.cast_pending
        if not shot or shot["born"] != f:
            return
        self.cast_pending = None
        key = shot["target"]
        if not self.rows[key].alive:
            self.b.log("locked_target_dead_at_release", operator_id=MANTRA, target=key, main_fired=0)
            self._chain_start(f, True)
            return
        shot["last_mount"] = self.geometry(self.world.receiver_at(key, f))[1]
        shot["power"] = self.atk()
        self.blasts.append(shot)
        self.b.log("projectile_release", source=MANTRA, target=key, projectile=self.chain["projectile"])

    def _flights(self):
        super()._flights()
        if not self.blasts:
            return
        f = self.b.frame
        states = self.b.receivers
        for shot in tuple(self.blasts):
            key, born, visited = shot["target"], shot["born"], shot["visited"]
            target = self.rows[key]
            alive = self.b.b.alive(key)
            if alive:
                row = self.world.by_id(key, f, projectile_born=born)
            else:
                if key not in self.deaths:
                    self.deaths[key] = (f, self.world.by_id(key, f, projectile_born=born))
                dead, last = self.deaths[key]
                row = last if f - dead < self.recycle else None
            if row:
                shot["last_mount"] = self.geometry(row)[1]
            speed = self.chain["bounce_speed"] if visited else self.chain["speed"]
            step = ordinary_trace_step(
                shot["position"], shot["last_mount"], effective_dt=self.b.dt, round_position=True, speed=speed
            )
            shot["position"] = step.position
            if not step.reached:
                continue
            if alive and row and not self.b.b.invincible(key, f) and key not in self.world.sleeping:
                state = self.state(target)
                power = shot["power"] if self.closed else self.atk()

                def arts(attack, output):
                    return self.b.arts(
                        self.a,
                        target,
                        attack,
                        output_raw=output,
                        kind="mantra_bounce_hit" if visited else "mantra_primary_hit",
                        release_frame=born,
                        bounce=len(visited),
                    )

                apply_mantra_hit(
                    self.b.tables,
                    self.card,
                    self.ev,
                    state,
                    f,
                    attack_q32=power,
                    arts_resistance_q32=0,
                    bounce=len(visited),
                    resolve_arts=arts,
                )
                self.b._settle(target, state)
                if not self.b.b.alive(key):
                    self.deaths[key] = (f, row)
            visited.append(key)
            if len(visited) <= self.chain["jumps"]:
                anchor = row or dict(row=step.position[1], col=step.position[0])
                successor = _next_receiver(
                    f,
                    anchor,
                    visited,
                    self.world,
                    states,
                    self.b.b.radii,
                    self.chain["radius"],
                    born,
                    eligible=lambda k, _: not self.rows[k].hidden,
                )
                if successor is not None:
                    next_row = self.world.by_id(successor, f, projectile_born=born)
                    shot.update(
                        target=successor,
                        position=shot["last_mount"] if row else step.position,
                        last_mount=self.geometry(next_row)[1],
                    )
                    self.b.log(
                        "change_bounce_target",
                        operator_id=MANTRA,
                        release_frame=born,
                        from_target=key,
                        to_target=successor,
                    )
                    continue
            self.blasts.remove(shot)
