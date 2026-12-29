"""墨染书阁。原生波次、拓印增援和术师共用同一战斗帧。"""
from math import hypot

from .arclight_fields import bb, cell
from .caster_catalog import GALLUS
from .dimo_scene import (FISH, FROG, KNIFE, SOLDIER, SUPPLY, THIEF,
                         contract_selection, load_scene)
from .fixed import ONE
from .projectile_scene import stage_tile_positions
from .recal_battle import Enemy, RecalBattle
from .recal_eyja import EyjaCombat


class DimoEnemy(Enemy):
    def __init__(self, battle, spawn, order):
        self.soldiers = 0
        self.bonus = {}
        self.stolen = False
        self.hp_locked = False
        self.sleep_until = 0
        self.dive_ready = 0
        self.dive = None
        self.casting = None
        self.written = False
        super().__init__(battle, spawn, order)
        self.board = bb(self.unit.get("talentBlackboard"))
        self.skills = {row["prefabKey"]: bb(row["blackboard"]) for row in self.unit["skills"] or ()}
        self.buffs = battle.scene.recal.enemy_buffs[self.key]
        self.objective = self.key != SUPPLY
        self.scan = self.attack_ready_from + 29
        if self.key == FROG:
            self.coins = int(self.buffs.get("crisisv2_05_cjfrog_switch_mode_multiple_times", {}).get("coin_count", 1))

    def attr(self, name, default=0):
        base = super().attr(name, default)
        if self.stolen and name == "atk":
            base *= 1 + self.buffs.get("crisisv2_05_tjgtsz_check_erase_mode", {}).get("atk", 0)
        return base + self.soldiers * self.bonus[name] if name in self.bonus else base


class DimoBattle(RecalBattle):
    enemy_type = DimoEnemy
    load_scene = staticmethod(load_scene)

    def __init__(self, tables, request):
        self.extra_spawns = []
        self.supplies = {}
        self.unresolved = {}
        self.block_assignments = {}
        self.token_serial = 0
        super().__init__(tables, request)
        if set(self.cards).intersection(request.get("excluded_operator_ids", ())):
            raise ValueError("涤墨编队含有请求明确排除的干员")
        self.forbidden = {(p["row"], p["col"]) for p in self.scene.level["tilesDisallowToLocate"] or ()}
        if GALLUS in self.cards:
            from .arclight_gallus import prepare_card
            prepare_card(self)
        self.log("rule_applied", rule="dimo_native_waves_and_print", stage_id=request["stage_id"])
        for row in self.selection_report():
            self.log("rule_applied", rule="dimo_contract", **row)

    def map_positions(self):
        return stage_tile_positions(self.tables, self.scene)

    def map_systems(self):
        from .dimo_fields import Printing
        from .dimo_hostiles import DimoHostiles
        return Printing(self), DimoHostiles(self)

    def selection_report(self):
        return contract_selection(self.request)

    def gap(self, rule, target):
        if (rule, target) not in self.unresolved:
            self.unresolved[rule, target] = dict(frame=self.frame, target=target, rule=rule)
            self.log("mechanic_unresolved", rule=rule, target=target)

    @staticmethod
    def factory(uid, card):
        if uid == GALLUS:
            from .arclight_gallus import ArclightGallus
            return ArclightGallus
        if uid == "char_180_amgoat" and card["skill"] == 2:
            return EyjaCombat
        if uid == "char_297_hamoni" and card["skill"] == 2:
            from .arclight_harmonie import ArclightHarmonie
            return ArclightHarmonie
        if uid == "char_141_nights" and card["skill"] == 2:
            from .arclight_haze import ArclightHaze
            return ArclightHaze
        if uid == "char_450_necras" and card["skill"] in (1, 2):
            from .arclight_necras import ArclightNecras
            return ArclightNecras
        return RecalBattle.factory(uid, card)

    def deployment_terms(self, action):
        card, token, cost, tile, reason = super().deployment_terms(action)
        pos = action["row"], action["col"]
        if pos in self.forbidden or pos in self.fields.devices:
            reason = "tile_unavailable"
        if token and not reason:
            uid = action["operator_id"]
            if pos not in self.fields.words or (uid != KNIFE and self.fields.words[pos] != "Empty"):
                reason = "tile_unavailable"
        return card, token, cost, tile, reason

    def charge_extra_cost(self, uid):
        requested = self.scene.recal.extra_cost
        if requested:
            paid = min(self.dp, requested)
            self.dp -= paid
            self.log("deployment_extra_cost", operator_id=uid, requested=requested, paid=paid, dp=self.dp)

    def deploy(self, action):
        uid = action["operator_id"]
        if uid in self.scene.recal.token_cards:
            self.fields.deploy_device(action)
            return
        if uid in self.cards:
            try:
                self.factory(uid, self.cards[uid])
            except ValueError:
                self.gap("所选干员技能尚未接入涤墨同场", uid)
                self.log("deploy_rejected", operator_id=uid, reason="unsupported_shared_skill")
                return
        count = self.paid_count[uid]
        super().deploy(action)
        if self.paid_count[uid] != count:
            self.charge_extra_cost(uid)

    def player(self, action):
        start = len(self.events)
        uid = action["operator_id"]
        actor = self.operators.get(uid)
        if action.get("kind") == "servant_withdraw":
            group = getattr(actor.handler, "servants", None) if actor else None
            key = action.get("servant") or (group and group.at.get((action.get("row"), action.get("col"))))
            if group and key in group.live:
                group.remove(self.frame, key, "manual")
            else:
                kind = "servant_withdraw_skipped" if action.get("if_present") else "servant_withdraw_rejected"
                self.log(kind, operator_id=uid, reason="not_deployed")
            return
        if actor and action.get("kind") == "skill" and self.frame < getattr(actor, "stun_until", 0):
            self.log("skill_rejected", operator_id=uid, reason="stunned")
            return
        gauge = getattr(actor.handler, "gauge", None) if actor else None
        resource = dict(sp_before=gauge.state.points, sp_cost=gauge.state.cost) if gauge else {}
        super().player(action)
        for event in self.events[start:]:
            if event["kind"] == "relay_deploy":
                self.charge_extra_cost(action["relay"])
            elif action.get("kind") == "skill" and (event["kind"].endswith("_rejected") or
                                                    event["kind"] in ("skill_pressed", "skill_button")):
                event.update(resource)

    def leave(self, actor, kind):
        self.release_blocks(actor.key)
        super().leave(actor, kind)

    def sp_rate(self, actor):
        return max(0, super().sp_rate(actor) + self.scene.recal.char_sp)

    def damage_receipt(self, before, after):
        return dict(hp_before=before / ONE, effective_damage=max(0, before - after) / ONE)

    def targets(self, actor, cells, tile_only=False):
        return [e for e in super().targets(actor, cells, tile_only) if self.targetable(actor, e)]

    def targetable(self, actor, enemy):
        return (not enemy.cursor.hidden and not enemy.hp_locked and enemy.key != SUPPLY
                and self.frame >= enemy.sleep_until)

    def arts(self, actor, target, attack_raw, pen_raw=0, scale_raw=ONE, kind="arts_hit", output_raw=ONE):
        tether = kind == "tether_hit" and target.id in getattr(actor.handler, "sleeping", ())
        if not tether and not self.targetable(actor, target):
            return 0
        return super().arts(actor, target, attack_raw, pen_raw, scale_raw, kind, output_raw)

    def push(self, actor, target, force_level):
        if self.targetable(actor, target):
            super().push(actor, target, force_level)

    def release_blocks(self, holder):
        for uid, owner in list(self.block_assignments.items()):
            if owner == holder:
                del self.block_assignments[uid]
                self.log("release_block", holder=holder, target=uid)

    def trim_blocks(self, holder):
        actor = self.ground_blockers[holder]
        capacity = actor.card["panel_attributes"]["blockCnt"]
        for uid, owner in list(self.block_assignments.items()):
            if owner != holder:
                continue
            e = self.live.get(uid)
            if (e and self.targetable(actor, e) and hypot(e.row-actor.row, e.col-actor.col) < .5
                    and capacity >= e.attr("blockVolume", 1)):
                capacity -= e.attr("blockVolume", 1)
            else:
                del self.block_assignments[uid]
                self.log("release_block", holder=holder, target=uid)
        return capacity

    def blocker(self, enemy):
        if (not self.ground_blockers or enemy.airborne or "enemy_block_free" in enemy.buffs
                or not self.targetable(None, enemy)):
            return None
        holder = self.block_assignments.get(enemy.id)
        if holder:
            self.trim_blocks(holder)
            if enemy.id in self.block_assignments:
                return self.ground_blockers[holder]
        for actor in self.ground_blockers.values():
            if self.frame < getattr(actor.handler, "first_search_frame", 0):
                continue
            if hypot(enemy.row-actor.row, enemy.col-actor.col) >= .5:
                continue
            if self.trim_blocks(actor.key) >= enemy.attr("blockVolume", 1):
                self.block_assignments[enemy.id] = actor.key
                self.log("register_block", holder=actor.key, target=enemy.id)
                return actor
        return None

    def finish_enemy(self, target):
        if not target.alive:
            return
        super().finish_enemy(target)
        self.block_assignments.pop(target.id, None)
        for actor in tuple(self.operators.values()):
            if actor.alive and hasattr(actor.handler, "death_of"):
                actor.handler.death_of(target)

    def spawn_extra(self, key, route, source):
        # Dynamic spawns are real actors, but do not change the original HUD total.
        serial = len(self.extra_spawns) + 1
        uid = f"w0-f0-aEnv-n{serial}/{source}"
        spawn = dict(kind="spawn", instance_id=uid, enemy_key=key, route_index=route, frame=self.frame,
                     wave_index=0, fragment_index=0, action_index=0, generated=True, source=source)
        self.extra_spawns.append(spawn)
        self.rng.advance_spawn_offsets(1)
        e = self.enemy_type(self, spawn, len(self.enemies))
        self.enemies[uid] = e
        (self.live if e.objective else self.supplies)[uid] = e
        self.log("spawn", target=uid, enemy=key, route=route, origin=source, cell=cell(e.row, e.col),
                 max_hp=e.attr("maxHp"), objective=e.objective)
        return e

    def environment_tick(self):
        self.fields.tick()

    def movement(self, e):
        if self.frame < e.sleep_until:
            e.previous = e.cursor.position
            e.cursor.velocity = (0., 0.)
            return
        if e.key == FISH and e.dive:
            self.fields.move_carp(e)
            return
        old = cell(e.row, e.col)
        super().movement(e)
        if not e.alive:
            self.block_assignments.pop(e.id, None)
            return
        pos = cell(e.row, e.col)
        if e.airborne or e.cursor.hidden:
            return
        if self.scene.tile(*pos)["tileKey"] == "tile_hole":
            self.log("fell_in_hole", target=e.id, cell=pos, hp=e.hp / ONE)
            self.finish_enemy(e)
        elif e.key == FISH and pos != old and self.frame >= e.dive_ready:
            self.fields.try_dive(e, pos)

    def end_frame_observations(self):
        super().end_frame_observations()
        for key in self.trace_ids:
            if key in self.supplies:
                self.trace_movement(self.supplies[key])

    def objectives_clear(self):
        return not self.live and not self.fields.pending_enemies()

    def objective_schedule(self):
        extra = [r for r in self.extra_spawns if r["enemy_key"] != SUPPLY]
        return dict(self.schedule, events=self.schedule["events"] + extra)

    def run(self):
        result = super().run()
        planned = {r["instance_id"] for r in self.schedule["events"] if r["kind"] == "spawn"}
        done = {r["instance"] for r in self.finishes + self.exits}
        result.update(contract_score=self.scene.recal.scoring, settlement=self.project_settlement(),
                      combat_unresolved=list(self.unresolved.values()),
                      applied_rules=[e for e in self.events if e["kind"] == "rule_applied"],
                      objective_count=len(planned), hud_count=dict(processed=len(done & planned), total=len(planned)),
                      spawned_objectives=sum(e.objective for e in self.enemies.values()),
                      stage_victory_projected=result["stop"] == "stage_victory_projected",
                      enemy_stats={e.id: dict(enemy=e.key, max_hp=e.attr("maxHp"), hp=max(0, e.hp) / ONE,
                                             birth=e.birth, counted=e.id in planned, objective=e.objective,
                                             rank=e.level, route=e.spawn["route_index"]) for e in self.enemies.values()})
        return result
