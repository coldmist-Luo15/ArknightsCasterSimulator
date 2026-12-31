"""Qanipalaat's channel in the ordinary battle, sharing receiver clocks, movement and SP."""

from .animated_attack_clock import attack_interval
from .caster_equipment_traits import _trait_values
from .caster_runtime import default_attack
from .caster_start import resolve_cast_start
from .elemental_projectiles import stationary_cast_mounts
from .five_star_skills import QANIK
from .fixed import mul
from .levitate import ordinary_levitate
from .qanik_aura import QanikAura, fragility_profile
from .qanik_link import lasso_end, lasso_profile
from .ranged_operator_battle import RangedOperatorBattle
from .skill_recovery import RecoveryTimer
from .squad_ranged import RangedMember
from .trace_motion import ordinary_trace_step
from .volley_damage import _raw_f32


class SquadQanik(RangedMember, RangedOperatorBattle):
    uid = QANIK

    def configure(self, tables, request):
        (self.ev, self.attack, self.animation, lasso, mover, periodic, derived, self.blast) = lasso_profile(
            tables, self.card
        )
        self.ordinary = default_attack(tables, self.uid)["fields"]
        self.elite_sp = int(_trait_values(self.card).get("sp", 0))
        self.aura_profile = fragility_profile(tables, self.card, self.ev)
        self.period = _raw_f32(periodic["triggerInterval"])
        self.speed = mover["_speed"]
        self.duration = self.bb[derived["_buff"]["durationKey"]]
        self.buff_ticks = (_raw_f32(self.card["skill_row"]["duration"]) + self.step - 1) // self.step
        self.link_ticks = (_raw_f32(lasso["_linkDuration"]) + self.step - 1) // self.step
        self.auras = {}
        self.links = {}
        self.harpoons = {}
        self.cast_frame = None
        self.recover_from = 0
        self.power = self.arena.attack(self.actor)

    def ground(self, frame):
        return [
            r
            for r in self.pool(frame, self.skill_cells, observer_born=frame)
            if not self.arena.targets_by_key[r["id"]].airborne
        ]

    def can_request_skill(self, frame):
        return not self.sp_locked(frame) and bool(self.ground(frame))

    def sp_locked(self, frame):
        return self.cast_frame is not None or frame < self.recover_from

    def button(self, frame, action):
        if self.sp_locked(frame) or self.sp.points < self.sp.cost:
            self.log("skill_rejected", frame, reason="sp_not_ready", sp=self.sp.points)
            return
        pool = self.ground(frame)
        if not pool:
            self.log("skill_rejected", frame, reason="no_eligible_ground_target")
            return
        cast = resolve_cast_start(
            self.tables,
            self.ev,
            frame=frame,
            phase=action.get("phase", "after_tick"),
            facing=self.view,
            direction=self.placement["direction"],
            sp=self.sp.points,
            owner_state="attack" if self.pending else "idle",
        )
        if cast["cast_frame"] is None:
            self.log("skill_rejected", frame, reason=cast["status"])
            return
        self.cast_frame = cast["cast_frame"]
        self.sp.points = cast["sp_after"]
        event = next(e for e in cast["events"] if e["kind"] == "projectile_release")
        self.release = event["frame"]
        for _ in range(min(len(pool), int(self.bb["max_target"]))):
            row = self.world.select(pool, frame, frame_by_target={r["id"]: frame for r in pool})
            self.harpoons[row["id"]] = None
            pool.remove(row)
        event["targets"] = list(self.harpoons)
        for shot in self.pending:
            self.log(
                "ordinary_windup_interrupted",
                frame,
                target=shot["target"],
                cancelled_release=shot["release_frame"],
            )
        self.pending.clear()
        self.events.extend(cast["events"])

    def tick(self, frame):
        if not self.world.present or self.generation == frame:
            return
        self.power = self.arena.attack(self.actor)
        locked = self.sp_locked(frame)
        self.sp.advance(self.step, stopped=locked)
        if locked or self.stunned(self.uid, frame) or frame < self.next_attack:
            return
        rows = self.pool(frame, self.cells)
        if not rows:
            self.next_attack = frame + 3
            return
        row = self.world.select(rows, frame)
        shot = self.release_attack(
            frame,
            row,
            self.ordinary,
            attack_interval(self.panel["baseAttackTime"], self.arena.attack_speed(self.actor)),
            power=self.power,
        )
        self.log("attack_start", frame, target=row["id"], release_frame=shot["release_frame"])

    def damage(self, frame, key, scale, kind, *, power=None, **data):
        aura = self.auras.get(key)
        return self.arena.b.magic(
            frame,
            self.uid,
            key,
            mul(self.power if power is None else power, _raw_f32(scale)),
            kind,
            source_card=self.card if not self.closed else None,
            operator_id=self.uid,
            air_fragile=bool(aura and aura.weak),
            **data,
        )

    def impact(self, frame, row, shot):
        key = row["id"]
        live = not self.closed and self.generation == shot["generation"]
        grant = 0
        if live and row["level"] in ("ELITE", "BOSS") and not self.sp_locked(frame):
            grant = min(self.sp.maximum - self.sp.points, self.elite_sp)
        if self.damage(
            frame,
            key,
            1,
            "projectile_hit",
            power=None if live else shot["power"],
            projectile=shot["projectile"],
            target_airborne=self.arena.targets_by_key[key].airborne,
            module_sp=grant,
        ):
            self.sp.points += grant

    def land(self, frame, key):
        link = self.links[key]
        if not link["lifted"]:
            return
        link["lifted"] = False
        row, col = link["center"]
        self.log("levitate_finish", frame, target=key, row=row, col=col)
        # The finishing receiver's update precedes that of younger neighbours.
        born = self.world.births[key]["frame"]
        radius2 = self.blast["_radius"] ** 2
        for enemy in self.world.snapshot(frame, observer_born=born):
            who = enemy["id"]
            dist = (enemy["row"] - row) ** 2 + (enemy["col"] - col) ** 2
            if abs(dist - radius2) < 1e-7:
                self.world.note_mount(who, frame, "qanik_landing_strict_center_radius")
            if dist < radius2:
                self.damage(frame, who, self.bb[self.blast["_damageScale"]], "landing_arts", centre=key)
                if who in self.links and not self.alive(who):
                    self.land(frame, who)

    def receiver_updates(self, frame):
        # On one receiver the final pulse and the landing both read the old
        # weakness. The following buff poll is the first to see ground again.
        retry = (frame - self.generation - 1) % 10 == 0
        for key in sorted(self.auras.keys() | self.links.keys(), key=lambda k: self.world.births[k]["order"]):
            target = self.arena.targets_by_key[key]
            aura = self.auras.get(key)
            earlier = self.generation < self.world.births[key]["frame"]
            if retry and earlier and aura:
                aura.retry(target.airborne, target.hidden)
            link = self.links.get(key)
            if link:
                if target.alive and frame <= link["buff_end"] and link["timer"].advance(self.step):
                    self.damage(frame, key, self.bb["trigger_atk_scale"], "link_arts")
                if not target.alive or not self.arena.lift.lifted(key, frame):
                    self.land(frame, key)
            if not target.alive or not aura:
                continue
            before = aura.weak
            aura.tick(self.step, target.airborne)
            if before != aura.weak:
                self.log(
                    "qanik_fragility_applied" if aura.weak else "qanik_fragility_removed",
                    frame,
                    target=key,
                    reason="receiver_poll",
                )
            if retry and not earlier:
                aura.retry(target.airborne, target.hidden)

    def contact(self, frame):
        contacts = {t.id: t for t in self.arena.aura_targets(self.cells)}
        for key in tuple(self.auras):
            if key not in contacts:
                self.remove_aura(frame, key, "contact_exit")
        for key, t in contacts.items():
            if key not in self.auras:
                aura = QanikAura(self.aura_profile, external_clock=True)
                self.states[key].qanik_auras[self.uid] = self.auras[key] = aura
                aura.contact(True, t.airborne, t.hidden)

    def remove_aura(self, frame, key, reason):
        self.states[key].qanik_auras.pop(self.uid, None)
        if self.auras.pop(key).weak:
            self.log("qanik_fragility_removed", frame, target=key, reason=reason)

    def hit(self, frame, key, row):
        lift = self.arena.lift
        effect = ordinary_levitate(
            self.duration,
            dict(
                raw_airborne=self.arena.targets_by_key[key].raw_airborne,
                mass_level=self.arena.mass(key),
                levitate_immune=row["levitate_immune"],
                levitate_sequence=int(lift.lifted(key, frame)),
            ),
        )
        self.log("lasso_hit", frame, target=key, **effect)
        if effect["levitate_applied"]:
            lift.apply(frame, key, self.release, effect["initial_levitate_lifetime_q32"], source=self.uid)
        self.links[key] = dict(
            timer=RecoveryTimer(self.period),
            buff_end=frame + self.buff_ticks,
            expiry=frame + self.link_ticks,
            lifted=effect["levitate_applied"] and lift.lifted(key, frame),
            center=(row["row"], row["col"]),
        )

    def advance_lasso(self, frame):
        for key, flight in tuple(self.harpoons.items()):
            row = self.world.by_id(key, frame, projectile_born=self.release) if self.alive(key) else None
            if row is None:
                self.log("link_stopped", frame, target=key, reason="receiver_gone", phase="OBJECTS")
            elif flight is None:
                self.harpoons[key] = stationary_cast_mounts(
                    self.tables,
                    self.uid,
                    dict(action="Skill_Begin"),
                    self.placement,
                    row,
                    self.view,
                    sample_seconds=0,
                )
                continue
            else:
                pos, goal = flight
                moved = ordinary_trace_step(
                    pos, goal, effective_dt=self.dt, round_position=True, speed=self.speed
                )
                if not moved.reached:
                    self.harpoons[key] = (moved.position, goal)
                    continue
                self.hit(frame, key, row)
            del self.harpoons[key]

    def after_frame(self, frame):
        self.bolts(frame)
        if self.closed:
            return
        if self.cast_frame is not None and frame >= self.release:
            self.advance_lasso(frame)
        self.contact(frame)
        if self.cast_frame is None or frame < self.release:
            return
        phase = "OBJECTS"
        for key, link in tuple(self.links.items()):
            timeout = frame >= link["expiry"]
            if not timeout and self.arena.targets_by_key[key].alive:
                continue
            reason = "timeout" if timeout else "hp_zero" if not self.states[key].hp else "receiver_gone"
            stopped = "OBJECTS" if timeout else "COROUTINES"
            if not timeout:
                phase = stopped
            self.log("link_stopped", frame, target=key, reason=reason, phase=stopped)
            self.land(frame, key)
            del self.links[key]
        if self.links or self.harpoons:
            return
        self.log("all_links_invalid", frame)
        end, tail = lasso_end(
            self.tables, self.card, self.view, self.attack, self.animation, self.cast_frame, frame, phase
        )
        self.events.extend(dict(frame=f, kind=k) for f, k in tail)
        self.recover_from = end + 2
        self.cast_frame = None
        self.next_attack = self.recover_from

    def clear_owner(self):
        for key in tuple(self.auras):
            self.remove_aura(self.frame, key, "owner_left")
        for key, link in self.links.items():
            if link["lifted"]:
                self.world.note_mount(key, self.frame, "qanik_channel_ends_on_owner_exit")
                self.land(self.frame, key)
                lift = self.arena.lift.active[key]
                lift.expires = min(lift.expires, lift.frame + 1)
            self.log("link_stopped", self.frame, target=key, reason="owner_left", phase="OBJECTS")
        self.harpoons.clear()
        self.links.clear()
        super().clear_owner()
