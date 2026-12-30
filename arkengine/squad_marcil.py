"""Marcille's ordinary live actions, with a single mana account per card."""

from collections import defaultdict
from fractions import Fraction
from math import ceil

from .animated_attack_clock import attack_interval, projectile_timing, timed_attack
from .attack_range import cached_box_contact, range_cells
from .caster_model import _assets
from .caster_ranges import skill_range_cells
from .damage import HP_EPSILON
from .elemental_projectiles import ranged_shot_release, stable_enemy_mount, stationary_cast_mounts
from .eyja_ignition import ignition_circle_overlap
from .fixed import ONE
from .marcil_blast import blast_clock, blast_geometry
from .marcil_chant import UID as MARCIL
from .marcil_chant import resolve_chant_start
from .marcil_deploy import _birth, companion_deck_buff
from .marcil_mana import entry_mana
from .marcil_toggle import _attack_groups
from .module_effects import active_board, equipped_phase, talent_rows
from .mostima_aura import set_period
from .skill_recovery import RecoveryTimer, _divide, deploy_skill
from .stage_channel import object_position_frame
from .trace_motion import ordinary_trace_step
from .volley_damage import _raw_f32


class SquadMarcille:
    def __init__(self, b, actor):
        self.b, self.a = b, actor
        self.card = actor.card
        t = b.tables
        self.ev = _assets(t, self.card)
        self.face = "Back" if actor.direction == "UP" else "Front"
        self.slot = self.card["skill"]
        self.start = actor.deployed_frame
        self.setting = dict(placement=actor.place, rows=b.rows, cols=b.cols)
        self.groups = _attack_groups(self.ev)
        self.bb = {r["key"]: r["value"] for r in self.card["skill_row"]["blackboard"]}
        rows = [r for r in self.card["base_talents"] if r["prefabKey"] == "1"]
        self.talent = active_board(
            talent_rows(equipped_phase(t, self.card), 0, "1", rows),
            self.card["elite"],
            self.card["level"],
            self.card["potential"],
        )
        self.gauge, _ = deploy_skill(t, self.card, self.start, direction=actor.direction)
        self.step = _raw_f32(b.dt)
        history = b.mana_history
        entry = dict(frame=self.start, card_events=history)
        initial = b.b.request.get("marcil_entry_mana")
        if not history and initial is not None:
            entry = dict(frame=self.start, entry_mana=initial)
        self.mana = entry_mana(t, self.card, self.ev, entry, None)[0]
        history.append(dict(kind="deploy", frame=self.start))
        self.checked = self.mana
        self.power_timer = RecoveryTimer(_raw_f32(self.talent["interval"]))
        self.power_timer.remaining = 0
        self.born = self.start + _birth(t, self.card, self.ev, self.face)["born_exit_update"]
        self.poll = self.born + 1
        companion = companion_deck_buff(t, self.card, list(b.b.world.cards.values()))
        self.extra_speed = companion["affected"].get(MARCIL, {}).get("attack_speed_add_q32", 0) / ONE
        self.timings = {}
        self.mode = "Default"
        self.chant = self.pending = self.resume = self.ends = self.check_at = None
        self.main_end = self.late_cost = None
        self.events = defaultdict(list)
        self.closed = False
        self.flights = []
        self.grid = {}
        if self.slot == 1:
            triggers = self.ev["templates"]["marcil_s_1"]["eventToActions"]
            spend, _ = triggers["ON_OUTPUT_ATK_OR_HEAL"]
            check, _ = triggers["ON_BUFF_TRIGGER"]
            buff = next(
                x
                for c in self.ev["skill"]["components"]
                if c["script"] == "ActiveBuffAbility"
                for x in c["fields"]["_buffs"]
                if x["buffKey"] == "marcil_s_1"
            )
            self.cost, self.minimum = int(self.bb[spend["_spString"]]), int(self.bb[check["_checkKey"]])
            self.discard_period = _raw_f32(buff["triggerInterval"])
        elif self.slot == 2:
            self.setup_familiar()
        else:
            high = [
                (r, c)
                for r in range(b.rows)
                for c in range(b.cols)
                if b.scene.tile(r, c)["heightType"] == "HIGHLAND"
            ]
            _, area, _, shards = blast_geometry(t, self.card, self.ev, dict(self.setting, high_tiles=high))
            self.blast, self.shards = map(frozenset, (area, shards))
        self.log("marcil_entry", mana=self.mana, born_exit=self.born)

    @property
    def mana(self):
        return self.gauge.state.points

    @mana.setter
    def mana(self, value):
        self.gauge.state.points = value

    @property
    def recovery(self):
        # Button availability and aura recovery are distinct during the chant.
        return self.born if self.chant is None and self.mode == "Default" else self.b.frame + 1

    def log(self, kind, **data):
        self.b.log(kind, operator_id=MARCIL, **data)

    @property
    def powered(self):
        return self.checked >= self.talent["sp"]

    def attack(self):
        bonus = self.talent["atk"] if self.powered else 0
        if self.mode != "Default":
            bonus += self.bb["atk"]
        return self.b.attack(self.a, bonus)

    def close(self):
        if self.closed:
            return
        self.closed = True
        self.pending = self.chant = None
        self.events.clear()
        self.b.mana_history.append(dict(kind="finish", frame=self.b.frame, mana=self.mana))
        self.log("marcil_return", mana=self.mana)

    def start_chant(self, phase, *, automatic=False, same_tick=False):
        f = self.b.frame
        chant = resolve_chant_start(
            self.b.tables,
            self.ev,
            frame=f,
            phase=phase,
            facing=self.face,
            mana=self.mana,
            trigger="AUTO" if automatic else "MANUAL",
            owner_state="born" if f < self.born else "attack" if self.pending else "idle",
            first_object_tick=f if same_tick else f + 1,
        )
        if chant["cast_frame"] is None:
            self.log("skill_rejected", skill=self.slot, reason=chant["status"])
            return
        self.chant = chant
        self.ends = self.pending = None
        self.committed = False
        self.resume = None
        self.main_end = next(e["frame"] for e in chant["events"] if e["kind"] == "main_chant_succeeded")
        if not automatic:
            self.log("skill_pressed", skill=self.slot, mana=self.mana)
        self.log("chant_start", skill=self.slot, mana=self.mana, automatic=automatic)

    def switch(self, mode, reason):
        self.mode = mode
        self.pending = self.ends = None
        self.poll = self.b.frame + 1
        if mode == "S1":
            self.discard_timer = RecoveryTimer(self.discard_period)
        self.log("skill_mode", mode=mode, reason=reason, mana=self.mana)

    @property
    def additional_chant(self):
        return bool(
            self.slot == 3
            and self.chant
            and not self.committed
            and self.main_end <= self.b.frame < self.chant["cast_frame"]
        )

    @property
    def familiar_upgrade_ready(self):
        return self.mode == "S2" and self.mana >= self.gauge.state.cost

    def press(self, phase="after_tick"):
        f = self.b.frame
        if self.mode in ("S1", "S2"):
            self.log("skill_button", skill=self.slot, outcome="discarded")
            self.switch("Default", "manual_suspend")
            return
        if self.slot == 2:
            self.log("skill_rejected", reason="not_discardable")
            return
        if self.chant:
            if self.additional_chant:
                result = resolve_chant_start(
                    self.b.tables,
                    self.ev,
                    frame=self.chant["events"][0]["frame"],
                    phase=self.chant["events"][0]["phase"],
                    mana=self.chant["mana_at_trigger"],
                    facing=self.face,
                    repress_frame=f,
                )
                if any(e["kind"] == "additional_chant_stopped" for e in result["events"]):
                    self.chant = result
                    self.log("skill_pressed", skill=self.slot, mana=self.mana)
                    self.log("additional_chant_stopped", mana=self.mana)
                    self.commit()
                    return
            self.log("skill_rejected", reason="repress_unavailable")
            return
        self.start_chant(phase)

    def commit(self):
        self.committed = True
        self.chant["mana_at_commit"] = self.mana
        self.b.skill_started(self.a, self.b.frame)
        self.log("cast_commit", skill=self.slot, mana=self.mana)

    def _plan_blasts(self):
        # The credit on the first update after commit still counts. The
        # remaining mana is locked until the ability releases the gauge.
        clock = blast_clock(self.b.tables, self.ev, self.chant, mana_before_first_payment=self.mana)
        self.resume = clock["first_unblocked_recovery_tick"]
        born = None
        for e in clock["events"]:
            if e["kind"] == "projectile_release":
                born = e["frame"]
            if e["kind"] in ("high_tile_shards", "explosion_reach"):
                e = dict(e, projectile_born=born)
            self.events[e["frame"]].append(e)
        self.events[clock["ability_finish_frame"]].append(dict(kind="marcil_blast_end"))

    def _blast(self, event):
        b = self.b
        w = b.b.world
        f = b.frame
        shard = event["kind"] == "high_tile_shards"
        area = self.shards if shard else self.blast
        for t in tuple(b.live.values()):
            if t.hidden:
                continue
            k = t.id
            tick = object_position_frame(
                w.births[k],
                f,
                w.positions,
                w.active,
                k,
                observer_born=event["projectile_born"],
                observer_phase="COROUTINES",
                same_phase_rule=w.enemy_before_projectile,
            )
            pos = w.positions[tick].get(k)
            if pos is None or not cached_box_contact(*pos, t.radius, area):
                continue
            if shard:
                duration = (_raw_f32(self.bb["stun"]) + self.step - 1) // self.step
                if b.stun(t, duration, start=tick):
                    self.log("shard_stun", target=k, until=t.stun_until)
            else:
                b.arts(
                    self.a, t, self.attack(), scale_raw=_raw_f32(self.bb["atk_scale"]), kind="marcil_blast"
                )

    def _pay(self, count, method):
        self.mana = max(0, self.mana - count)
        self.log("mana_spent", cost=count, mana=self.mana, ability=method)

    def setup_familiar(self):
        self.summons = 0
        self.missiles = {}
        for item in self.ev["character"]["components"]:
            if item["script"] != "RangedAttack" or not item["path"].startswith("Modes/S2"):
                continue
            _, mode, _, _, name = item["path"].split("/")
            cfg = item["fields"]
            fields = {
                c["script"]: c["fields"]
                for c in self.ev["projectiles"][cfg["_projectileKey"]]["logic"]["components"]
            }
            self.missiles[mode, name] = (
                cfg,
                fields["CircleCollider2D"]["m_Radius"],
                fields["AdvancedMovement"]["_speed"],
                ceil(_raw_f32(fields["SimpleProjectile"]["_lifeTime"]) / self.step),
            )
        self.slow_ticks = ceil(_raw_f32(self.bb["attack@sluggish"]) / self.step)
        self.stun_ticks = ceil(_raw_f32(self.bb["attack@stun"]) / self.step)

    def _area_attack(self, point, radius, power, mode, target):
        row, col = point
        b = self.b
        for t in tuple(b.live.values()):
            if t.hidden or not ignition_circle_overlap(
                dict(row=row, col=col), dict(row=t.row, col=t.col), radius, t.radius
            ):
                continue
            b.arts(
                self.a,
                t,
                power,
                kind="marcil_skill_hit" if mode != "Default" else "marcil_ordinary_hit",
                mode=mode,
                radius=radius,
                primary=t.id == target,
            )
            if t.alive and not t.hp_locked and mode in ("S2", "S2+"):
                end = b.frame + ceil(self.slow_ticks * b.b.resistance(t.id, b.frame))
                b.slow(t, 0.8, end)
                self.log("familiar_slow", target=t.id, until=end)
                if mode == "S2+" and t.id == target and b.stun(t, self.stun_ticks):
                    self.log("familiar_stun", target=t.id, until=t.stun_until)

    def _launch(self, name, target, clock):
        b = self.b
        row = b.b.world.receiver_at(target, b.frame) if b.targets_by_key[target].alive else None
        if not row:
            return
        origin, _ = stationary_cast_mounts(
            b.tables,
            MARCIL,
            clock,
            self.a.place,
            row,
            self.face,
            caster_face_sign=1 if row["col"] > self.a.place["col"] else -1,
        )
        cfg, radius, speed, life = self.missiles[self.mode, name]
        self.flights.append(
            dict(
                target=target,
                dest=stable_enemy_mount(b.tables, row),
                center=(row["row"], row["col"]),
                position=origin,
                speed=speed,
                radius=radius,
                power=self.attack(),
                mode=self.mode,
                expiry=b.frame + life,
            )
        )
        self.log("projectile_release", target=target, projectile=cfg["_projectileKey"])

    def _move(self):
        b = self.b
        for shot in self.flights[:]:
            key = shot["target"]
            row = b.b.world.receiver_at(key, b.frame) if b.targets_by_key[key].alive else None
            if row:
                shot.update(dest=stable_enemy_mount(b.tables, row), center=(row["row"], row["col"]))
            motion = ordinary_trace_step(
                shot["position"], shot["dest"], effective_dt=b.dt, round_position=True, speed=shot["speed"]
            )
            shot["position"] = motion.position
            if motion.reached or b.frame >= shot["expiry"]:
                self._area_attack(shot["center"], shot["radius"], shot["power"], shot["mode"], key)
                self.flights.remove(shot)

    def _range(self):
        key = self.mode, self.powered
        if key not in self.grid:
            if self.mode == "Default" and self.slot != 1:
                cells = range_cells(self.card["base_range"], self.a.place, self.b.rows, self.b.cols)
            else:
                cells = skill_range_cells(
                    self.b.tables,
                    self.card,
                    dict(self.setting, upgraded=self.mode == "S2+", talent_powered=self.powered),
                )["cells"]
            self.grid[key] = frozenset(map(tuple, cells))
        return self.grid[key]

    def _timing(self, name):
        p = self.card["panel_attributes"]
        speed = self.b.attack_speed(
            self.a, self.extra_speed + (self.bb["attack_speed"] if self.mode == "S2+" else 0)
        )
        key = self.mode, name, speed
        if key not in self.timings:
            if self.mode in ("S2", "S2+"):
                period = attack_interval(p["baseAttackTime"], speed)
                shot = ranged_shot_release(
                    self.b.tables,
                    self.ev,
                    self.missiles[self.mode, name][0],
                    attack_frame=0,
                    attack_interval=period / ONE,
                    facing=self.face,
                    mode_path="Modes/" + self.mode,
                )
                self.timings[key] = projectile_timing(shot, period, self.step), shot["clock"]
            else:
                self.timings[key] = (
                    timed_attack(
                        self.b.tables, self.ev, self.face, "Attack", p["baseAttackTime"], speed, self.step
                    ),
                    None,
                )
        return self.timings[key]

    def _begin_attack(self):
        f = self.b.frame
        cells = self._range()
        opponents = self.b.targets(self.a, cells)
        self.poll = f + 3
        if opponents:
            key = opponents[0].id
            point = opponents[0].position
            name = "Power" if self.mana else "Normal"
        elif self.mode == "S1":
            injured = {
                k: v
                for k, v in self.b.b.units.items()
                if v.get("healable")
                and HP_EPSILON < v["hp"] < v["maximum"]
                and (v["placement"]["row"], v["placement"]["col"]) in cells
            }
            if not injured:
                return
            key = min(injured, key=lambda k: Fraction(injured[k]["hp"], injured[k]["maximum"]))
            name, point = "Heal", None
        else:
            return
        timing, clock = self._timing(name)
        self.pending = (f + timing.hit_delay, name, key, point, clock)
        self.ends = f + timing.end_delay
        self.poll = f + timing.repeat_frames(self.step)
        self.log(
            "marcil_attack_start",
            target=key,
            mode=self.mode,
            ability=name,
            output_frame=self.pending[0],
            mana=self.mana,
        )

    def _release(self):
        _, name, key, point, clock = self.pending
        self.pending = None
        b = self.b.b
        if clock is not None:
            self._launch(name, key, clock)
            return
        if name == "Heal":
            unit = b.units.get(key)
            if not unit or unit["hp"] <= HP_EPSILON:
                return
            amount = min(self.attack(), unit["maximum"] - unit["hp"])
            unit["hp"] += amount
            if key == b.uid:
                b.world.hp = unit["hp"]
            if b.world.incoming and key in b.world.incoming.units:
                b.world.incoming.units[key]["hp"] = unit["hp"]
            self.log("skill_heal", target=key, heal_q32=amount, ally_hp_q32=unit["hp"])
        else:
            target = self.b.targets_by_key[key]
            self._area_attack(
                target.position if target.alive else point,
                self.groups[self.mode][name],
                self.attack(),
                self.mode,
                key,
            )
        if self.mode == "S1":
            self._pay(self.cost, name)
            self.check_at = self.b.frame + 1

    def _recover(self):
        f = self.b.frame
        stop = self.mode != "Default" or bool(
            self.chant and f >= self.chant["cast_frame"] + 2 and (self.resume is None or f < self.resume)
        )
        rate = self.b.sp_rate(self.a) - 1
        period = _divide(ONE, _raw_f32(rate)) if rate > 0 else None
        set_period(self.gauge.state, period, stopped=stop)
        if self.gauge.state.advance(self.step, stopped=stop):
            self.log("aura_mana", mana=self.mana)

    def objects(self):
        self._move()
        if self.closed:
            return
        f = self.b.frame
        disabled = self.b.stunned(self.a)
        if disabled:
            self.pending = None
            if self.chant and not self.committed:
                self.chant = None
                self.poll = f + 1
                self.log("chant_interrupted", reason="stunned", mana=self.mana)
        payment = self.chant.get("mana_payment") if self.chant else None
        if payment and f == payment["frame"]:
            self._pay(payment["cost"], "familiar")
        self._recover()
        if (
            self.slot == 2
            and self.mode == "Default"
            and not self.chant
            and not disabled
            and f >= self.born
            and self.mana >= self.gauge.state.cost
        ):
            self.start_chant("before_coroutines", automatic=True, same_tick=True)
        if self.chant and f == self.chant["cast_frame"] and not self.committed:
            self.commit()
        if self.chant and f == self.chant["cast_frame"] + 1:
            if self.slot == 3:
                self._plan_blasts()
            else:
                self.chant = None
                if self.slot == 1:
                    self.switch("S1", "chant_complete")
                else:
                    self.summons += 1
                    self.switch("S2+" if self.summons > 1 else "S2", "chant_complete")
                    self.log("marcil_familiar", mana=self.mana, upgraded=self.summons > 1)

        self.late_cost = None
        for e in self.events.pop(f, ()):
            if e["kind"] == "spend_mana":
                if e["phase"] == "OBJECTS":
                    self._pay(e["cost"], "blast")
                else:
                    self.late_cost = e["cost"]
            elif e["kind"] in ("explosion_reach", "high_tile_shards"):
                self._blast(e)
            else:
                self.log(e["kind"], **{k: v for k, v in e.items() if k not in ("frame", "kind")})
        if self.power_timer.advance(self.step) or f == self.check_at:
            self.checked = self.mana
        if f == self.resume:
            self.chant = self.resume = None
            self.poll = f
        if (
            self.mode == "S1"
            and (self.discard_timer.advance(self.step) or f == self.ends)
            and self.mana < self.minimum
        ):
            self.switch("Default", "mana_below_minimum")
        if not disabled and self.pending is None and self.chant is None and f >= self.poll:
            self._begin_attack()

    def coroutines(self):
        if self.closed:
            return
        if self.late_cost is not None:
            self._pay(self.late_cost, "blast")
            self.late_cost = None
        if self.pending and self.pending[0] == self.b.frame:
            self._release()
