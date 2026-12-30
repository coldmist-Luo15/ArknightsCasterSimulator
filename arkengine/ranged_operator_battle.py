"""Ordinary wave, cards, moving receivers and projectiles on the 30 Hz caster clock."""
from collections import defaultdict

from .animated_attack_clock import projectile_timing
from .action_timeline import ActionTimeline
from .attack_range import circle_in_range, range_cells
from .baked_mount import single
from .blocking import StationaryBlockSearch
from .blacksteel_live import attach_blacksteel
from .battle_random import battle_observer
from .battle_snapshot import SnapshotFrames, run_frame_battle
from .caster_prefabs import caster_prefab_evidence
from .caster_catalog import PURGATORY
from .continuous_ranged import prepare_continuous_ranged
from .damage import HP_EPSILON, ordinary_arts_hit, ordinary_physical_hit
from .deployment import manual_protected
from .elemental_projectiles import ranged_shot_release, stable_enemy_mount, stationary_cast_mounts
from .enemy_elements import EnemyElements
from .enemy_speed import move_attribute, movement_cap
from .fixed import ONE
from .input_readiness import stage_readiness
from .marcil_deploy import _birth
from .mystic_timing import fixed_wait_frames
from .ordinary_receiver_buffs import ReceiverBuffs, passive_buffs
from .phalanx_wave import run_with_phalanx_waves
from .purgatory_sp import PurgatoryAura, credit_sp, support_gauge
from .skill_recovery import deploy_skill
from .sbell_live import blocked_enemy_attack
from .stage_deployment import RangedReentries
from .terrain_recovery import advance_runes, rune_tiles
from .trace_motion import ordinary_trace_step, paracurve_horizontal_step
from .volley_damage import _raw_f32


BLOCK_FREE_FLAGS = frozenset(("BLOCK_FREE","LEVITATE","DISAPPEARED"))


class RangedOperatorBattle(SnapshotFrames):
    def __init__(self,tables,request,releases):
        self.tables,self.request=tables,request
        self.frame = 0
        self._next_frame = 0
        self._terminal = None
        deck_only=not any(a["operator_id"]==self.uid and a.get("kind","deploy")=="deploy" for a in request["actions"])
        self.card,self.stage,self.first,self.scene,self.world=prepare_continuous_ranged(
            tables,request,self.uid,releases,native_walk=getattr(self,"native_walk",True),deck_only=deck_only,include_bench=True,
            healing_tiles=True, defer_deployments=True)
        self.healing_tiles=rune_tiles(self.world.scene)
        self.orders=RangedReentries(tables,self.stage,self.world,request,self.first["frame"])
        self.timeline = ActionTimeline.attach(request["actions"], self.orders.orders, ordinary=True)
        self.action_operators = self.orders.manual_operators
        self.dt=tables.fixed_timestep()
        self.step=_raw_f32(self.dt)
        self.slot=self.card["skill"]
        self.panel=self.card["panel_attributes"]
        self.ev=caster_prefab_evidence(tables,self.uid,self.slot,skill_level=self.card["skill_level"],
            module_id=self.card["module"],module_level=self.card["module_level"])
        self.bb={b["key"]:b["value"] for b in (self.card["skill_row"] or {}).get("blackboard",())}
        self.rng=tables.combat_random(request.get("battle_random_seed",0))
        self.states={k:EnemyElements.from_scene_enemy(tables,dict(v,hp_q32=_raw_f32(v["hp"]))) for k,v in self.world.stats.items()}
        self.radii={k:tables.enemy_circle(v["prefab"]) for k,v in self.world.stats.items()}
        self.events=[]
        self.units={}
        self.walks={}
        self.blockers={}
        self.melee_clocks={}
        self.melee_interrupts={}
        self.resolve_hp={}
        self.snow_motion=None
        self.melee_profiles={}
        self.pending=[]
        self.flights=[]
        self.placement=None
        self.generation=None
        self.world.present=False
        self.world.hp=0
        if self.world.incoming:
            self.world.incoming.units.clear()
        self.sp=None
        self.purgatory_aura = PurgatoryAura.from_squad(tables, request["squad"])
        self.support_gauges = {}
        self.corrections=defaultdict(list)
        for hit in request.get("buildup_before_attacks",()):
            self.corrections[hit["frame"],hit.get("phase","before_attack_search")].append(hit)
        self.receiver_buffs={}
        self.buff_events=defaultdict(list)
        self.ally_heals=defaultdict(list)
        for event in request.get("ally_heals",()):
            self.ally_heals[event["frame"]].append(event)
        for event in request.get("enemy_receiver_buffs",()):
            self.buff_events[event["frame"]].append(event)
        for key,row in self.world.stats.items():
            for buff in passive_buffs(tables,"enemies",row["prefab"]):
                attrs=buff.get("attributes") or {}
                if 13 in attrs.get("abnormalImmunes",()):
                    row["root_immune"]=True
                if buff.get("templateKey") in ("evade","evade_magic","evade_physical","evade_ranged"):
                    values={b["key"]:b["value"] for b in buff.get("blackboard") or ()}
                    if "prob" in values:
                        frame=self.world.births[key]["frame"]
                        self.buff_events[frame].append(dict(frame=frame,target=key,template=buff["templateKey"],prob=values["prob"]))
        self.blacksteel=attach_blacksteel(self)
        self.spawn_counts=defaultdict(int)
        for birth in self.world.births.values():
            self.spawn_counts[birth["frame"]]+=1

    def log(self,kind,frame,**data):
        self.events.append(dict(kind=kind,frame=frame,**data))

    def alive(self,key):
        return self.states[key].hp>HP_EPSILON and key not in self.world.departed

    def ticks(self,seconds):
        return fixed_wait_frames(single(single(seconds)/self.dt))

    def area(self,key):
        return range_cells(self.card[key] or self.card["base_range"],self.placement,self.scene["rows"],self.scene["cols"])

    def deploy(self,frame,place):
        tile=self.world.tiles[place["row"],place["col"]]
        self.placement=dict(place,tile_z=tile["position"]["z"]-tile["locate_height_offset"])
        self.view="Back" if place["direction"]=="UP" else "Front"
        self.sign=-1 if place["direction"]=="LEFT" else 1
        self.generation=frame
        self.world.present=True
        self.world.deployment_frame=frame
        self.world.hp=_raw_f32(self.panel["maxHp"])
        self.sp=deploy_skill(self.tables,self.card,frame)[0].state if self.card["skill_row"] else None
        self.cells=self.area("base_range")
        self.skill_cells=self.area("skill_range")
        self.next_attack=frame+_birth(self.tables,self.card,self.ev,self.view)["born_exit_update"]+1
        self.log("deployed",frame,operator_id=self.uid)

    def clear_owner(self):
        self.pending.clear()
        self.generation=None

    def pool(self,frame,cells,*,observer_born=None):
        return [r for r in self.world.snapshot(frame,observer_born=observer_born) if self.alive(r["id"]) and
                circle_in_range(r["row"],r["col"],self.radii[r["id"]],cells,box_query=True)]

    def release_attack(self,frame,row,ability,period,mode=None,**data):
        if row["col"]!=self.placement["col"]:
            self.sign=1 if row["col"]>self.placement["col"] else -1
        shot=ranged_shot_release(self.tables,self.ev,ability,attack_frame=frame,attack_interval=period/ONE,
                                 facing=self.view,mode_path=mode)
        shot.update(data,target=row["id"],projectile=ability["_projectileKey"],sign=self.sign,generation=self.generation)
        self.pending.append(shot)
        self.last_attack_timing=projectile_timing(shot,period,self.step)
        self.next_attack=frame+self.last_attack_timing.repeat_frames(self.step)
        return shot

    def projectile_receiver(self,key,frame,birth):
        return self.world.by_id(key,frame,projectile_born=birth)

    def advance_projectile(self, frame, shot, dest):
        if shot["motion"] == "ParacurveMovement":
            return paracurve_horizontal_step(shot["position"], dest, shot["speed"], self.dt, True)
        trace = ordinary_trace_step(shot["position"], dest, effective_dt=self.dt, round_position=True, speed=shot["speed"])
        return trace.position, trace.reached

    def bolts(self,frame,*,before_birth=None):
        for shot in self.flights[:]:
            if shot.get("advanced")==frame or before_birth is not None and shot["release_frame"]>=before_birth:
                continue
            shot["advanced"]=frame
            key=shot["target"]
            r=self.projectile_receiver(key,frame,shot["release_frame"]) if self.alive(key) else None
            if r:
                dest=stable_enemy_mount(self.tables,r)
                dest=(*dest[:2],dest[2]+r.get("height_offset",0))
                pos,hit=self.advance_projectile(frame,shot,dest)
                shot["position"]=pos
                if not hit and frame<shot["expiry"]:
                    continue
                if not self.invincible(key,frame):
                    self.impact(frame,r,shot)
            self.flights.remove(shot)
        if before_birth is not None:
            return
        for shot in self.pending[:]:
            if frame!=shot["release_frame"]:
                continue
            self.pending.remove(shot)
            self.release_pending(frame, shot)

    def release_pending(self, frame, shot):
        key = shot["target"]
        row = self.world.by_id(key, frame, observer_born=shot.get("generation")) if self.alive(key) else None
        if row is not None:
            self.launch_projectile(frame, shot, row)

    def launch_projectile(self, frame, shot, row, *, mount=2, field="muzzlaTransform"):
        source = shot.get("source", self.uid)
        placement = shot.get("placement", self.placement)
        facing = shot["view"] if "view" in shot else self.view
        shot["position"], _ = stationary_cast_mounts(self.tables, source, shot["clock"], placement, row,
                                                      facing, mount=mount, field=field, caster_face_sign=shot["sign"])
        model = self.tables.flight_model(shot["projectile"])
        shot.update(motion=model["movement"], speed=model["speed"], expiry=frame+self.ticks(model["lifetime"]))
        self.flights.append(shot)
        details = dict(source=source, packet=shot["packet"], mount=mount) if "packet" in shot and "source" in shot else {}
        self.log("projectile_release", frame, target=row["id"], projectile=shot["projectile"], **details)

    def stunned(self,uid,frame):
        return frame<self.units.get(uid,{}).get("stun_until",0)

    def reject_stunned(self,frame,action):
        uid=action["operator_id"]
        if action.get("kind")=="skill" and self.stunned(uid,frame):
            self.log("skill_rejected",frame,source=uid,operator_id=uid,reason="stunned")
            return True
        return False

    def invincible(self,key,frame):
        if frame<getattr(self.world,"protected_until",{}).get(key,0):
            return True
        flags=self.world.wave.flags
        return bool(flags and "INVINCIBLE" in flags.at(key,frame))

    def resistance(self,key,frame):
        flags=self.world.wave.flags
        ratio=.5 if flags and "STATUS_RESISTANCE" in flags.at(key,frame) else 1.
        for span in self.request.get("enemy_status_resistance",()):
            if span["target"]==key and span["start_frame"]<=frame<=span["end_frame"]:
                ratio=span["remaining_ratio"]
        return ratio

    def control(self,key,frame,ratio=0):
        if key not in self.walks and key in self.world.positions[frame]:
            self.walks[key]=self.world.start_walk(self.tables,key,frame,ratio)
        elif key in self.walks and ratio:
            walk=self.walks[key]
            walk.slow=movement_cap(move_attribute(walk.route["base_move_speed"],ratio_delta=ratio),walk.route["level_move_multiplier"])

    def movement(self,key,frame):
        return False,False,0

    def update_walks(self,frame):
        for key,walk in tuple(self.walks.items()):
            paused,slowed,ratio=self.movement(key,frame)
            blocked=any(key in b.manager.blocked for b in self.blockers.values())
            if self.alive(key):
                cap=self.blacksteel.speed_cap(key,frame,walk,ratio if slowed else 0) if self.blacksteel else None
                fear=getattr(self,"squad_fear",None)
                snow=getattr(self,"snow_motion",None)
                motion=snow.motion(key,walk,frame) if snow else None
                board=getattr(self,"shared_board",None)
                if not motion and board and board.time_field:
                    motion=board.time_field.motion(key,frame)
                if not self.alive(key):
                    walk=None
                elif motion or not fear or not fear.advance(key,frame,ratio if slowed else 0,paused or blocked,cap):
                    walk=self.world.step_walk(self.tables,walk,key,frame,ratio,slowed=slowed,
                                              paused=paused or blocked,cap=cap,displacement=motion)
            if walk and self.alive(key):
                self.walks[key]=walk
            else:
                del self.walks[key]
        if self.blockers:
            hp={k:s.hp for k,s in self.states.items()}
            for uid,b in list(self.blockers.items()):
                if uid not in self.blockers:
                    continue
                # 已阻挡者逐帧检查解除。只有搜索帧、在场且有生命的其他敌人才会参加新登记。
                # 保留候选遍历顺序，并在每个阻挡者开始时读取上一位刚释放或登记的结果。
                held=b.manager.blocked
                searching=b.search_due(frame)
                positions=self.world.positions[frame]
                if searching or held:
                    stunned=self.stunned(uid,frame)
                    elsewhere={k for u,o in self.blockers.items() if u!=uid for k in o.manager.blocked}
                    candidates=(b.candidates.items() if searching or len(held)>1
                                else [(k,b.candidates[k]) for k in held])
                else:
                    candidates=()
                for key,candidate in candidates:
                    if key not in held and (not searching or hp[key]<=0 or positions.get(key) is None):
                        continue
                    flags=self.world.wave.flags.at(key,frame) if self.world.wave.flags else ()
                    candidate["block_free"]=(stunned or not BLOCK_FREE_FLAGS.isdisjoint(flags)
                        or self.unblockable(key,frame) or bool(self.blacksteel and self.blacksteel.block_free(key,frame))
                        or bool(getattr(self,"snow_motion",None) and self.snow_motion.moving(key)))
                    if candidate["block_free"] and key in held:
                        b.manager.release(key)
                        b.stable.pop(key,None)
                        b.tweens.pop(key,None)
                        self.melee_clocks.pop((uid,key),None)
                        self.log("release_block",frame,target=key,holder=uid)
                    candidate["blocked_elsewhere"]=key in elsewhere
                before=set(b.manager.blocked)
                b.update(frame,self.world.stats,hp,self.events,positions=self.world.positions[frame])
                for key in tuple(b.manager.blocked):
                    if uid not in self.blockers:
                        break
                    if key not in b.manager.blocked:
                        continue
                    ranged=self.world.incoming
                    shared=ranged and ranged.shared_block_attack(key)
                    if key not in before:
                        self.control(key,frame)
                        if not shared:
                            self.melee_clocks[uid,key]=(frame+1,None)
                            if ranged and key in ranged.enemies:
                                ranged.enemies[key]["shot"]=None
                    self.world.positions[frame][key]=b.candidates[key]["position"]
                    if key in self.walks:
                        self.walks[key].position=b.candidates[key]["position"]
                    if not shared:
                        self.blocked_attack(frame,uid,key)
            held_now={k for b in self.blockers.values() for k in b.manager.blocked}
            for key,row in self.world.stats.items():
                row["blocked"]=key in held_now

    def unblockable(self,key,frame):
        return False

    def blocked_attack(self,frame,uid,key):
        snow=getattr(self,"snow_motion",None)
        if ((getattr(self,"shared_board",None) and frame<self.shared_board.targets_by_key[key].stun_until)
                or (snow and snow.frozen.get(key,0)>frame)):
            self.melee_clocks.pop((uid,key),None)
            return
        w=self.world
        unit=self.units[uid]
        if unit["hp"]<=HP_EPSILON:
            return
        enemy=w.stats[key]["enemy_key"]
        if enemy not in self.melee_profiles:
            self.melee_profiles[enemy]=blocked_enemy_attack(self.tables,w.wave,w.incoming,key)
        profile=self.melee_profiles[enemy]
        if self.blacksteel:
            profile=self.blacksteel.energy.blocked(key,profile)
        delay,period,power,magical=profile
        if snow and any(t>frame for t in snow.cold.get(key,())):
            aspd=w.scene.enemies[enemy]["attributes"]["attackSpeed"]["m_value"]
            delay,period=(round(v*aspd/max(10,aspd-30)) for v in (delay,period))
        ready,hit=self.melee_clocks.setdefault((uid,key),(frame+1,None))
        shared=getattr(self,"shared_board",None)
        mantra=shared.mantra if shared else None
        if frame==ready:
            self.melee_clocks[uid,key]=frame+period,frame+delay
            if mantra and mantra.delay_for(key) is not None and mantra.delay<delay:
                self.melee_interrupts[uid,key]=frame+mantra.delay
        if mantra and hit is not None and frame in (hit,self.melee_interrupts.get((uid,key))):
            self.melee_interrupts.pop((uid,key),None)
            if not mantra.interrupt_enemy(frame,key):
                self.melee_clocks.pop((uid,key),None)
                return
        if frame!=hit:
            return
        if magical:
            packet=ordinary_arts_hit(attack_raw=power,resistance_raw=w.receiver.resistances[uid],hp_raw=unit["hp"])
        else:
            defense=w.receiver.defenses[uid]
            if self.blacksteel:
                defense=self.blacksteel.defense(uid,frame,defense)
            packet=ordinary_physical_hit(attack_raw=power,defense_raw=defense,hp_raw=unit["hp"])
        self.receive_packet(frame,uid,key,packet,magical,"blocked_enemy_hit")

    def receive_packet(self,frame,uid,key,packet,magical,kind):
        """Route direct damage through the same summon, transfer, HP and exit callbacks."""
        unit=self.units[uid]
        w=self.world
        if manual_protected(unit, frame):
            self.log("deployment_protected",frame,holder=uid,source=key)
            return
        loss=packet.damage_raw
        if getattr(self,"shared_board",None):
            loss=self.shared_board.incoming_damage(frame,uid,key,loss,"MAGICAL" if magical else "PHYSICAL")
        if unit.get("summoner") and hasattr(self, "summon_damage"):
            loss, hp = self.summon_damage(frame,uid,key,loss,"MAGICAL" if magical else "PHYSICAL")
            self.log(kind,frame,source=key,holder=uid,damage_q32=loss,holder_hp_q32=hp)
            return
        resolve_hp=getattr(self,"resolve_hp",None)
        if resolve_hp and uid in resolve_hp:
            unit["hp"]=resolve_hp[uid](frame,key,unit["hp"],loss,{})
            if uid==self.uid:
                w.hp=unit["hp"]
        elif uid==self.uid:
            applied=self.receive(frame,key,loss,"MAGICAL" if magical else "PHYSICAL")
            if applied is not None:
                loss=applied
            unit["hp"]=w.hp
        else:
            unit["hp"]=packet.hp_after_raw if loss==packet.damage_raw else max(0,unit["hp"]-loss)
        self.log(kind,frame,source=key,holder=uid,damage_q32=loss,holder_hp_q32=unit["hp"])
        if w.incoming and uid in w.incoming.units:
            w.incoming.units[uid]["hp"]=unit["hp"]
        if unit["hp"]<=HP_EPSILON:
            self.orders.leave(frame,uid,manual=False)
            if uid==self.uid:
                w.remove_owner(frame,self.events,"operator_defeated")
                self.clear_owner()
            else:
                self.log("operator_defeated",frame,operator_id=uid)
                if w.incoming:
                    w.incoming.withdraw(uid)

    def sync_cards(self,frame):
        w=self.world
        self.orders.advance(frame,self.events,overlap_at=getattr(self,"overlap_at",None),
                            replace=getattr(self,"replace_summon",None),record_inputs=True)
        for uid in self.units.keys()-self.orders.placed.keys():
            if self.units[uid].get("summoner"):
                continue
            self.units.pop(uid)
            b=self.blockers.pop(uid,None)
            if b:
                for k in b.manager.blocked:
                    w.stats[k]["blocked"]=False
            if w.incoming:
                w.incoming.withdraw(uid)
        for uid,place in self.orders.placed.items():
            if uid in self.units:
                continue
            panel=w.cards[uid]["panel_attributes"]
            unit=dict(placement=place,manual_operator=True,hp=_raw_f32(panel["maxHp"]),maximum=_raw_f32(panel["maxHp"]))
            unit["healable"]=not any(7 in (b.get("attributes") or {}).get("abnormalFlags",())
                                      for b in passive_buffs(self.tables,"characters",uid))
            shape=self.tables._component_fields("characters",uid,("m_Radius",),"ranged_ally_collision",component_type="CircleCollider2D")
            unit["radius"]=shape["m_Radius"]
            self.units[uid]=unit
            if w.incoming:
                w.incoming.units[uid]=dict(w.unit_templates[uid],placement=place.copy(),hp=unit["hp"])
                w.incoming.move_holder(uid,place["row"],place["col"])
            capacity=int(self.tables.read("excel/character_table.json")[uid]["phases"][w.cards[uid]["elite"]]["attributesKeyFrames"][-1]["data"]["blockCnt"])
            if capacity and w.scene.tile(place["row"],place["col"])["heightType"]=="LOWLAND":
                candidates=[dict(r,row=0,col=0,instance_uid=w.births[k]["order"],motion_mode="FLY" if r.get("airborne") else "WALK",
                                 special_condition_passed=not r.get("block_free",False)) for k,r in w.stats.items()]
                self.blockers[uid]=StationaryBlockSearch(self.tables,dict(position=(place["row"],place["col"]),holder=uid,
                    capacity=capacity,mode="WALK",first_search_frame=frame+1),candidates)
            if uid==self.uid:
                self.deploy(frame,place)
        for action in self.orders.orders.get(frame,()):
            uid=action["operator_id"]
            if action.get("kind")=="move_ally" and uid in self.units and uid!=self.uid:
                place=self.units[uid]["placement"]
                self.orders.field.occupied.discard((place["row"],place["col"]))
                place.update(row=action["row"],col=action["col"])
                self.orders.field.occupied.add((place["row"],place["col"]))
                if w.incoming:
                    w.incoming.move_holder(uid,place["row"],place["col"])
                if uid in self.blockers:
                    self.blockers[uid].manager.position=(place["row"],place["col"])

    def receive(self,frame,source,loss,damage_type):
        self.world.hp=max(0,self.world.hp-loss)

    def tick(self,frame):
        pass

    def button(self,frame,action):
        pass

    def after_frame(self,frame):
        pass

    def before_incoming(self,frame):
        pass

    def player_action(self,frame,action):
        if not self.world.present or self.reject_stunned(frame,action):
            return
        if action.get("kind")=="skill":
            self.button(frame,action)
        elif action.get("kind")=="withdraw":
            self.withdraw(frame)

    def actions_for_frame(self, frame):
        return [a for a in self.orders.orders.get(frame, ()) if a["operator_id"] in self.action_operators]

    def sp_locked(self, frame):
        return False

    def owns_sp_gauge(self, uid):
        return uid == self.uid

    def update_purgatory(self, frame):
        placements = self.orders.placed
        for uid in self.support_gauges.keys()-placements.keys():
            del self.support_gauges[uid]
        for uid, place in placements.items():
            if self.owns_sp_gauge(uid) or uid not in self.purgatory_aura.casters:
                continue
            if uid not in self.support_gauges or place["frame"] == frame:
                card = self.orders.field.initial["cards"][uid]
                self.support_gauges[uid] = support_gauge(self.tables, card, frame)
            elif self.support_gauges[uid] is not None:
                self.support_gauges[uid].advance(self.step)
        self.purgatory_aura.update(placements, lambda uid,n,why: self.purgatory_grant(frame,uid,n,why))

    def external_sp_gauge(self, frame, uid):
        if uid == self.uid and self.sp is not None:
            return self.sp, self.sp_locked(frame)
        if self.support_gauges.get(uid) is not None:
            return self.support_gauges[uid], False
        return None

    def purgatory_grant(self, frame, uid, amount, reason):
        state = self.external_sp_gauge(frame, uid)
        if state is not None:
            gauge, blocked = state
            self.log("purgatory_sp", frame, source=PURGATORY, target=uid, reason=reason, requested=amount,
                     **credit_sp(gauge, amount, blocked))

    def advance(self, horizon=None):
        """Advance through an inclusive frame on this wave schedule."""
        if self._terminal is not None:
            return self._terminal
        w=self.world
        trace = stage_readiness.get()
        observe_sp = trace is not None and self.uid in trace.skills
        observer = battle_observer.get()
        end_frame = self.request["end_frame"]
        if horizon is not None:
            end_frame = min(horizon, end_frame)
        for frame in range(self._next_frame, end_frame+1):
            self.frame = frame
            if observer is not None:
                observer.before_frame(self, frame)
            self.sync_cards(frame)
            if self.snow_motion:
                self.snow_motion.advance_status(frame)
            if self.purgatory_aura:
                self.update_purgatory(frame)
            actions = self.actions_for_frame(frame)
            for a in actions:
                if a.get("kind")=="servant_withdraw" and a.get("phase")=="before_tick":
                    self.player_action(frame,a)
            for event in self.buff_events.get(frame,()):
                key=event["target"]
                if key not in self.receiver_buffs:
                    receiver=self.receiver_buffs[key]=ReceiverBuffs(self.tables,self.rng)
                    self.states[key].on_take_ordinary_damage=receiver.damage
                self.receiver_buffs[key].attach(event)
            for k,state in self.states.items():
                if w.births[k]["frame"]<=frame and self.alive(k):
                    before=len(state.events)
                    state.tick(frame)
                    for event in state.events[before:]:
                        self.events.append(dict(event,target=k))
                        if event.get("damage_q32") and hasattr(self,"after_ally_damage"):
                            self.after_ally_damage(frame,k,event["damage_q32"])
            shared_board=getattr(self,"shared_board",None)
            w.allied_impacts(frame,self.states,self.events,on_dark=shared_board.on_dark if shared_board else None,arts_modifier=getattr(self,"ally_magic",None),
                             after_damage=getattr(self,"after_ally_damage",None))
            for hit in self.corrections.get((frame,"before_attack_search"),()):
                self.states[hit["target"]].apply_buildup(frame,hit["element"],hit["amount_q32"])
            if self.healing_tiles:
                advance_runes(self,frame)
            self.before_incoming(frame)
            if self.blacksteel and frame:
                self.blacksteel.objects(frame)
            mantra=shared_board.mantra if shared_board else None
            w.receive(frame,self.states,self.events,owner_damage=self.receive,taunt=getattr(self,"taunts",None),
                      before_fire=mantra.interrupt_enemy if mantra else None,
                      interrupt_delay=mantra.delay_for if mantra else None,
                      field_scale=shared_board.projectile_scale if shared_board else None,
                      incoming_damage=shared_board.incoming_damage if shared_board else None,
                      summon_damage=getattr(self,"summon_damage",None),resolve_hp=getattr(self,"resolve_hp",None))
            if w.incoming:
                for uid,unit in tuple(self.units.items()):
                    live=w.incoming.units.get(uid)
                    unit["hp"]=live["hp"] if live else 0
                    if not live:
                        self.orders.leave(frame,uid,manual=False)
                        if uid==self.uid and self.generation is not None:
                            self.clear_owner()
            for event in self.ally_heals.get(frame,()):
                uid=event["target"]
                unit=self.units.get(uid)
                if unit and unit["hp"]>HP_EPSILON and unit["healable"]:
                    amount=_raw_f32(event["amount"])
                    restored=min(amount,unit["maximum"]-unit["hp"])
                    unit["hp"]+=restored
                    if uid==self.uid:
                        w.hp=unit["hp"]
                    if w.incoming:
                        w.incoming.units[uid]["hp"]=unit["hp"]
                    self.log("ally_heal",frame,target=uid,displayed_heal_q32=amount,restored_q32=restored)
            self.update_walks(frame)
            if w.incoming:
                w.incoming.blocked_targets={k:uid for uid,b in self.blockers.items() for k in b.manager.blocked}
                w.incoming.blocked_sources=set(w.incoming.blocked_targets)
            if w.settle_exits(frame,self.alive) is not None:
                self._next_frame = frame + 1
                self._terminal = "stage_defeat"
                return self._terminal
            if self.blacksteel:
                self.blacksteel.field.aura(frame)
            self.tick(frame)
            for hit in self.corrections.get((frame,"after_attack_search"),()):
                self.states[hit["target"]].apply_buildup(frame,hit["element"],hit["amount_q32"])
            for a in actions:
                if a.get("kind")!="skill" and a.get("phase")=="before_coroutines":
                    self.player_action(frame,a)
            self.rng.advance_spawn_offsets(self.spawn_counts.get(frame,0))
            self.after_frame(frame)
            if self.blacksteel and frame:
                self.blacksteel.coroutines(frame)
            if self.timeline and self.timeline.observe(self, frame, before_input=True):
                # 早阶段的按键已交付，不能再次调用可能有副作用的 actions_for_frame。
                actions = [a for a in self.orders.orders[frame] if a["operator_id"] in self.action_operators
                           and a.get("phase", "after_tick") == "after_tick"]
            if observe_sp:
                trace.observe(self.uid, frame, w.present and self.sp is not None and self.sp.points >= self.sp.cost)
            for a in actions:
                if a.get("kind")=="servant_withdraw" and a.get("phase")=="before_tick":
                    continue
                if a.get("kind")=="skill" or a.get("phase")!="before_coroutines":
                    if observe_sp and a.get("kind") == "skill" and a["operator_id"] == self.uid:
                        trace.record(frame, self.uid, "skill", self.uid, "sp_ready_since")
                    start = len(self.events)
                    self.player_action(frame,a)
                    if a.get("kind") == "skill":
                        same = [s for s in self.orders.orders[frame] if s.get("kind")=="skill"
                                and s.get("operator_id")==a["operator_id"]]
                        if len(same)>1:
                            ordinal = next((i for i,s in enumerate(same) if s is a), None)
                            if ordinal is not None:
                                for event in self.events[start:]:
                                    event["button_ordinal"] = ordinal
                    if observe_sp:
                        trace.observe(self.uid, frame, w.present and self.sp is not None and self.sp.points >= self.sp.cost)
            if self.timeline:
                self.timeline.observe(self, frame, before_input=False)
            self._next_frame = frame + 1
            if w.settled(frame,self.states,self.events):
                self._terminal = "stage_victory_projected"
                return self._terminal
            if observer is not None:
                observer.after_frame(self, frame)
        return "horizon"

    def run(self):
        reason = self.advance()
        w = self.world
        return w.stage_result(dict(stage=self.stage["code"],deployment=self.placement,operator_id=self.uid,skill=self.slot,
            **({"axis_decisions": self.timeline.report()} if self.timeline else {}),
            module=self.card["module"],module_level=self.card["module_level"],events=self.events,through_frame=self.frame,
            stop=reason,status=reason,source=self.tables.source,remaining_hp_q32={k:s.hp for k,s in self.states.items()},
            sp=self.sp.points if self.sp else None,source_hp_q32=w.hp,rng=dict(seed=self.request.get("battle_random_seed",0),draws=self.rng.draws)))

    def withdraw(self,frame):
        self.world.remove_owner(frame,self.events,"withdraw")
        self.orders.leave(frame,self.uid,manual=True)
        self.clear_owner()

    @classmethod
    def stage_run(cls,tables,request):
        # 普通整局的最后一手通常早于尾波，先给移动轨迹预留四分钟，减少从 F0 重建。
        return run_with_phalanx_waves(lambda t,r,s:run_frame_battle(cls,t,r,s),tables,request,
                                      first_window_frames=4*60*30)
