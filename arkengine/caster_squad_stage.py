"""同一普通关卡中分别调度术师的技力、攻击、弹道和玩家输入。"""
from collections import defaultdict
from math import dist
from .baked_mount import single

from .caster_catalog import AMIYA, HAZE, IRIS, PURGATORY, resolve_caster_loadout
from .eyja_aura import EYJA
from .eyja_squad import SquadEyja
from .fixed import ONE, mul
from .input_readiness import stage_readiness
from .iris_haze_stage import Haze, Iris
from .purgatory_amiya_stage import Amiya, Purgatory
from .ranged_operator_battle import RangedOperatorBattle
from .volley_damage import _raw_f32
from .squad_runtime import APHRIS, HANDLERS, MARCIL, SquadActor, SquadBoard


ACTORS = {IRIS: Iris, HAZE: Haze, PURGATORY: Purgatory, AMIYA: Amiya, EYJA: SquadEyja,
          **{uid: SquadActor for uid, _ in HANDLERS}}


class CompanionCasters:
    """Actor scheduling shared by ordinary teams and Morpheus with active allies."""

    def start_actors(self, picks):
        tables = self.tables
        self.waking = []
        self.actors = {}
        self.necras = None
        self.shared_board = SquadBoard(self) if any(ACTORS[u] is SquadActor for u in picks) else None
        for uid, pick in picks.items():
            params = {k: pick[k] for k in ("skill", "module", "module_level", "skill_level", "elite", "level", "potential")}
            card = self.card if uid == self.uid else resolve_caster_loadout(tables, uid, **params)
            self.actors[uid] = ACTORS[uid](self, card)
        self.action_operators.update(picks)

    @property
    def flame_bonus(self):
        actor = self.actors.get(EYJA)
        return actor.core.flame.bonus("CASTER", owner_on_field=EYJA in self.orders.placed) if actor else 0

    def ally_magic(self, hit, key, attack, res):
        if EYJA in self.actors:
            profession = hit.get("profession")
            if profession is None and (uid := hit.get("operator_id")):
                profession = self.tables.read("excel/character_table.json").get(uid, {}).get("profession")
            if profession == "CASTER":
                attack = mul(attack, ONE + self.flame_bonus)
        return attack, res

    def cancel_pending(self, uid):
        self.pending[:] = [s for s in self.pending if s["source"] != uid]

    def external_sp_gauge(self, frame, uid):
        actor = self.actors.get(uid)
        if actor and actor.generation is not None:
            if actor.sp is None:
                return None
            return actor.sp, (uid == MARCIL or frame != actor.generation) and frame < actor.recover
        return super().external_sp_gauge(frame, uid)

    def owns_sp_gauge(self, uid):
        return uid in self.actors or super().owns_sp_gauge(uid)

    def leave_actor(self, uid):
        self.cancel_pending(uid)
        self.actors[uid].leave()

    def sync_cards(self, frame):
        if self.necras:
            old = self.necras.before_cards(frame)
        super().sync_cards(frame)
        if self.necras:
            self.necras.after_cards(frame, old)
        for uid, actor in self.actors.items():
            place = self.orders.placed.get(uid)
            if place and actor.generation is None:
                actor.deploy(frame, place)
                if uid == self.uid:
                    self.sp = actor.sp
                else:
                    self.log("deployed", frame, operator_id=uid)
            elif not place and actor.generation is not None:
                self.leave_actor(uid)
        self.advance_sleep(frame)

    def actions_for_frame(self, frame):
        remaining = []
        self.before_coroutines = []
        for action in super().actions_for_frame(frame):
            phase = action.get("phase")
            if (action["operator_id"] in self.actors and action.get("kind") == "withdraw"
                    and phase in ("input", "before_coroutines")):
                self.before_coroutines.append(action)
            elif action["operator_id"] not in self.actors or action.get("kind") not in ("skill", "chant_stop") or phase not in ("input", "before_coroutines"):
                remaining.append(action)
            elif phase == "input":
                self.player_action(frame, action)
            else:
                self.before_coroutines.append(action)
        return remaining

    def player_action(self, frame, action):
        uid = action["operator_id"]
        if self.shared_board and action.get("kind") == "servant_withdraw":
            group = self.shared_board.ground_summons.get(uid)
            if group:
                return group.withdraw(frame, action)
            if uid in self.actors and self.actors[uid].generation is None and action.get("if_present"):
                self.log("servant_withdraw_skipped", frame, operator_id=uid, row=action.get("row"),
                         col=action.get("col"), reason="not_deployed")
                return
        if self.necras and uid == self.necras.uid and action.get("kind") == "servant_withdraw":
            return self.necras.player_action(frame, action)
        if uid not in self.actors:
            return super().player_action(frame, action)
        actor = self.actors[uid]
        if uid == APHRIS and action.get("kind") in ("relay_deploy", "relay_withdraw"):
            actor.relay(action)
            return
        if action.get("kind") == "chant_stop" and uid == MARCIL:
            if actor.generation is None or not actor.actor.handler.additional_chant or self.stunned(uid, frame):
                self.log("chant_stop_rejected", frame, operator_id=uid, reason="repress_unavailable")
            else:
                actor.button(frame, action)
            return
        if actor.generation is None or self.reject_stunned(frame,action):
            return
        if action.get("kind") == "skill":
            trace = stage_readiness.get()
            early = action.get("phase") in ("input", "before_coroutines")
            observing = trace and (uid != self.uid or early) and uid in trace.skills
            if observing:
                trace.record(frame, uid, "skill", uid, "sp_ready_since")
            actor.button(frame, action)
            if observing:
                trace.observe(uid, frame, actor.sp is not None and actor.sp.points >= actor.sp.cost)
        elif action.get("kind") == "withdraw":
            data = {}
            if isinstance(actor, SquadActor):
                detach = getattr(actor.actor.handler, "withdraw_fields", None)
                if detach:
                    data = detach()
            if uid == self.uid:
                self.withdraw(frame)
            else:
                self.orders.leave(frame, uid, manual=True)
                self.leave_actor(uid)
                if self.world.incoming:
                    self.world.incoming.withdraw(uid)
                self.log("withdraw", frame, operator_id=uid)
            if data:
                for event in reversed(self.events):
                    if event["kind"] == "withdraw" and event["frame"] == frame:
                        event.update(data)
                        break

    def release_pending(self, frame, shot):
        if shot["source"] == PURGATORY:
            self.actors[PURGATORY].release(frame, shot)
        else:
            super().release_pending(frame, shot)

    def launch_projectile(self, frame, shot, row):
        actor = self.actors[shot["source"]]
        shot["power"] = actor.power
        if shot["packet"] == "amiya_basic":
            return actor.launch_normal(frame, shot, row)
        if shot["packet"] == "chimera":
            return super().launch_projectile(frame, shot, row, mount=6, field="specialPoint1")
        super().launch_projectile(frame, shot, row)
        if shot["packet"] == "primary":
            iris = self.actors[IRIS]
            fields = {5:"specialPoint0", 6:"specialPoint1", 8:"specialPoint2", 9:"specialPoint3"}
            for mount in iris.charge["_mountPointForProjectiles"][:iris.stored]:
                bolt = dict(shot, packet="stored", projectile=iris.charge["_projectileKey"], power=iris.stored_power)
                super().launch_projectile(frame, bolt, row, mount=mount, field=fields[mount])
            iris.stored = 0

    def advance_projectile(self, frame, shot, dest):
        if shot["motion"] != "AmiyaDefaultMovement":
            return super().advance_projectile(frame, shot, dest)
        pos = shot["position"]
        if frame <= shot["trace_frame"]:
            return pos, False
        remaining = shot["remaining"]
        if remaining <= self.dt or dist(pos, dest) <= .1:
            return dest, True
        ratio = single(self.dt/remaining)
        shot["remaining"] = single(remaining-self.dt)
        return tuple(single(a+single((d-a)*ratio)) for a,d in zip(pos,dest)), False

    def magic(self, frame, uid, key, attack, kind, *, penetration=0, damage_type="arts", source_card=None, output_scale_q32=ONE, **data):
        if not self.alive(key) or key in self.world.sleeping or self.invincible(key, frame):
            return
        state = self.states[key]
        if self.shared_board and damage_type == "arts":
            penetration += self.shared_board.penetration(uid)
        resistance = _raw_f32(self.world.stats[key]["res"])+state.res_add
        hit = state.receive_ordinary(frame, source=uid, damage_type=damage_type, attack_q32=attack,
                                     mitigation_q32=resistance, fixed_res_penetration_q32=penetration, source_card=source_card,
                                     output_scale_q32=output_scale_q32)
        effective = max(0, state.effective_resistance(resistance)-penetration)
        self.log(kind, frame, source=uid, target=key, attack_q32=attack, damage_type=damage_type,
                 damage_q32=hit["damage_q32"], hp_after_q32=state.hp,
                 **({"effective_res_q32":effective} if damage_type=="arts" else {}), **data)
        if hit["damage_q32"] and hasattr(self, "after_ally_damage"):
            self.after_ally_damage(frame, key, hit["damage_q32"])
        return hit

    def impact(self, frame, row, shot):
        if row["id"] not in self.world.sleeping:
            self.actors[shot["source"]].hit(frame, row["id"], shot)

    def wake_iris(self, frame):
        # All expiring buffs have detached. Sample each collision after controlled routes have advanced.
        pending, self.waking = self.waking, []
        if pending and IRIS in self.orders.placed:
            iris = self.actors[IRIS]
            centers = {key:self.world.positions[frame][key] for key, gen in pending
                       if iris.generation == gen and key in self.world.active[frame] and self.alive(key)}
            for key in sorted(centers, key=lambda k:self.world.births[k]["order"]):
                if len(centers) > 1:
                    self.world.note_mount(key, frame, "simultaneous_sleep_expiry_before_iris_burst_contacts")
                iris.wake(frame, key, centers[key])

    def tick(self, frame):
        if self.shared_board:
            self.shared_board.after_walks()
        self.wake_iris(frame)
        super().tick(frame)
        for uid, actor in self.actors.items():
            if actor.generation is not None and uid not in self.orders.placed:
                self.leave_actor(uid)
            if actor.generation == frame:
                continue
            actor.advance(frame)
            if actor.generation is None:
                continue
            trace = stage_readiness.get()
            if trace and uid != self.uid and uid in trace.skills:
                trace.observe(uid, frame, actor.sp is not None and actor.sp.points >= actor.sp.cost)
        if self.shared_board and self.shared_board.ifrit:
            self.shared_board.ifrit.advance()
        for action in self.before_coroutines:
            self.player_action(frame, action)
        self.bolts(frame)

    def after_frame(self, frame):
        # Use the same post-spawn coroutine phase as stand-alone ranged actors.
        # Spawn offsets must consume their draws before any projectile birth delay.
        if self.shared_board:
            for actor in self.actors.values():
                if isinstance(actor, SquadActor):
                    actor.coroutines()
            self.shared_board.step_projectiles()
            self.shared_board.pending_grants()
        super().after_frame(frame)
        if self.necras:
            self.necras.collect_deaths(frame)

    def after_ally_damage(self,frame,key,amount):
        parent=getattr(super(),"after_ally_damage",None)
        if parent:
            parent(frame,key,amount)
        if self.necras and not self.alive(key):
            self.necras.on_death(frame,key)

    def summon_damage(self, frame, holder, source, loss, damage_type):
        if self.shared_board:
            group = self.shared_board.ground_summons.get(self.units.get(holder, {}).get("summoner"))
            if group and holder in group.live:
                return group.damage(holder, loss)
        if self.necras and holder in self.necras.servants.live:
            group = self.necras.servants
            token = group.live[holder]
            group.health(token, max(0, token["hp"]-loss))
            return loss, token["hp"]
        field = self.snow_motion
        if field and field.caster and holder in field.caster.goals.holders:
            return field.caster.goals.receive(frame, holder, source, loss)
        parent = getattr(super(), "summon_damage", None)
        return parent(frame, holder, source, loss, damage_type) if parent else None

    def stunned(self, uid, frame):
        field = self.snow_motion
        if field and field.caster and uid == field.caster.actor.uid and frame < field.caster.frozen_until:
            return True
        return super().stunned(uid, frame)

    def before_incoming(self, frame):
        super().before_incoming(frame)
        if self.shared_board:
            self.shared_board.before_incoming()

    def blocked_attack(self,frame,uid,key):
        motion = self.shared_board and self.shared_board.harmonie_motion
        if not motion or not motion.blocked_attack(frame,uid,key):
            super().blocked_attack(frame,uid,key)

    def update_walks(self,frame):
        if self.shared_board and self.shared_board.ground_summons:
            for group in tuple(self.shared_board.ground_summons.values()):
                if group.owner.uid not in self.orders.placed:
                    self.leave_actor(group.owner.uid)
                else:
                    group.cleanup(frame)
        if self.necras:
            if self.necras.generation is not None and self.necras.uid not in self.orders.placed:
                self.leave_actor(self.necras.uid)
            self.necras.cleanup(frame)
            self.necras.collect_deaths(frame)
        motion = self.shared_board and self.shared_board.harmonie_motion
        if motion:
            motion.before(frame)
        if self.shared_board and self.shared_board.lift:
            self.shared_board.advance_lift(frame)
        super().update_walks(frame)
        if self.shared_board and self.shared_board.ground_summons:
            for group in tuple(self.shared_board.ground_summons.values()):
                group.cleanup(frame)
                group.sync_flags(frame)
        if self.necras:
            self.necras.cleanup(frame)
            self.necras.sync_block_flags(frame)
        if motion:
            motion.after(frame)

    def unblockable(self, key, frame):
        if self.necras and key in self.necras.block_free:
            return True
        if self.shared_board and self.shared_board.lift and self.shared_board.lift.lifted(key,frame):
            return True
        return super().unblockable(key,frame)

    def movement(self, key, frame):
        paused, slowed, ratio = super().movement(key, frame)
        if self.shared_board:
            if self.shared_board.harmonie_motion:
                paused |= frame < self.shared_board.harmonie_motion.resume_move.get(key,0)
            if self.shared_board.lift:
                paused |= self.shared_board.lift.paused(key,frame)
            paused |= frame < self.shared_board.targets_by_key[key].stun_until
            if self.shared_board.carnelian_controls:
                paused |= frame <= self.shared_board.carnelian_controls.get(key, (-1, -1))[0]
            if self.shared_board.binds:
                paused |= frame <= self.shared_board.binds.until.get(key, -1)
            if self.snow_motion:
                paused |= frame < self.snow_motion.frozen.get(key, 0)
            effect = self.shared_board.movement(key)
            if effect:
                return paused, True, effect
        return paused, slowed, ratio


class OrdinaryCasterSquad(CompanionCasters, RangedOperatorBattle):
    def run(self):
        result = super().run()
        if self.shared_board and len(self.request["squad"]) == 1:
            owner = self.shared_board.allies.get(self.uid)
            fields = getattr(owner.handler, "owner_report", None) if owner else None
            if fields:
                result.update(fields())
        return result

    def __init__(self, tables, request, releases):
        picks = {p["operator_id"]: p for p in request["squad"] if p["operator_id"] in ACTORS}
        self.uid = next((a["operator_id"] for a in request["actions"] if a["operator_id"] in picks
                         and a.get("kind", "deploy") == "deploy"), next(iter(picks)))
        super().__init__(tables, request, releases)
        self.world.sleeping = set()
        self.start_actors(picks)
        self.external_sleep = defaultdict(list)
        self.external_until = {}
        for span in request.get("enemy_target_flags", ()):
            if span["flag"] == "SLEEPING":
                key = span["target"]
                first = max(self.world.births[key]["frame"], span["start_frame"])
                if first <= span["end_frame"]:
                    self.external_sleep[first].append((key, span["end_frame"]+1))

    def clear_owner(self):
        self.leave_actor(self.uid)
        self.generation = None

    def sleep(self, frame, key, end):
        self.world.sleeping.add(key)
        if key in self.world.positions[frame]:
            self.control(key, frame)
        if self.world.incoming and key in self.world.incoming.enemies:
            receiver = self.world.incoming.enemies[key]
            receiver.update(shot=None, sleep_until=max(receiver.get("sleep_until",-1), end-1))

    def sleep_deadline(self, key):
        iris = self.actors.get(IRIS)
        return max(self.external_until.get(key,0), iris.dreams.get(key,(0,))[0] if iris else 0,
                   self.necras.sleeps.get(key,0) if self.necras else 0)

    def advance_sleep(self, frame):
        iris = self.actors.get(IRIS)
        for key, end in self.external_sleep.get(frame, ()):
            self.external_until[key] = max(end, self.external_until.get(key, 0))
            self.sleep(frame, key, self.external_until[key])
        self.waking = []
        for key in sorted(self.world.sleeping, key=lambda k: self.world.births[k]["order"]):
            if iris and key in iris.dreams:
                end, generation = iris.dreams[key]
                if frame >= end or not self.alive(key):
                    del iris.dreams[key]
                    if self.alive(key):
                        self.waking.append((key, generation))
            if frame >= self.sleep_deadline(key):
                self.world.sleeping.remove(key)
                if self.alive(key):
                    self.log("sleep_end", frame, target=key)

    def movement(self, key, frame):
        paused, slowed, ratio = super().movement(key, frame)
        return paused or key in self.world.sleeping, slowed, ratio

    def unblockable(self, key, frame):
        return key in self.world.sleeping or super().unblockable(key,frame)
