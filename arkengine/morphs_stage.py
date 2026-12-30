"""Morpheus on a continuous V080 stage, including damage shared with her deployed Kaltons."""
from .animated_attack_clock import AnimatedAttackClock, attack_interval, projectile_timing
from .attack_range import circle_in_range, range_cells
from .caster_cast import run_committed_cast
from .caster_catalog import MORPHEUS
from .caster_equipment_traits import _trait_values
from .caster_start import resolve_cast_start
from .damage import HP_EPSILON, ordinary_arts_hit
from .elemental_casters import _board
from .elemental_projectiles import ranged_shot_release, stable_enemy_mount, stationary_cast_mounts
from .fixed import ONE, mul
from .ifrit_scorch import ScorchBurnGroup
from .morphs_dreams import Dreams
from .morphs_kaltons import Kaltons
from .necras_servants import tile_of
from .ranged_operator_battle import RangedOperatorBattle
from .skill_recovery import READY_EPSILON
from .trace_motion import ordinary_trace_step
from .volley_damage import _raw_f32


class MorpheusBattle(RangedOperatorBattle):
    uid = MORPHEUS

    def __init__(self, tables, request, releases):
        request = dict(request, actions=[dict(a, operator_id=a.get("operator_id", self.uid))
                       if a.get("kind") == "servant_withdraw" else a for a in request["actions"]])
        super().__init__(tables, request, releases)
        self.morphs_flights = self.flights
        self.configure_morpheus()
        self.kaltons = Kaltons(self)
        self.dreams = Dreams(self)

    def configure_morpheus(self):
        self.talent1 = _board(self.card, 0, "1")
        self.talent2 = _board(self.card, 1, "2")
        self.trait = _trait_values(self.card)
        self.attacks = {mode: next(c["fields"] for c in self.ev["character"]["components"]
                        if c["path"] == f"Modes/{path}/Body/Attack" and (c["script"] or "").startswith("RangedAttack"))
                        for mode, path in ((0, "Default"), (2, "S2"), (3, "S3"))}
        self.projectiles = {}
        for key in self.ev["projectiles"]:
            model = self.tables.flight_model(key)
            self.projectiles[key] = model["speed"], self.ticks(model["lifetime"])
        self.crash_key = "projectile_chr_morphs_ghost_dead"
        splash = self.ev["projectiles"][self.attacks[3]["_projectileKey"]]["logic"]
        self.splash_radius = next(c["fields"]["m_Radius"] for c in splash["components"] if c["script"] == "CircleCollider2D")
        self.base_power = _raw_f32(self.panel["atk"])
        self.mode, self.s1_stacks = 0, 0
        self.cast = self.windup = None
        self.attack_clock = AnimatedAttackClock(self.step)
        self.attack_periods = {}
        self.dead, self.penetration, self.dots = set(), {}, {}

    def sp_locked(self, frame):
        return self.cast is not None or frame != self.generation and frame < self.resume_sp

    def deploy(self, frame, place):
        super().deploy(frame, place)
        self.resume_sp = frame + 1
        self.attack_clock.reset()

    def clear_owner(self):
        super().clear_owner()
        self.attack_clock.reset()
        self.cast = self.windup = None
        self.mode = self.s1_stacks = 0
        self.penetration.clear()
        self.dots.clear()
        self.kaltons.queue.clear()
        self.kaltons.preferred.clear()
        for token in list(self.kaltons.live.values()):
            self.kaltons.remove(self.frame, token, "host_left")

    def sync_cards(self, frame):
        self.frame = frame
        # Aura and damage callbacks run before movement. A controlled enemy still occupies
        # its live position from the preceding tick, even after its original route would exit.
        for key, walk in self.walks.items():
            self.world.positions[frame][key] = walk.position
            if key in self.world.active[frame - 1]:
                self.world.active[frame].add(key)
            else:
                self.world.active[frame].discard(key)
        self.kaltons.update_tiles(frame)
        super().sync_cards(frame)
        self.dreams.advance(frame)
        for action in self.orders.orders.get(frame, ()):
            actor = action["operator_id"]
            if (actor != self.uid and actor not in getattr(self, "actors", {}) and
                    action.get("kind", "deploy") in ("deploy", "skill") and actor in self.units):
                self.world.wave.assumptions.append(dict(kind="rule_applied", frame=frame, target=actor,
                    rule="ally_uses_stage_receivers_and_supplied_combat_events", action=action.get("kind","deploy")))

    def overlap_at(self, action):
        if self.mode == 3 and action["operator_id"].startswith("char_"):
            return self.kaltons.at.get((action["row"], action["col"]))

    def replace_summon(self, frame, uid, actor):
        self.kaltons.damage(frame, uid, actor, 0, forced=True)

    def player_action(self, frame, action):
        if action.get("kind") == "servant_withdraw":
            cell = (action.get("row"), action.get("col"))
            if action.get("if_present") and action.get("operator_id",self.uid)!=self.uid:
                self.log("servant_withdraw_skipped", frame, operator_id=action["operator_id"], row=cell[0], col=cell[1], reason="not_deployed")
                return
            uid = self.kaltons.at.get(cell) if action.get("if_present") else action.get("servant") or self.kaltons.at.get(cell)
            if uid in self.kaltons.live:
                self.kaltons.remove(frame, self.kaltons.live[uid], "manual")
            elif action.get("if_present"):
                self.log("servant_withdraw_skipped", frame, operator_id=self.uid, row=cell[0], col=cell[1], reason="not_deployed")
            else:
                self.log("servant_withdraw_missed", frame, servant=uid)
        else:
            super().player_action(frame, action)

    def owner_cells(self):
        return self.skill_cells if self.mode == 3 else self.cells

    def capacity(self):
        return int(self.talent1["max_token_cnt"] + (self.bb["talent@skill_token_cnt_add"] if self.mode else 0))

    def power(self):
        skill = _raw_f32(self.bb["atk"]) if self.mode else 0
        return mul(self.base_power, ONE + getattr(self, "flame_bonus", 0) + skill)

    def blocks(self):
        return {key for uid in self.kaltons.live for key in self.blockers[uid].manager.blocked}

    def movement(self, key, frame):
        return key in self.dreams.asleep, False, 0

    def unblockable(self, key, frame):
        # Keep the previously verified blocker hand-off until control ends.
        # An ally's permission to deal damage is checked separately.
        return key in self.dreams.asleep or key in self.dreams.block_free

    def update_walks(self, frame):
        for key, state in self.states.items():
            if state.hp <= HP_EPSILON and key not in self.dead:
                self.death(frame, key)
        super().update_walks(frame)
        self.world.wave.flags.update_blocked({k for b in self.blockers.values() for k in b.manager.blocked}, frame)

    def targets(self, frame, cells, *, held=(), ground_only=False, allow_sleep=False, after=False):
        found = []
        # 物体按出生次序读取本帧或前一帧。保留两帧的并集及浮空重映射，仍按实例原序选靶。
        now = self.world.active.get(frame, ())
        prev = () if after else self.world.active.get(frame - 1, ())
        lifts = self.world.levitations
        for key in self.states:
            if key not in now and key not in prev and key not in lifts:
                continue
            if not self.alive(key) or not self.world.selectable(key, frame):
                continue
            if key in self.dreams.sleeping and not allow_sleep:
                continue
            row = self.world.receiver_at(key, frame) if after else self.world.by_id(key, frame)
            if row is None or ground_only and row.get("airborne"):
                continue
            if key in held or circle_in_range(row["row"], row["col"], self.radii[key], cells, box_query=True):
                found.append(key)
        return self.world.wave.attack_order(found, frame, observer_born=self.generation, after_objects=after)

    def owner_targets(self, frame, after=False):
        keys = self.targets(frame, self.owner_cells(), held=self.blocks(), allow_sleep=bool(self.mode), after=after)
        if self.mode == 2:
            keys.sort(key=lambda k: k not in self.dreams.active)
        return keys[:int(self.bb["attack@max_target"] if self.mode else 1)]

    def nearby(self, frame, center, radius, *, contact):
        found = []
        for key, pos in self.world.positions[frame].items():
            if not self.alive(key) or key not in self.world.active[frame]:
                continue
            flags = self.world.wave.flags.at(key, frame)
            if flags.intersection(("INVINCIBLE", "DISAPPEARED", "TARGET_FREE", "TOWER_TARGET_FREE")):
                continue
            reach = radius + (self.radii[key] if contact else 0)
            if (pos[0]-center[0])**2 + (pos[1]-center[1])**2 <= reach*reach:
                found.append(key)
        return self.world.wave.attack_order(found, frame, after_objects=True)

    def death(self, frame, key):
        if key in self.dead:
            return
        self.dead.add(key)
        pos = self.world.positions[frame].get(key) or self.world.positions.get(frame-1, {}).get(key)
        if self.world.present and pos and circle_in_range(*pos, self.radii[key], self.owner_cells(), box_query=True):
            preferred = tile_of(pos)
            self.log("morphs_death_listener", frame, target=key, preferred=preferred)
            self.kaltons.preferred.append((preferred, False))
            if len(self.kaltons.live) >= self.capacity():
                self.kaltons.attempt(frame, "enemy_defeated")
            else:
                self.kaltons.enqueue(frame, "enemy_defeated")

    def after_ally_damage(self, frame, key, amount):
        self.dreams.damage(frame, key, amount)
        if not self.alive(key):
            self.death(frame, key)

    def hit(self, frame, key, source, power, scale, kind, *, can_sleep=False, mark=False, generation=None):
        if not self.alive(key) or self.invincible(key, frame) or key in self.dreams.sleeping and not can_sleep:
            return
        attack = mul(power, _raw_f32(scale))
        own = self.world.present and (generation is None or generation == self.generation)
        stacks = self.penetration.get(key, 0) if own and source == self.uid else 0
        if own and source == self.uid and key in self.blocks():
            attack = mul(attack, _raw_f32(self.trait.get("atk_scale", 1)))
        penetration = stacks * _raw_f32(self.talent2.get("pen_per_stack", 0))
        if getattr(self, "shared_board", None):
            penetration += self.shared_board.penetration(source)
        state = self.states[key]
        res = _raw_f32(self.world.stats[key]["res"]) + state.res_add
        packet = state.receive_ordinary(frame, source=source, damage_type="arts", attack_q32=attack,
                                        mitigation_q32=res, fixed_res_penetration_q32=penetration)
        loss = packet["damage_q32"]
        self.log(kind, frame, source=source, target=key, damage_q32=loss, hp_after_q32=state.hp,
                 attack_q32=attack, penetration_stacks=stacks)
        if loss > 0:
            self.dreams.damage(frame, key, loss)
            if mark and own and self.talent2:
                cap = int(self.talent2["morphs_t_2[penetrate].max_stack_cnt"])
                self.penetration[key] = min(cap, self.penetration.get(key, 0)+1)
            if own and self.mode == 2 and self.alive(key) and self.rng.dice(self.bb["attack@sleep_prob"]):
                duration = self.ticks(self.bb["attack@sleep"] * self.resistance(key, frame))
                self.dreams.sleep(frame, key, frame + duration, source=source)
        if not self.alive(key):
            self.death(frame, key)

    def summon_damage(self, frame, holder, source, loss, damage_type):
        if holder in self.kaltons.live:
            return self.kaltons.damage(frame, holder, source, loss)

    def receive(self, frame, source, loss, damage_type):
        if self.mode == 3 and self.kaltons.live and damage_type in ("MAGICAL", "PHYSICAL"):
            token = min(self.kaltons.live.values(), key=lambda t: (t["hp"], -t["order"]))
            transfer = mul(loss, _raw_f32(self.bb["damage_ghost_scale"]))
            self.kaltons.damage(frame, token["id"], None, transfer)
            loss = mul(loss, ONE-_raw_f32(self.bb["damage_morphs_resistance"]))
            self.log("morphs_transfer", frame, source=source, servant=token["id"], transfer_q32=transfer, retained_q32=loss)
        super().receive(frame, source, loss, damage_type)
        return loss

    def hit_token(self, frame, uid, attack):
        t = self.kaltons.live.get(uid)
        if t:
            loss = ordinary_arts_hit(attack_raw=attack, resistance_raw=self.world.receiver.resistances[uid],
                                     hp_raw=t["hp"]).damage_raw
            applied, hp = self.kaltons.damage(frame, uid, self.uid, loss)
            self.log("morphs_token_hit", frame, servant=uid, attack_q32=attack, damage_q32=applied, hp_q32=hp)

    def button(self, frame, action):
        if self.cast or self.sp.points < self.sp.cost:
            self.log("skill_rejected", frame, operator_id=self.uid, skill=self.slot, sp=self.sp.points,
                     reason="skill_active" if self.cast else "insufficient_sp")
            return
        phase = action.get("phase", "after_tick")
        cast = resolve_cast_start(self.tables, self.ev, frame=frame, phase=phase, facing=self.view,
                                  direction=self.placement["direction"], sp=self.sp.points)
        self.windup = None
        self.attack_clock.reset()
        if self.slot == 1:
            clock = run_committed_cast(self.tables, self.ev, horizon=0, facing=self.view, commit_phase=phase)["natural_end"]
            cast.update(end=cast["cast_frame"]+clock["end"], recovery=cast["cast_frame"]+clock["first_recovery_tick"])
            cast["targets"] = self.targets(frame, self.cells, held=self.blocks(), allow_sleep=True, after=True)
            cast["tokens"] = tuple(self.kaltons.live)
            cast["scale"] = self.bb["base_atk_scale"] * (1 + self.s1_stacks * self.bb["extra_atk_scale"])
            self.log("morphs_s1_charge", frame, stacks=self.s1_stacks, scale=cast["scale"])
            self.s1_stacks = 0
        else:
            life = _raw_f32(self.card["skill_row"]["duration"])
            end = cast["spell_frame"] + (life-READY_EPSILON)//self.step + 1
            cast.update(end=end, recovery=end+1)
        self.cast = cast
        if cast["cast_frame"] == frame:
            self.sp.points = cast["sp_after"]
        self.log("morphs_skill_start", frame, operator_id=self.uid, skill=self.slot, cast_frame=cast["cast_frame"], spell_frame=cast["spell_frame"])

    def update_cast(self, frame):
        cast = self.cast
        if frame == cast["cast_frame"]:
            self.sp.points = cast["sp_after"]
        if frame == cast["spell_frame"]:
            self.log("morphs_skill_effect", frame, operator_id=self.uid, skill=self.slot)
            if self.slot == 1:
                for key in cast["targets"]:
                    if self.world.receiver_at(key, frame):
                        self.hit(frame, key, self.uid, self.power(), cast["scale"], "morphs_s1_hit", can_sleep=True)
                for uid in cast["tokens"]:
                    self.hit_token(frame, uid, mul(self.power(), _raw_f32(cast["scale"])))
            else:
                self.mode = self.slot
                self.next_attack = frame+1
                if self.mode == 2:
                    self.dreams.scan(frame)
                else:
                    self.kaltons.enqueue(frame, "s3_start", int(self.bb["spawn_cnt_start"]))
        if frame == cast["end"]:
            self.mode, self.cast, self.windup = 0, None, None
            self.resume_sp = cast["recovery"]
            self.attack_clock.reset()
            self.next_attack = frame+1
            self.log("morphs_skill_end", frame, operator_id=self.uid, skill=self.slot)

    def tick(self, frame):
        self.dreams.burst(frame)
        if not self.world.present:
            return
        if self.cast:
            self.update_cast(frame)
        if self.cast is None and frame >= self.resume_sp:
            self.sp.advance(self.step)
        self.kaltons.advance(frame)
        self.advance_dots(frame)
        self.search_attack(frame)

    def search_attack(self, frame, *, after=False):
        if getattr(self,"units",{}).get(self.uid,{}).get("stun_until",0)>frame:
            return
        if self.cast and not self.mode or self.windup or frame < self.next_attack:
            return
        speed = self.owner_attack_speed()
        ability = self.attacks[self.mode]
        if speed not in self.attack_periods:
            self.attack_periods[speed] = attack_interval(self.panel["baseAttackTime"],speed)
        period = self.attack_periods[speed]
        if not after and self.attack_clock.cooldown and not self.attack_clock.ready_in_objects(frame, period):
            return
        targets = self.owner_targets(frame, after=after)
        if not targets:
            self.next_attack = frame+3
            return
        shot = ranged_shot_release(self.tables, self.ev, ability, attack_frame=frame,
                                   attack_interval=period/ONE, facing=self.view)
        self.attack_clock.start(frame, projectile_timing(shot,period,self.step))
        self.windup = dict(shot, mode=self.mode, targets=targets)
        self.log("morphs_attack_start", frame, mode=self.mode, targets=targets,
                 outside_blockers=self.outside_blockers(frame,targets))

    def owner_attack_speed(self):
        return self.panel["attackSpeed"] + (self.bb["attack_speed"] if self.mode == 2 else 0)

    def outside_blockers(self,frame,targets):
        outside = {}
        for uid in self.kaltons.live:
            for key in self.blockers[uid].manager.blocked:
                if key in targets:
                    row = self.world.by_id(key, frame)
                    if row and not circle_in_range(row["row"], row["col"], self.radii[key], self.owner_cells(), box_query=True):
                        outside[key] = uid
        return outside

    def launch(self, frame, key, projectile, position, mode, *, servant=None):
        speed, life = self.projectiles[projectile]
        row = self.world.receiver_at(key, frame)
        if row is None:
            return
        self.morphs_flights.append(dict(target=key, projectile=projectile, position=position, mode=mode, speed=speed, servant=servant,
                            expiry=frame+life, born=frame, generation=self.generation, power=self.power(),
                            dest=stable_enemy_mount(self.tables, row), center=(row["row"], row["col"])))
        self.log("projectile_release", frame, target=key, projectile=projectile)

    def crash(self, frame, t):
        if not self.talent2:
            return
        cells = range_cells(self.kaltons.crash_area, t["placement"], self.scene["rows"], self.scene["cols"])
        targets = self.targets(frame, cells, allow_sleep=True, after=True)
        targets.sort(key=lambda k: self.world.births[k]["order"])
        for key in self.rng.select_targets(targets, 1):
            row, col = t["position"]
            tile = self.world.tiles[row, col]
            self.launch(frame, key, self.crash_key, (col, row, tile["position"]["z"]-tile["locate_height_offset"]),
                        -1, servant=t["id"])
            self.log("kalton_crash", frame, servant=t["id"], target=key)

    def advance_dots(self, frame):
        for key, group in list(self.dots.items()):
            if self.alive(key):
                for _ in range(group.tick(frame, self.step)):
                    self.hit(frame, key, self.uid, self.power(), self.talent2["damage_scale"], "kalton_crash_tick",
                             can_sleep=True, mark=True)
            if not self.alive(key) or not group.expirations:
                del self.dots[key]

    def morphs_impact(self, frame, shot):
        key, mode = shot["target"], shot["mode"]
        own = shot["generation"] == self.generation and self.world.present
        if mode == -1:
            if own and self.alive(key) and not self.invincible(key, frame):
                if key not in self.dots:
                    # Buff.OnTick expires at remainingTime <= 0, even while this instance is disabled.
                    duration = _raw_f32(self.talent2["damage_duration"])
                    lifetime_frames = (duration + self.step - 1) // self.step
                    self.dots[key] = ScorchBurnGroup(lifetime_frames, _raw_f32(self.talent2["interval"]))
                group = self.dots[key]
                group.attach(frame)
                self.log("kalton_crash_impact", frame, target=key, servant=shot["servant"], active_expires=group.expirations[0],
                         expires=group.expirations[-1], instances=len(group.expirations))
            return
        power = self.power() if own else shot["power"]
        if mode != 3:
            self.hit(frame, key, self.uid, power, 1, "morphs_hit", can_sleep=own and self.mode in (2,3),
                     generation=shot["generation"])
            return
        pos = shot["center"]
        enemies = self.nearby(frame, pos, self.splash_radius, contact=True)
        tokens = [t["id"] for t in self.kaltons.live.values() if own and
                  (t["position"][0]-pos[0])**2 + (t["position"][1]-pos[1])**2 <= (self.splash_radius+t["radius"])**2]
        self.log("morphs_s3_impact", frame, primary=key, center=pos, enemies=enemies, servants=tokens)
        for target in enemies:
            direct = target == key
            scale = self.bb["attack@atk_scale" if direct else "attack@splash_atk_scale"]
            self.hit(frame, target, self.uid, power, scale, "morphs_s3_direct" if direct else "morphs_s3_splash",
                     can_sleep=own and self.mode in (2,3), generation=shot["generation"])
        for uid in tokens:
            self.hit_token(frame, uid, mul(power, _raw_f32(self.bb["attack@splash_atk_scale"])))

    def after_frame(self, frame):
        for shot in self.morphs_flights[:]:
            if shot["born"] == frame:
                continue
            key = shot["target"]
            row = self.world.by_id(key, frame, projectile_born=shot["born"]) if self.alive(key) else None
            if row is not None:
                shot.update(dest=stable_enemy_mount(self.tables, row), center=(row["row"], row["col"]))
            elif shot["mode"] != 3:
                self.morphs_flights.remove(shot)
                continue
            elif not shot.get("lost"):
                self.world.note_mount(key, frame, "morphs_s3_splash_at_last_tracked_position")
                shot["lost"] = True
            motion = ordinary_trace_step(shot["position"], shot["dest"], effective_dt=self.dt,
                                         round_position=True, speed=shot["speed"])
            shot["position"] = motion.position
            if motion.reached or frame >= shot["expiry"]:
                if motion.reached or shot["mode"] != -1:
                    self.morphs_impact(frame, shot)
                self.morphs_flights.remove(shot)
        # Detached shots keep their launch snapshot. Only a live deployment
        # may release a new shot or re-target when its animation finishes.
        if not self.world.present or self.generation is None:
            return
        windup = self.windup
        if windup and windup["release_frame"] == frame:
            mode = windup["mode"]
            targets = self.owner_targets(frame, after=True) if mode else windup["targets"]
            ability = self.attacks[mode]
            first = windup["targets"][0]
            if mode and ability["_alwaysIncludeTarget"] and self.alive(first) and self.world.receiver_at(first, frame) and first not in targets:
                maximum = int(self.bb["attack@max_target"])
                targets = [*targets[:maximum-1], first]
            for key in targets:
                row = self.world.receiver_at(key, frame) if self.alive(key) else None
                if row is None:
                    continue
                if row["col"] != self.placement["col"] and ability["_faceToTarget"]:
                    self.sign = 1 if row["col"] > self.placement["col"] else -1
                origin, _ = stationary_cast_mounts(self.tables, self.uid, windup["clock"], self.placement, row,
                                                   self.view, caster_face_sign=self.sign)
                self.launch(frame, key, ability["_projectileKey"], origin, mode)
            self.windup = None
        if self.attack_clock.finish_in_coroutines(frame):
            self.search_attack(frame, after=True)
