"""滞空焦点常驻战斗状态。原图部署、出兵与干员共用一条 30 帧时钟。"""
from collections import defaultdict
from math import hypot

from .arclight_fields import Gravity, bb, cardinal, cell
from .arclight_scene import STAR, contract_selection, load_scene
from .caster_catalog import GALLUS
from .damage import ordinary_physical_hit
from .fixed import ONE
from .forced_motion import enemy_push_profile, start_push
from .projectile_scene import stage_tile_positions
from .recal_battle import Enemy, RecalBattle
from .volley_damage import _raw_f32

SHIELD = "enemy_1329_cbshld"
BOOTH = "enemy_1332_cbterm"
POLICE = "enemy_1333_cbbgen"
CROSS = "enemy_1331_cbsisy"
RUSH = "enemy_1330_cbrush"


class ArclightEnemy(Enemy):
    def __init__(self,battle,spawn,order):
        self.stacks=0
        super().__init__(battle,spawn,order)
        self.board=bb(self.unit.get("talentBlackboard"))
        self.objective=self.key!=STAR
        self.hp_locked=self.key==STAR

    def attr(self,name,default=0):
        value=super().attr(name,default)
        if name=="def" and self.stacks>=2:
            prefix="def_reduce." if self.key==SHIELD else "passive."
            value=max(0,value+self.stacks*self.board[prefix+"def"]/self.board[prefix+"max_stack_cnt"])
        return value

    def priority(self):
        priority=super().priority()
        return (priority[0]+int(self.key==STAR),*priority[1:])


class ArclightBattle(RecalBattle):
    enemy_type=ArclightEnemy
    load_scene=staticmethod(load_scene)

    def __init__(self,tables,request):
        self.unresolved={}
        self.death_queue=defaultdict(list)
        self.extra_spawns=[]
        self.block_effects={}
        self.res_trace={}
        self.block_assignments={}
        self.token_serial=0
        super().__init__(tables,request)
        if GALLUS in self.cards:
            from .arclight_gallus import prepare_card
            prepare_card(self)
        self.forbidden={(p["row"],p["col"]) for p in self.scene.level["tilesDisallowToLocate"] or ()}
        self.log("gravity_controller",operator_id="trap_121_gractrl",direction=self.fields.direction)
        self.log("rule_applied",rule="arclight_native_wave_gravity_and_hostiles",stage_id=self.request["stage_id"])
        for selection in self.selection_report():
            self.log("rule_applied",rule="arclight_contract",**selection)

    def map_positions(self):
        return stage_tile_positions(self.tables,self.scene)

    def damage_receipt(self,before,after):
        return dict(hp_before=before/ONE,effective_damage=max(0,before-after)/ONE)

    def log(self,kind,**fields):
        super().log(kind,**fields)
        if fields.get("damage_q32",0)>0 and (e:=self.live.get(fields.get("target"))) and e.hp>0:
            self.hit_stack(e)

    def end_frame_observations(self):
        for e in self.live.values():
            if not e.objective:
                continue
            self.trace_control(e)
            res=self.enemy_resistance_raw(e)/ONE
            if res==e.res:
                res=e.res
            reduced=res<e.attr("magicResistance")
            if self.res_trace.get(e.id)!=reduced:
                self.res_trace[e.id]=reduced
                self.log("enemy_res_state",target=e.id,reduced=reduced,res=res)

    def trace_control(self,e):
        fear=getattr(e,"wolf_fear",None)
        slow=1-e.slow_ratio if self.frame<e.slow_until else 1.
        for aura in self.movement_auras.values():
            slow*=aura.move_multiplier(e)
        state=dict(stunned=self.frame<e.stun_until,frozen=self.frame<getattr(e,"sbell_frozen_until",0),
            feared=bool(fear and fear.buffs),attracted=self.frame<getattr(e,"sbell_attracted_until",0),
            forced=bool(e.forced and e.forced.active),slow_ratio=max(0.,1-slow))
        if self.trace_controls.get(e.id)!=state:
            self.trace_controls[e.id]=state
            self.log("enemy_control_state",target=e.id,**state)

    def player(self,action):
        begin=len(self.events)
        if action.get("kind")=="servant_withdraw":
            owner=action.get("operator_id","char_4152_morphs")
            host=self.operators.get(owner)
            group=getattr(host.handler,"kaltons",None) if host else None
            if host and owner=="char_450_necras":
                group=host.handler.servants
            cell=(action.get("row"),action.get("col"))
            uid=(group and group.at.get(cell)) if action.get("if_present") else (
                action.get("servant") or (group and group.at.get(cell)))
            if group and uid in group.live:
                group.remove(self.frame,uid if owner=="char_450_necras" else group.live[uid],"manual")
            elif action.get("if_present"):
                self.log("servant_withdraw_skipped",operator_id=owner,row=cell[0],col=cell[1],reason="not_deployed")
            else:
                self.log("servant_withdraw_rejected",operator_id=owner,servant=uid,reason="not_deployed")
            return
        actor=self.operators.get(action["operator_id"])
        gauge=getattr(actor.handler,"gauge",None) if actor else None
        resource=dict(sp_before=gauge.state.points,sp_cost=gauge.state.cost) if gauge else {}
        if action.get("kind","deploy")=="deploy" and action["operator_id"] in self.cards:
            uid=action["operator_id"]
            try:
                self.factory(uid,self.cards[uid])
            except ValueError:
                self.gap("所选干员技能尚未接入同场执行",uid)
                self.log("deploy_rejected",operator_id=uid,reason="unsupported_shared_skill")
                return
        super().player(action)
        if self.scene.recal.extra_cost and any(e["kind"]=="relay_deploy" for e in self.events[begin:]):
            self.charge_extra_cost(action["relay"])
        if action.get("kind")=="skill":
            for e in self.events[begin:]:
                if e["kind"].endswith("_rejected") or e["kind"]=="skill_button":
                    e.update(resource)

    def deployment_terms(self,action):
        card, token, cost, tile, reason=super().deployment_terms(action)
        if (action["row"],action["col"]) in self.forbidden:
            reason="tile_unavailable"
        change=self.scene.recal.lowland_hp
        if change and not reason and tile["heightType"]=="LOWLAND":
            panel=card["panel_attributes"].copy()
            panel["maxHp"] *= 1+change
            card=dict(card,panel_attributes=panel)
        return card,token,cost,tile,reason

    def deploy(self,action):
        uid=action["operator_id"]
        count=self.paid_count[uid]
        super().deploy(action)
        if self.scene.recal.extra_cost and self.paid_count[uid]!=count:
            self.charge_extra_cost(uid)

    def charge_extra_cost(self,uid):
        extra=min(self.dp,self.scene.recal.extra_cost)
        self.dp-=extra
        self.log("deployment_extra_cost",operator_id=uid,requested=self.scene.recal.extra_cost,paid=extra,dp=self.dp)

    def attack(self,actor,bonus=0):
        if self.scene.tile(actor.row,actor.col)["heightType"]=="HIGHLAND":
            bonus+=self.scene.recal.highland_attack
        return super().attack(actor,bonus)

    def leave(self,actor,kind):
        self.release_blocks(actor.key)
        order=sorted(self.operators.values(),key=lambda a:(a.card["panel_attributes"].get("tauntLevel",0),a.deployed_frame),reverse=True)
        super().leave(actor,kind)
        if kind=="operator_defeated":
            self.events[-1]["taunt_order"]=[a.key for a in order]

    def map_systems(self):
        from .arclight_hostiles import ArclightHostiles
        return Gravity(self),ArclightHostiles(self)

    @staticmethod
    def factory(uid,card):
        if uid=="char_450_necras" and card["skill"]==1:
            from .arclight_necras import ArclightNecras
            return ArclightNecras
        if uid=="char_297_hamoni" and card["skill"]==2:
            from .arclight_harmonie import ArclightHarmonie
            return ArclightHarmonie
        if uid=="char_180_amgoat" and card["skill"]==2:
            from .recal_eyja import EyjaCombat
            return EyjaCombat
        if uid==GALLUS:
            from .arclight_gallus import ArclightGallus
            return ArclightGallus
        if uid=="char_141_nights" and card["skill"]==2:
            from .arclight_haze import ArclightHaze
            return ArclightHaze
        if uid=="char_4152_morphs" and card["skill"]==3:
            from .arclight_morphs import ArclightMorpheus
            return ArclightMorpheus
        return RecalBattle.factory(uid,card)

    def selection_report(self):
        return contract_selection(self.request)

    def gap(self,rule,target):
        identity=rule,target
        if identity not in self.unresolved:
            self.unresolved[identity]=dict(frame=self.frame,target=target,rule=rule)
            self.log("mechanic_unresolved",target=target,rule=rule)

    def active_block(self,actor):
        if self.frame < getattr(actor.handler, "first_search_frame", 0):
            return 0
        effect=self.block_effects.get(actor.key)
        count=actor.card["panel_attributes"].get("blockCnt",0)
        if effect and self.frame<effect[0]:
            return 0 if (actor.row,actor.col) in self.fields.plates else max(0,count-1)
        return count

    @staticmethod
    def block_volume(enemy):
        return 4 if enemy.prefab==BOOTH else 3 if enemy.key==RUSH else 1

    def release_blocks(self,holder):
        for key in [k for k,h in self.block_assignments.items() if h==holder]:
            del self.block_assignments[key]
            self.log("release_block",holder=holder,target=key)

    def trim_blocks(self,holder):
        actor=self.ground_blockers[holder]
        capacity=self.active_block(actor)
        for key in [k for k,h in self.block_assignments.items() if h==holder]:
            e=self.live.get(key)
            if e and self.block_volume(e)<=capacity and hypot(e.row-actor.row,e.col-actor.col)<.5:
                capacity-=self.block_volume(e)
            else:
                del self.block_assignments[key]
                self.log("release_block",holder=holder,target=key)

    def blocker(self,enemy):
        if enemy.airborne or enemy.key==STAR:
            return None
        need=self.block_volume(enemy)
        holder=self.block_assignments.get(enemy.id)
        if holder:
            self.trim_blocks(holder)
            if enemy.id in self.block_assignments:
                return self.ground_blockers[holder]
        for actor in self.ground_blockers.values():
            if hypot(enemy.row-actor.row,enemy.col-actor.col)>=.5:
                continue
            self.trim_blocks(actor.key)
            used=sum(self.block_volume(self.live[k]) for k,h in self.block_assignments.items() if h==actor.key)
            if self.active_block(actor)>=used+need:
                self.block_assignments[enemy.id]=actor.key
                self.log("register_block",holder=actor.key,target=enemy.id)
                return actor
        return None

    def attack_speed(self,actor,bonus=0):
        return super().attack_speed(actor,bonus+self.fields.attack_bonus(actor))

    def targets(self,actor,cells,tile_only=False):
        return [e for e in super().targets(actor,cells,tile_only) if self.targetable(actor,e)]

    def targetable(self,actor,e):
        if e.cursor.hidden:
            return False
        if e.key==STAR:
            r,c=cell(e.row,e.col)
            return abs(actor.row-r)+abs(actor.col-c)==1 and self.frame-self.fields.started.get(e.id,-1000)>=6
        hidden = ("invisible" in self.scene.recal.enemy_buffs[e.key]
                  or e.key==POLICE and self.frame<getattr(e,"invisible_until",0))
        if hidden and not self.blocker(e):
            return bool(self.mantra and getattr(self.mantra,"active",False) and
                        cell(e.row,e.col) in self.mantra.wide)
        return True

    def hit_stack(self,target):
        if target.prefab not in (SHIELD,BOOTH):
            return
        prefix="def_reduce." if target.prefab==SHIELD else "passive."
        cap=int(target.board[prefix+"max_stack_cnt"])
        target.stacks=min(cap,target.stacks+1)
        if target.stacks>=2:
            target.res=target.attr("magicResistance")+target.stacks*target.board[prefix+"magic_resistance"]/cap
            self.log("enemy_resistance_changed",target=target.id,resistance=target.res,stacks=target.stacks)

    def arts(self,actor,target,attack_raw,pen_raw=0,scale_raw=ONE,kind="arts_hit",output_raw=ONE):
        if target.key==STAR:
            if target.alive and self.frame-self.fields.started.get(target.id,-1000)>=6:
                self.fields.hit_star(actor,target)
                self.log(kind,operator_id=actor.uid,target=target.id,damage=0,hp_after=target.hp/ONE)
            return 0
        loss=super().arts(actor,target,attack_raw,pen_raw,scale_raw,kind,output_raw)
        if loss>0 and target.alive:
            self.hit_stack(target)
        return loss

    def finish_enemy(self,target):
        if not target.alive or target.key==STAR:
            return
        super().finish_enemy(target)
        self.block_assignments.pop(target.id,None)
        for host in tuple(self.operators.values()):
            if host.alive and hasattr(host.handler,"death_of"):
                host.handler.death_of(target)
        if target.prefab==BOOTH:
            self.death_queue[self.frame+30].append(("blast",target))
            self.death_queue[self.frame+33].append(("eject",target))

    def debris_collision(self,star,enemy):
        attack=self.fields.rock["HitEnemy.enemy_damage"]*self.fields.rock["HitEnemy.damage_scale"]
        hit=ordinary_physical_hit(attack_raw=_raw_f32(attack),defense_raw=_raw_f32(enemy.attr("def")),
            received_scale_raw=_raw_f32(self.fields.damage_multiplier(star,enemy,"physical")),hp_raw=enemy.hp)
        before=enemy.hp
        enemy.hp=hit.hp_after_raw
        self.log("debris_collision",source=star.id,target=enemy.id,damage=(before-enemy.hp)/ONE,hp_after=enemy.hp/ONE)
        if enemy.hp<=0:
            self.finish_enemy(enemy)
        elif enemy.key!=CROSS:
            self.hit_stack(enemy)
            from .caster_ranges import DIRECTION
            direction=DIRECTION[cardinal(enemy.row-star.row,enemy.col-star.col)]
            enemy.forced=start_push(self.tables,enemy_push_profile(self.tables,enemy.prefab),
                (enemy.row,enemy.col),direction,force_level=self.fields.rock["HitEnemy.force"],
                weight=enemy.attr("massLevel"),frame=self.frame,previous=enemy.forced,
                move_multiplier=enemy.cursor.route["level_move_multiplier"])

    def push(self,actor,target,force_level):
        if target.key==STAR:
            self.fields.propel(target,actor.direction)
        elif target.key!=CROSS:
            super().push(actor,target,force_level)

    def movement(self,enemy):
        if enemy.key==STAR:
            self.fields.move_star(enemy)
        else:
            if enemy.key.startswith("enemy_1328_cbjedi") and enemy.forced and enemy.forced.active:
                if self.frame>=getattr(enemy,"bleed_next",0):
                    before=enemy.hp
                    enemy.hp=max(0,before-_raw_f32(enemy.board["unbalanced_bleed.damage"]))
                    self.log("unbalanced_bleed",target=enemy.id,damage=(before-enemy.hp)/ONE,hp_after=enemy.hp/ONE)
                    enemy.bleed_next=self.frame+round(30*enemy.board["unbalanced_bleed.interval"])
                    if not enemy.hp:
                        self.finish_enemy(enemy)
                        return
            else:
                enemy.bleed_next=0
            super().movement(enemy)

    def objectives_clear(self):
        return not self.death_queue and not any(e.objective for e in self.live.values())

    def objective_schedule(self):
        return dict(self.schedule,events=[e for e in self.schedule["events"] if e.get("enemy_key")!=STAR]+self.extra_spawns)

    def death_events(self):
        for kind,parent in self.death_queue.pop(self.frame,()):
            if kind=="blast":
                victims=[a for a in self.operators.values() if hypot(a.row-parent.row,a.col-parent.col)<=1.25+self.hostile._body(a)[0]]
                self.log("booth_explosion",source=parent.id,targets=[a.key for a in victims])
                for actor in victims:
                    self.hurt(parent,actor,_raw_f32(parent.attr("atk")*parent.board["Boom.atk_scale"]),"physical","booth_blast_hit")
            else:
                k=parent.board["passive.enemy_key"]
                spawn=dict(parent.spawn,frame=self.frame,instance_id=parent.id+"/eject",enemy_key=k)
                e=self.enemy_type(self,spawn,len(self.enemies))
                e.cursor.index=parent.cursor.index
                e.cursor.position=cell(parent.row,parent.col)
                e.previous=e.cursor.position
                if k==POLICE:
                    e.invisible_until=self.frame+round(e.board["Invisible.invisible_duration"]*30)
                self.extra_spawns.append(spawn)
                self.enemies[e.id]=self.live[e.id]=e
                self.log("spawn",target=e.id,enemy=k,route=spawn["route_index"],parent=parent.id,max_hp=e.attr("maxHp"))

    def run(self):
        result=super().run()
        # The preliminary projection is taken on the last kill. Publish the outcome
        # at the frame actually returned, after recycling or on the zero-life tick.
        result["settlement"] = self.project_settlement()
        planned={e["instance_id"] for e in self.schedule["events"] if e.get("kind")=="spawn" and e.get("enemy_key")!=STAR}
        processed={e["target"] for e in self.events if e["kind"] in ("enemy_killed","enemy_escaped")}
        result.update(contract_score=self.scene.recal.scoring,combat_unresolved=list(self.unresolved.values()),applied_rules=[e for e in self.events if e["kind"]=="rule_applied"],
            objective_count=len(planned),hud_count=dict(processed=len(planned & processed),total=len(planned)),
            spawned_objectives=sum(e.objective for e in self.enemies.values()),stage_victory_projected=result["stop"]=="stage_victory_projected",
            enemy_stats={e.id:dict(enemy=e.key,max_hp=e.attr("maxHp"),hp=max(0,e.hp)/ONE,birth=e.birth,
                                    counted=e.objective,rank=e.level) for e in self.enemies.values()})
        return result
