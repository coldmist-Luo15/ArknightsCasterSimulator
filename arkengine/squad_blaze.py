"""烛煌的火圈宿主、地火、弹药和重燃直接读写本局的战斗对象。"""

from collections import defaultdict
from functools import partial

from .animated_attack_clock import attack_interval
from .blaze_field import fire_tile
from .blaze_rekindle import BlazeRekindle
from .blaze_stage import blaze_profile, ring_overlap
from .caster_ammo import CasterAmmoCounter
from .caster_cast import run_committed_cast
from .caster_equipment_traits import _trait_values
from .caster_start import resolve_cast_start
from .elemental_casters import BLAZE, _board
from .eyja_ignition import ignition_circle_overlap
from .fixed import ONE, mul
from .ranged_operator_battle import RangedOperatorBattle
from .skill_recovery import RecoveryTimer
from .squad_ranged import RangedMember
from .volley_damage import _raw_f32


class SquadBlaze(RangedMember, RangedOperatorBattle):
    uid = BLAZE

    def configure(self, tables, request):
        self.controls = defaultdict(list)
        for effect in request.get("owner_channel_events", ()):
            if effect.get("target", self.arena.b.uid) == self.uid:
                self.controls[effect["frame"]].append(effect)
        self.disarmed = False
        self.disabled_until = -1
        self.p = blaze_profile(self.ev, self.slot, self.bb, self.panel, self.step)
        self.trait, self.talent = _trait_values(self.card), _board(self.card, 0, "1")
        self.scale = _raw_f32(self.trait.get("damage_scale", 1))
        self.life = BlazeRekindle(tables, self.card, self.ev, self.world, self.events)
        self.period = attack_interval(self.panel["baseAttackTime"], self.panel["attackSpeed"])
        self.cast = self.counter = self.loss = None
        self.boost_until = self.restore = self.unblock = self.attack_end = -1
        self.last_pulse_frame = -1
        self.shells, self.rings, self.fields, self.dots = [], {}, set(), {}

    def deploy(self, frame, place):
        super().deploy(frame, place)
        self.born = self.next_attack
        self.clock = run_committed_cast(
            self.tables, self.ev, horizon=0, facing=self.view, direction=place["direction"]
        ).get("natural_end")
        self.arena.b.resolve_hp[self.uid] = self.receive
        self.healable = self.units[self.uid]["healable"]
        for key, state in self.states.items():
            state.before_fire_break = self.before_burst
            state.after_fire_break = partial(self.after_burst, key)

    def owner_report(self):
        return dict(reborn_mode=self.life.mode, ammunition=self.counter.remaining if self.counter else None)

    def clear_fields(self, frame):
        if self.fields:
            self.log("burning_tiles_cleared", frame, tiles=sorted(self.fields))
            self.fields.clear()
            self.dots.clear()

    def cancel(self, frame):
        self.cast = self.counter = self.loss = None
        self.pending.clear()
        self.events.scheduled.clear()
        self.restore = self.unblock = self.boost_until = -1
        self.clear_fields(frame)

    def clear_owner(self):
        self.cancel(self.frame)
        self.arena.b.resolve_hp.pop(self.uid, None)
        for state in self.states.values():
            state.before_fire_break = state.after_fire_break = None
        self.rings.pop(self.uid, None)
        super().clear_owner()

    def active(self, frame):
        return self.slot != 1 and self.cast is not None and frame >= self.cast["spell_frame"]

    def power(self, frame):
        bonus = self.trait.get("atk", 0) if frame < self.boost_until else 0
        if self.active(frame):
            bonus += self.bb["atk"]
        return self.arena.attack(self.actor, bonus=bonus)

    def vulnerable(self, frame, key):
        return self.alive(key) and key not in self.world.sleeping and not self.invincible(key, frame)

    def arts(self, frame, key, power, kind, *, ratio=0, **data):
        if not self.vulnerable(frame, key):
            return
        state = self.states[key]
        before = state.hp
        if kind == "ring_hit":
            # 火圈在施加时取攻击力。持有者不是伤害来源，也不借用术师的法穿。
            hit = state.receive_ordinary(
                frame,
                source=None,
                damage_type="arts",
                attack_q32=power,
                mitigation_q32=_raw_f32(self.world.stats[key]["res"]) + state.res_add,
            )
            self.log(
                kind,
                frame,
                source=None,
                target=key,
                attack_q32=power,
                damage_q32=hit["damage_q32"],
                hp_after_q32=state.hp,
                **data,
            )
            self.after_hit(frame, key, hit["damage_q32"])
        else:
            self.arena.b.magic(
                frame,
                self.uid,
                key,
                power,
                kind,
                operator_id=self.uid,
                source_card=self.card,
                output_scale_q32=self.scale if state.burst else ONE,
                **data,
            )
        if ratio:
            state.apply_buildup(frame, "FIRE", mul(abs(before - state.hp), _raw_f32(ratio)))

    def before_burst(self, frame):
        if not self.world.present:
            return
        if self.trait.get("atk"):
            self.boost_until = frame + self.ticks(self.trait["duration"])
        maximum = self.life.max_hp
        self.world.hp = min(maximum, self.world.hp + mul(maximum, _raw_f32(self.talent["hp_ratio"])))
        if self.life.finish_if_full(frame, self.view):
            self.on_full(frame)
        if self.active(frame) and self.counter and not self.counter.ready_to_reset:
            self.counter.recover(frame, int(self.bb["ammo_recover"]), skip_limit_check=True)
            self.events.append(self.counter.events[-1])

    def after_burst(self, key, frame):
        if not self.world.present:
            return
        state = self.states[key]
        bonus = state.apply_elemental_hp(
            frame,
            mul(self.power(frame), _raw_f32(self.talent["ep_damage_scale"])),
            source="blaze_burst_talent",
            output_scale_q32=self.scale,
        )
        self.log(
            "burn_burst",
            frame,
            target=key,
            bonus_element=bonus,
            hp_after_q32=state.hp,
            source_hp_q32=self.world.hp,
        )

    def receive(self, frame, source, hp, loss, meta):
        if loss <= 0 or not self.world.present:
            return hp
        self.world.hp = hp
        previous = self.life.mode
        counter = self.life.counter
        if previous == "down" and counter and source in self.states:
            self.arts(
                frame,
                source,
                mul(self.power(frame), _raw_f32(counter["damage_scale"])),
                "reborn_retaliation",
                ratio=counter["ep_damage_ratio"],
            )
        self.life.damage(frame, loss, meta.get("damage_type", "PHYSICAL"), self.view)
        if previous == "normal" and self.life.mode == "falling":
            self.cancel(frame)
            self.units[self.uid]["healable"] = False
            self.disabled_until, self.disarmed = -1, False
        return self.world.hp

    def on_full(self, frame):
        if self.life.counter:
            before = self.sp.points
            self.sp.points = min(self.sp.maximum, before + int(self.life.counter["sp"]))
            self.log("reborn_sp", frame, sp=self.sp.points, gained=self.sp.points - before)
        for row in self.world.snapshot(frame):
            key = row["id"]
            if not self.vulnerable(frame, key) or not ignition_circle_overlap(
                self.placement, row, self.life.radius, self.radii[key]
            ):
                continue
            target = self.arena.targets_by_key[key]
            if self.arena.stun(target, self.ticks(self.life.stun_seconds)):
                self.log("reborn_stun", frame, target=key, until=target.stun_until)

    def choose_host(self):
        # Only operator cards. The deployment record distinguishes a new copy on the same tile.
        candidates = [
            (uid, place)
            for uid, place in self.orders.placed.items()
            if uid in self.units
            and self.units[uid].get("manual_operator")
            and self.units[uid]["hp"] > 0
            and (place["row"], place["col"]) in self.cells
        ]
        return max(
            candidates, key=lambda pair: (self.units[pair[0]]["maximum"], pair[1]["frame"]), default=None
        )

    def attach(self, frame):
        uid, place = self.host
        if self.orders.placed.get(uid) is not place:
            self.log("ring_target_gone", frame, host=uid)
            return
        ring = self.rings.get(uid)
        if ring is None or ring["place"] is not place:
            ring = self.rings[uid] = dict(place=place, timer=RecoveryTimer(_raw_f32(self.bb["interval"])))
        ring.update(power=self.power(frame), expiry=frame + self.ticks(self.bb["max_duration"]))
        self.log("ring_attached", frame, host=uid, atk_snapshot_q32=ring["power"], expiry=ring["expiry"])

    def pulse_rings(self, frame):
        # An early withdraw may move this handler to detached within the same frame.
        if frame == self.last_pulse_frame:
            return
        self.last_pulse_frame = frame
        for uid, ring in tuple(self.rings.items()):
            place = ring["place"]
            if self.orders.placed.get(uid) is not place or self.units.get(uid, {}).get("hp", 0) <= 0:
                self.rings.pop(uid)
                self.log("ring_lost_host", frame, host=uid)
                continue
            if ring["timer"].advance(self.step):
                for row in self.world.snapshot(frame, observer_born=place["frame"]):
                    key = row["id"]
                    if self.vulnerable(frame, key) and ring_overlap(
                        self.world, frame, self.p.ring_radius, place, row, self.radii[key]
                    ):
                        self.arts(
                            frame,
                            key,
                            mul(ring["power"], _raw_f32(self.bb["atk_scale"])),
                            "ring_hit",
                            host=uid,
                            ratio=self.bb["element_multiplier"],
                        )
            if frame >= ring["expiry"]:
                del self.rings[uid]

    def field_contacts(self, frame, *, new=None):
        # Keep the scene order for simultaneous bursts, including reloads and HP changes.
        for key in self.states:
            if key not in self.world.active[frame] and key not in self.dots:
                continue
            row = self.world.receiver_at(key, frame) if self.alive(key) else None
            cell = (
                fire_tile(row["row"], row["col"])
                if row and not self.arena.targets_by_key[key].airborne
                else None
            )
            if new is not None and cell != new:
                continue
            if key in self.dots:
                previous, timer = self.dots[key]
                if cell != previous:
                    del self.dots[key]
                    self.log("burning_tile_leave", frame, target=key, tile=previous)
                elif new is None and timer.advance(self.step):
                    self.arts(
                        frame,
                        key,
                        mul(self.power(frame), _raw_f32(self.bb["atk_scale"])),
                        "burning_tile_pulse",
                        position=self.world.positions[frame][key],
                        ratio=self.bb["element_damage_scale"],
                    )
            if cell in self.fields and key not in self.dots:
                timer = RecoveryTimer(_raw_f32(self.p.field_interval))
                timer.remaining = 0
                self.dots[key] = cell, timer
                self.arena.movement(key)
                self.log(
                    "burning_tile_enter",
                    frame,
                    target=key,
                    tile=cell,
                    position=self.world.positions[frame][key],
                )

    def sp_locked(self, frame):
        return self.cast is not None or frame < self.unblock

    def can_request_skill(self, frame):
        return (
            self.slot != 1
            and self.life.mode == "normal"
            and not self.sp_locked(frame)
            and frame > self.disabled_until
        )

    def start(self, frame, phase):
        automatic = self.slot == 1
        if automatic:
            self.host = self.choose_host()
            if self.host is None:
                return
        cast = resolve_cast_start(
            self.tables,
            self.ev,
            frame=frame,
            phase=phase,
            facing=self.view,
            direction=self.placement["direction"],
            trigger="AUTO" if automatic else "MANUAL",
            owner_state="attack" if frame < self.attack_end else "idle",
            sp=self.sp.points,
        )
        if cast["cast_frame"] is None:
            self.log("skill_rejected", frame, reason=cast["status"])
            return
        self.cast = cast
        self.events.extend(cast["events"])
        self.pending.clear()
        if self.clock:
            self.restore = cast["cast_frame"] + self.clock["end"]
            self.unblock = cast["cast_frame"] + self.clock["first_recovery_tick"]
        if frame == cast["cast_frame"]:
            self.sp.points = cast["sp_after"]

    def button(self, frame, action):
        if self.active(frame) and self.counter and self.counter.remaining:
            self.counter.discard(frame)
            self.events.append(self.counter.events[-1])
            self.log("skill_pressed", frame, reason="discard_ammo")
        elif self.can_request_skill(frame) and self.sp.points >= self.sp.cost:
            self.start(frame, action.get("phase", "after_tick"))
        else:
            self.log(
                "skill_rejected",
                frame,
                sp=self.sp.points,
                reason=self.life.mode if self.life.mode != "normal" else "sp_not_ready",
            )

    def progress_cast(self, frame):
        if frame == self.cast["cast_frame"]:
            self.sp.points = self.cast["sp_after"]
        if frame == self.cast["spell_frame"]:
            if self.slot == 1:
                self.attach(frame)
            else:
                self.next_attack = frame + 1
                data = {}
                if self.slot == 3:
                    self.counter = CasterAmmoCounter(self.ev)
                    self.loss = RecoveryTimer(_raw_f32(self.p.loss_interval))
                    data["ammunition"] = self.counter.remaining
                self.log("skill_mode", frame, **data)
        if self.counter and self.counter.owner_tick(frame):
            self.events.append(self.counter.events[-1])
            self.restore, self.unblock = frame + 1, frame + 2
        if frame == self.restore:
            self.cast = self.counter = self.loss = None
            self.pending.clear()
            self.next_attack = frame + 1
            self.log("restore_default_attack", frame)
            self.clear_fields(frame)

    def health_cost(self, frame, key):
        cost = mul(self.life.max_hp, _raw_f32(self.bb[key]))
        self.receive(frame, self.uid, self.world.hp, cost, {"damage_type": "HP_LOSS"})
        self.log("skill_hp_loss", frame, source_hp_q32=self.world.hp)

    def owner_controls(self, frame):
        for effect in self.controls.get(frame, ()):
            kind = effect["kind"]
            if self.life.mode != "normal" and kind in (
                "stunned",
                "frozen",
                "doze",
                "asleep",
                "unable_to_act",
            ):
                self.log("reborn_control_immune", frame, effect=kind)
            elif kind in ("disarm_on", "disarm_off"):
                self.disarmed = kind == "disarm_on"
                if self.disarmed:
                    self.pending.clear()
            elif kind in (
                "stunned",
                "frozen",
                "levitated",
                "palsying",
                "doze",
                "asleep",
                "unable_to_act",
                "interrupt",
            ):
                self.disabled_until = max(self.disabled_until, effect.get("end_frame", frame))
                self.pending.clear()

    def tick(self, frame):
        if self.controls:
            self.owner_controls(frame)
        if self.life.mode != "normal":
            for heal in self.arena.b.ally_heals.get(frame, ()):
                if heal["target"] == self.uid:
                    self.log(
                        "ally_heal",
                        frame,
                        target=self.uid,
                        source=heal.get("source"),
                        heal_q32=0,
                        restored_q32=0,
                        source_hp_q32=self.world.hp,
                    )
            phase = self.life.tick(frame, self.view)
            if phase == "full":
                self.on_full(frame)
            elif phase == "ready":
                self.units[self.uid]["healable"] = self.healable
                self.next_attack = frame + 1
        if self.rings:
            self.pulse_rings(frame)
        if self.cast:
            self.progress_cast(frame)
        if frame > self.generation and not self.sp_locked(frame):
            step = self.step
            bonus = self.trait.get("sp_recovery_per_sec")
            if bonus and any(self.states[r["id"]].burst for r in self.pool(frame, self.cells)):
                step += mul(self.step, _raw_f32(bonus))
            self.sp.advance(step)
            if (
                self.life.mode == "normal"
                and self.slot == 1
                and self.sp.points >= self.sp.cost
                and frame >= self.born
                and frame > self.disabled_until
                and not self.stunned(self.uid, frame)
            ):
                self.start(frame, "before_coroutines")
        if self.active(frame):
            if self.loss and frame > self.cast["spell_frame"] and self.loss.advance(self.step):
                self.health_cost(frame, "lose_hp_scale")
            if self.fields:
                self.field_contacts(frame)
        if (
            self.life.mode != "normal"
            or frame < self.next_attack
            or frame <= self.disabled_until
            or self.disarmed
            or self.stunned(self.uid, frame)
        ):
            return
        if self.cast and not self.active(frame) or self.counter and self.counter.ready_to_reset:
            return
        self.try_attack(frame)

    def try_attack(self, frame):
        active = self.active(frame)
        pool = {r["id"]: r for r in self.pool(frame, self.skill_cells if active else self.cells)}
        if not pool:
            self.next_attack = frame + 3
            return
        field = active and self.slot == 2
        limit = int(self.bb["attack@max_target"]) if field else 1
        keys = self.world.wave.attack_order(list(pool), frame, observer_born=self.generation)[:limit]
        row = pool[keys[0]]
        if self.counter:
            center = dict(row=row["row"], col=row["col"])
            self.shells.append(
                dict(
                    frame=frame + self.p.delay,
                    born=frame,
                    center=center,
                    target=keys[0],
                    power=self.power(frame),
                    generation=self.generation,
                )
            )
            self.counter.ability_event(frame, "spell_end")
            self.events.append(self.counter.events[-1])
            self.counter.ability_event(frame, "cast_end")
            self.log(
                "skill_projectile_release",
                frame,
                target=keys[0],
                center=center,
                projectile=self.p.shell_key,
                ammunition=self.counter.remaining,
            )
            self.next_attack = self.attack_end = frame + self.p.skill_wait
            return
        if field:
            self.health_cost(frame, "attack@hp_ratio")
            if self.life.mode != "normal":
                return
        shot = self.release_attack(
            frame,
            row,
            self.p.attack if field else self.p.ordinary,
            self.p.skill_period if field else self.period,
            mode="Modes/S2" if field else "Modes/Default",
            field=field,
        )
        self.pending.extend(dict(shot, target=key) for key in keys[1:])
        self.attack_end = frame + self.last_attack_timing.end_delay
        self.log(
            "field_attack_start" if field else "ordinary_attack_start",
            frame,
            target=keys[0],
            targets=keys,
            release_frame=shot["release_frame"],
        )

    def launch_projectile(self, frame, shot, row):
        shot["power"] = self.power(frame)
        super().launch_projectile(frame, shot, row)
        self.log(
            "field_projectile_release" if shot["field"] else "ordinary_projectile_release",
            frame,
            target=shot["target"],
        )

    def impact(self, frame, row, shot):
        field = shot["field"]
        current = self.world.present and shot["generation"] == self.generation
        key = row["id"]
        if not self.vulnerable(frame, key):
            return
        self.arts(
            frame,
            key,
            self.power(frame) if current else shot["power"],
            "field_projectile_hit" if field else "ordinary_projectile_hit",
        )
        if field and current and self.active(frame):
            cell = fire_tile(row["row"], row["col"])
            if cell not in self.fields:
                self.fields.add(cell)
                self.log("burning_tile_created", frame, target=key, tile=cell)
                self.field_contacts(frame, new=cell)

    def after_frame(self, frame):
        if self.closed and self.rings:
            self.pulse_rings(frame)
        self.bolts(frame)
        for shell in self.shells[:]:
            if shell["frame"] != frame:
                continue
            self.shells.remove(shell)
            for row in self.world.snapshot(frame, projectile_born=shell["born"]):
                key = row["id"]
                if (
                    not self.vulnerable(frame, key)
                    or key != shell["target"]
                    and not ignition_circle_overlap(
                        shell["center"], row, self.p.shell_radius, self.radii[key]
                    )
                ):
                    continue
                state = self.states[key]
                if state.burst == "FIRE":
                    power = (
                        self.power(frame)
                        if self.world.present and shell["generation"] == self.generation
                        else shell["power"]
                    )
                    bonus = state.apply_elemental_hp(
                        frame,
                        mul(power, _raw_f32(self.bb["attack@atk_scale"])),
                        source="blaze_s3",
                        output_scale_q32=self.scale,
                    )
                    self.log("skill_element_hit", frame, target=key, packet=bonus, hp_after_q32=state.hp)
                self.arts(frame, key, shell["power"], "skill_projectile_hit", center=shell["center"])
