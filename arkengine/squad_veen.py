"""Veen's storage, mode changes and in-flight volleys inside a live ordinary squad."""

from .animated_attack_clock import (
    AnimatedAttackClock,
    attack_animation,
    attack_interval,
)
from .baked_mount import single
from .caster_ammo import CasterAmmoCounter
from .caster_cast import run_committed_cast
from .caster_drone_chain_mystic import VEEN
from .caster_start import resolve_cast_start
from .chain_targets import projectile_hatred_tie
from .elemental_projectiles import stable_enemy_mount
from .fixed import ONE, mul
from .mystic_timing import fixed_wait_frames
from .ranged_operator_battle import RangedOperatorBattle
from .skill_recovery import RecoveryTimer
from .squad_ranged import RangedMember
from .trace_motion import ordinary_trace_step
from .veen_bounce_battle import _bounce_pool
from .veen_stage import veen_profile, veen_release
from .veen_storage import StorageToggle, storage_modifiers
from .volley_damage import _raw_f32


class SquadVeen(RangedMember, RangedOperatorBattle):
    uid = VEEN

    def configure(self, tables, request):
        (self.abilities, self.default, self.args, self.cap, self.merge, self.module_speed, self.settings) = (
            veen_profile(tables, self.card, self.ev)
        )
        self.talents = self.args[-1]
        self.stored = StorageToggle(1)
        self.merged = StorageToggle(self.merge)
        self.stored.attach_checker()
        self.merged.attach_checker()
        self.marks = {}
        self.polled = set()
        self.deaths = {}
        self.recycle = fixed_wait_frames(single(1.0 / self.dt))
        self.energy = self.stacks = 0
        self.ammo = int(self.bb["attack@trigger_time"]) if self.slot == 3 else None
        self.counter = self.attack_end = self.ammo_end = None
        self.cast = self.mode = self.restore = None
        self.recovery = 0
        self.cooldown = None
        self.launches = {}
        self.active = False

    def deploy(self, frame, place):
        super().deploy(frame, place)
        self.recovery = frame + 1
        if self.slot != 3:
            self.clock = run_committed_cast(
                self.tables,
                self.ev,
                horizon=fixed_wait_frames(single(self.card["skill_row"]["duration"] / self.dt)) + 8,
                facing=self.view,
                direction=place["direction"],
                effective_attack_interval=self.interval(True) / ONE,
                watched_buff_survives=True,
            )

    @property
    def stored_energy(self):
        return self.energy

    def interval(self, active):
        modifiers = storage_modifiers(
            self.stored.active, self.merged.active, self.talents[0], self.module_speed
        )
        speed = modifiers["attack_speed"]
        period = self.panel["baseAttackTime"]
        if active:
            period += self.bb.get("base_attack_time", 0)
            speed += self.bb.get("attack_speed", 0) + self.stacks * self.bb.get(
                "attack@veen_s_2_buff[stack].attack_speed", 0
            )
        return attack_interval(period, self.arena.attack_speed(self.actor, speed))

    def sp_locked(self, frame):
        return self.cast is not None or self.recovery is None or frame < self.recovery

    def button(self, frame, action):
        auto = self.slot == 1
        if self.sp_locked(frame):
            counter = self.counter
            if self.active and counter and counter.stop_frame is None and counter.remaining:
                counter.discard(frame)
                self.events.append(counter.events[-1])
                self.log("skill_pressed", frame, reason="manual_discard")
                self.ammo = 0
                self.ammo_end = frame
            else:
                self.log("skill_rejected", frame, reason="skill_active", sp=self.sp.points)
            return
        cast = resolve_cast_start(
            self.tables,
            self.ev,
            frame=frame,
            phase=action.get("phase", "after_tick"),
            trigger="AUTO" if auto else "MANUAL",
            sp=self.sp.points,
            facing=self.view,
            direction=self.placement["direction"],
        )
        if cast["status"] != "cast_and_active_buff_spell":
            self.log("skill_rejected", frame, reason=cast["status"], sp=self.sp.points)
            return
        self.cast = cast
        self.pressed = frame
        self.mode = cast["spell_frame"]
        self.counter = self.ammo_end = self.attack_end = None
        self.restore = None if self.slot == 3 else cast["cast_frame"] + self.clock["end_frame"]
        self.events.extend(cast["events"])

    def update_mode(self, frame):
        if self.cast and frame == self.pressed + 1:
            self.launches.clear()
        if self.cast and frame == self.cast["cast_frame"]:
            self.sp.points = self.cast["sp_after"]
            self.recovery = None if self.slot == 3 else frame + self.clock["first_unblocked_recovery_tick"]
            self.cast = None
        if frame == self.mode:
            self.active = True
            self.log("veen_mode_entry", frame, energy=self.energy)
            if self.slot == 3:
                self.counter = CasterAmmoCounter(self.ev, stored_on_attach=self.energy)
                self.ammo = self.counter.remaining
            self.next_attack = frame + 1
            self.cooldown = None
        counter = self.counter
        if counter and counter.ready_to_reset and counter.stop_frame is None and counter.owner_tick(frame):
            self.events.append(counter.events[-1])
            self.restore = frame + 1
        if frame == self.restore:
            self.launches.clear()
            self.log("restore_default_mode", frame)
            if self.slot == 3:
                self.recovery = frame + 1
            self.active = False
            self.stacks = 0
            self.next_attack = frame + 1
            self.cooldown = self.counter = self.attack_end = self.mode = None

    def tick(self, frame):
        if frame == self.generation:
            return
        self.polled.clear()
        self.update_marks(frame, self.generation)
        self.sp.advance(self.step, stopped=self.sp_locked(frame))
        for toggle in (self.stored, self.merged):
            toggle.observe_charge(self.energy)
            toggle.tick_checker()
        self.update_mode(frame)
        # SP is spent at commit. The attack controller is still switching until spell_on.
        if self.mode is not None and frame <= self.mode:
            return
        if self.stunned(self.uid, frame) or self.active and self.ammo_end is not None:
            return
        if self.cooldown and frame <= self.next_attack:
            self.next_attack = self.cooldown.reschedule(frame, self.next_attack, self.interval(self.active))
        if frame < self.next_attack:
            return
        rows = [
            r
            for r in self.pool(frame, self.skill_cells if self.active else self.cells)
            if r["id"] not in self.marks
        ]
        target = self.world.select(rows, frame) if rows else None
        if target is None and self.energy >= self.cap:
            self.next_attack = frame + 3
            self.cooldown = None
            return
        period = self.interval(self.active)
        action = (f"Skill_{self.slot}_" if self.active else "") + ("Attack" if target else "Charge")
        timing, clock = attack_animation(self.tables, self.ev, self.view, action, period, self.step)
        if target and target["col"] != self.placement["col"]:
            self.sign = 1 if target["col"] > self.placement["col"] else -1
        self.cooldown = AnimatedAttackClock(self.step)
        release = self.cooldown.start(frame, timing)
        self.launches[release] = (target, clock, frame, period / ONE, self.sign)
        self.log(
            ("attack_start" if self.active else "ordinary_attack_start") if target else "charge_start",
            frame,
            **(dict(target=target["id"]) if target else {}),
            energy=self.energy,
            period_seconds=period / ONE,
            action=action,
        )
        self.next_attack = frame + timing.repeat_frames(self.step)

    def launch(self, frame):
        target, clock, start, period, sign = self.launches.pop(frame)
        if target is None:
            self.energy = min(self.cap, self.energy + 1)
            if self.counter and self.active:
                self.counter.ability_event(frame, "charge_spell")
            self.log("stored", frame, energy=self.energy, merged=self.energy // self.merge)
            return
        key = target["id"]
        receiver = self.world.receiver_at(key, frame)
        if receiver is None or self.arena.targets_by_key[key].hidden:
            self.log("attack_target_invalid_at_release", frame, target=key)
            self.next_attack = frame + 1
            self.cooldown = None
            return
        self.stacks, self.ammo, self.attack_end, self.ammo_end = veen_release(
            self.tables,
            self.slot if self.active else 0,
            self.abilities if self.active else self.default,
            self.args,
            self.merge,
            self.settings,
            frame=frame,
            target=target,
            live_receiver=receiver,
            energy=self.energy,
            stacks=self.stacks,
            merged=self.merged.active,
            ammo=self.ammo,
            counter=self.counter,
            attack_start=start,
            period=period,
            step=self.step,
            clock=clock,
            placement=self.placement,
            view=self.view,
            release_sign=sign,
            projectiles=self.flights,
            log=self.events,
            bonus_atk=self.arena.b.flame_bonus,
        )
        self.energy = 0

    def damage(self, frame, key, power, kind, **data):
        hit = self.arena.b.magic(
            frame,
            self.uid,
            key,
            power,
            kind,
            source_card=None if self.closed else self.card,
            operator_id=self.uid,
            **data,
        )
        if hit and not self.alive(key):
            self.deaths[key] = (frame, self.world.receiver_at(key, frame))
        return hit

    def update_marks(self, frame, before):
        # Receiver updates precede older shots only if the receiver was allocated first.
        for key in sorted(self.marks, key=lambda k: self.world.births[k]["order"]):
            if key in self.polled or self.world.births[key]["frame"] >= before:
                continue
            self.polled.add(key)
            mark = self.marks[key]
            if self.alive(key) and self.world.receiver_at(key, frame):
                if mark["timer"].advance(self.step):
                    self.damage(
                        frame,
                        key,
                        _raw_f32(self.talents[1]["attack@value"] * mark["layers"]),
                        "warfare_dot",
                        layers=mark["layers"],
                    )
                mark["life"] -= self.step
                if mark["life"] > 0 and self.alive(key):
                    continue
            del self.marks[key]

    def mark(self, frame, key, shot):
        if self.world.births[key]["frame"] <= shot["release"]:
            self.polled.add(key)
        mark = self.marks.setdefault(key, dict(layers=0, timer=RecoveryTimer(ONE)))
        mark["layers"] = min(int(self.talents[1]["attack@max_stack_cnt"]), mark["layers"] + shot["layers"])
        mark["life"] = _raw_f32(self.talents[1]["attack@duration"])
        self.log("warfare_mark", frame, target=key, layers=mark["layers"])

    def bounce(self, frame, shot, enemy):
        birth = shot["release"]
        key = shot["target"]
        rows = {
            r["id"]: dict(r, radius=self.radii[r["id"]])
            for r in self.world.snapshot(frame, projectile_born=birth)
            if self.alive(r["id"]) and r["id"] not in self.world.sleeping
        }
        center = enemy if enemy else dict(id=key, row=shot["position"][1], col=shot["position"][0])
        next_key, why = _bounce_pool(
            rows,
            {k: self.states[k].hp for k in rows},
            center,
            shot["hits"],
            shot["radius"],
            frame=frame,
            nearest_tie=lambda keys: projectile_hatred_tie(self.world, keys, frame, birth),
            continuous=True,
        )
        if why:
            self.world.note_mount(key, frame, why)
        if next_key is None:
            return False
        receiver = rows[next_key]
        goal = stable_enemy_mount(self.tables, receiver)
        delta = (goal[0] - receiver["col"], goal[1] - receiver["row"], goal[2])
        shot.update(
            target=next_key,
            remaining=shot["remaining"] - 1,
            delay=single(self.bb["attack@delay"]),
            position=shot["last_mount"] if enemy is not None else shot["position"],
            speed=shot["bounce_speed"],
            hit_offset=delta,
            last_mount=goal,
        )
        self.log("bounce_lock", frame, target=next_key, remaining=shot["remaining"])
        return True

    def advance_shot(self, frame, shot):
        key = shot["target"]
        birth = shot["release"]
        self.update_marks(frame, birth + 1)
        alive = self.alive(key)
        if not alive and not shot["bouncing"]:
            return False
        if not alive and key not in self.deaths:
            self.deaths[key] = (
                frame,
                None if key in self.world.departed else self.world.receiver_at(key, frame),
            )
        if shot["delay"] > single(1e-5):
            shot["delay"] = single(shot["delay"] - self.dt)
            return True
        if alive:
            row = self.world.by_id(key, frame, projectile_born=birth)
        else:
            death, row = self.deaths[key]
            if frame - death >= self.recycle:
                row = None
        if row is None and not shot["bouncing"]:
            self.log("projectile_target_left_map", frame, target=key, release=birth)
            return False
        if row:
            dx, dy, z = shot["hit_offset"]
            shot["last_mount"] = (row["col"] + dx, row["row"] + dy, z + row.get("height_offset", 0))
        move = ordinary_trace_step(
            shot["position"],
            shot["last_mount"],
            effective_dt=self.dt,
            round_position=True,
            speed=shot["speed"],
        )
        shot["position"] = move.position
        if not move.reached:
            return True
        idx = sum(shot["hits"].values())
        if alive and row:
            power = shot["attack"]
            if shot["bouncing"]:
                power = mul(
                    power, _raw_f32(self.bb["attack@bounce_atk_scale" if idx else "attack@base_atk_scale"])
                )
            kind = "bounce_hit" if idx else "projectile_hit" if shot["skill"] else "ordinary_projectile_hit"
            if self.damage(
                frame,
                key,
                power,
                kind,
                release=birth,
                projectile_kind=shot["kind"],
                bounce_index=idx,
                position=[row["row"], row["col"]],
                skill_attack=shot["skill"],
            ) and self.alive(key):
                self.mark(frame, key, shot)
        else:
            self.log(
                "reached_invalid_target_mount" if row is None else "reached_retained_dead_target",
                frame,
                target=key,
                release=birth,
                bounce_index=idx,
            )
        shot["hits"][key] += 1
        return shot["bouncing"] and shot["remaining"] and self.bounce(frame, shot, row)

    def after_frame(self, frame):
        if self.closed:
            self.polled.clear()
        for shot in self.flights[:]:
            if not self.advance_shot(frame, shot):
                self.flights.remove(shot)
        self.update_marks(frame, frame + 1)
        if self.closed:
            return
        if self.counter and frame == self.attack_end:
            self.counter.ability_event(frame, "cast_end")
            if self.counter.ready_to_reset and self.counter.stop_frame is None and not self.counter.discarded:
                self.events.append(self.counter.events[-1])
        if frame in self.launches:
            self.launch(frame)
        if (
            self.slot == 1
            and not self.sp_locked(frame)
            and self.sp.points >= self.sp.cost
            and not self.stunned(self.uid, frame)
        ):
            self.button(frame, dict(phase="before_coroutines"))

    def clear_owner(self):
        self.launches.clear()
        super().clear_owner()
