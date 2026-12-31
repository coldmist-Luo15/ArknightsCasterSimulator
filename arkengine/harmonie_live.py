"""和弦的储能、两套攻击模式和水域共用关卡的移动、阻挡与受击状态。"""
from .attack_range import circle_in_range
from .harmonie_motion import BlockingMotion
from .harmonie_dance import DanceAttacks
from .caster_cast import run_committed_cast
from .caster_start import resolve_cast_start
from .five_star_skills import HAMONI
from .harmonie_water import WaterAttacks, _water_assets
from .ranged_operator_battle import RangedOperatorBattle
from .skill_recovery import RecoveryTimer
from .stage_channel import object_position_frame
from .volley_damage import _raw_f32


class WaterAura:
    """Separate ground contact from periodically attaching damage to a selectable target."""

    def water(self,frame,rows):
        for key in tuple(self.wet-rows.keys()):
            self.wet.remove(key)
            self.dots.pop(key,None)
        for key,row in rows.items():
            contact=(frame>self.attach and frame>row["birth_frame"] and not row.get("airborne",False)
                     and circle_in_range(*row["position"],row["radius"],self.cells,box_query=True))
            if key in self.wet and key not in self.dots and row["targetable"] and (frame-self.attach-1)%10==0:
                first=self.visible_dot_tick(key,frame)
                self.attach_dot(key,first)
                self.log("water_damage_attached",frame,target=key,first_target_tick=first)
            if key in self.dots:
                first,timer=self.dots[key]
                if frame>=first and timer.advance(self.step):
                    self.damage(frame,key,_raw_f32(self.bb["damage_value"]),"water_damage")
            if contact and key not in self.wet and self.alive(key):
                self.wet.add(key)
                self.control(key,frame,self.bb["move_speed"])
                if row["targetable"]:
                    self.attach_dot(key,frame+1)
                self.log("water_enter",frame,target=key,position=row["position"],blocked=row["blocked"],
                         primary_eligible=(row["blocked"] or row["is_blocking"]) and row["targetable"],speed_delta=self.bb["move_speed"],stored=self.attacks.stored)
            elif not contact and key in self.wet:
                self.wet.remove(key)
                self.dots.pop(key,None)
                self.log("water_exit",frame,target=key,position=row["position"])

    def attach_dot(self,key,first):
        timer=RecoveryTimer(_raw_f32(self.pulse))
        timer.remaining=0
        self.dots[key]=(first,timer)


class HarmonieBattle(WaterAura,RangedOperatorBattle):
    uid=HAMONI

    def __init__(self,tables,request,releases):
        super().__init__(tables,request,releases)
        self.motion=BlockingMotion(self)
        self.configure(tables,request)

    def configure(self,tables,request):
        if self.slot==2:
            self.pulse,self.charge_key=_water_assets(self.ev)
        else:
            default,=(c["fields"] for c in self.ev["character"]["components"]
                      if c["path"]=="Modes/Default/Body/Attack" and c["script"]=="MultiChargeRangedAttack")
            self.charge_key=default["_chargeAnimKey"]
        self.hidden=request.get("enemy_invisible_until",{})
        self.wet=set()
        self.dots={}
        self.attacks=None
        self.attach=self.finish=self.recovery=None
        self.casts=[]

    def sp_locked(self, frame):
        return frame != self.generation and frame < self.recovery

    def deploy(self,frame,place):
        super().deploy(frame,place)
        self.first_attack=self.next_attack
        self.clock=run_committed_cast(self.tables,self.ev,horizon=0,facing=self.view,direction=place["direction"])["natural_end"]
        self.attach=self.finish=None
        self.recovery=frame+1
        flights=self.attacks.projectiles if self.attacks else []
        self.attacks=self.new_mode(self.first_attack-1,0,False)
        self.attacks.projectiles=self.flights=flights

    def new_mode(self,frame,stored,active):
        if self.slot==1 and active:
            return DanceAttacks(self,frame,stored)
        return WaterAttacks(self.tables,self.card,self.ev,self.placement,self.view,self.cells,frame,stored,self.charge_key,self.events,active=active)

    def clear_owner(self):
        super().clear_owner()
        self.attach=self.finish=None
        self.wet.clear()
        self.dots.clear()
        if self.attacks:
            self.attacks.pending=self.attacks.search=None
            # In-flight shots retain the last attack value, not the owner's hit-time talent.
            for shot in self.attacks.projectiles:
                shot.setdefault('detached_power',self.attacks.power)

    def movement(self,key,frame):
        return frame<self.motion.resume_move.get(key,0),key in self.wet,self.bb.get("move_speed",0)

    def blocked_attack(self,frame,uid,key):
        if not self.motion.blocked_attack(frame,uid,key):
            super().blocked_attack(frame,uid,key)

    def update_walks(self,frame):
        self.motion.before(frame)
        super().update_walks(frame)
        self.motion.after(frame)

    def button(self,frame,action):
        if self.finish and frame<self.finish:
            self.log("skill_while_active",frame,sp=self.sp.points)
            return
        awake=self.attacks.awake_until is not None and frame<self.attacks.awake_until
        state="born" if frame<self.first_attack-1 else "attack" if awake else "idle"
        cast=resolve_cast_start(self.tables,self.ev,frame=frame,sp=self.sp.points,direction=self.placement["direction"],
                                facing=self.view,phase=action.get("phase","after_tick"),owner_state=state)
        self.events.extend(cast["events"])
        self.casts.append(cast)
        if cast["cast_frame"] is not None:
            self.sp.points=cast["sp_after"]
            self.attach=cast["spell_frame"]
            self.finish=cast["cast_frame"]+self.clock["end"]
            self.recovery=cast["cast_frame"]+self.clock["first_recovery_tick"]

    def damage(self,frame,key,power,kind,**details):
        if self.invincible(key,frame):
            return
        state=self.states[key]
        hit=state.receive_ordinary(frame,source=self.uid,damage_type="arts",attack_q32=power,
                    mitigation_q32=_raw_f32(self.world.stats[key]["res"])+state.res_add)
        if hasattr(self,"arena"):
            self.after_hit(frame,key,hit["damage_q32"])
        self.log(kind,frame,target=key,damage_q32=hit["damage_q32"],hp_q32=state.hp,hp_after_q32=state.hp,
                 position=self.world.positions[frame][key],**details)

    def visible_dot_tick(self,key,frame):
        tick=object_position_frame(self.world.births[key],frame,self.world.positions,self.world.active,key,
                                   observer_born=self.generation,observer_phase="INPUT")
        return frame+int(tick==frame)

    def tick(self,frame):
        if not self.attacks:
            return
        if self.world.present and frame>self.generation:
            self.sp.advance(self.step,stopped=frame<self.recovery)
        rows={}
        for key in self.world.positions[frame]:
            row=self.world.receiver_at(key,frame) if self.alive(key) else None
            if row:
                flags=self.world.wave.flags.at(key,frame) if self.world.wave.flags else ()
                row.update(position=(row["row"],row["col"]),radius=self.radii[key],blocked=key in self.motion.held,
                           airborne=row.get("airborne",False) or self.states[key].airborne,
                           birth_frame=self.world.births[key]["frame"],
                           is_blocking=row.get("is_blocking",False) or "BLOCKING" in flags,
                           targetable=self.world.selectable(key,frame) and frame>self.hidden.get(key,-1) and key not in getattr(self.world,"sleeping",()))
                rows[key]=row
        if self.slot==2 and self.world.present and self.attach is not None and self.attach<=frame<=self.finish:
            self.water(frame,rows)
        hp={k:self.states[k].hp for k in rows}
        def pick(keys,tick):
            if len(keys)==1:
                return keys[0]
            ordered=self.world.wave.attack_order(keys,tick,after_objects=True)
            self.log("route_priority",tick,target=ordered[0],rank_by_target={key:i for i,key in enumerate(ordered)})
            return ordered[0]
        def apply(tick,key,power,kind,**details):
            self.damage(tick,key,power,kind,**details)
            hp[key]=self.states[key].hp
        if hasattr(self,"arena") and self.world.present:
            self.attacks.power=self.arena.attack(self.actor)
        self.attacks.advance(frame,rows,hp,pick,apply)
        if self.world.present and frame in (self.attach,self.finish):
            prior=self.attacks
            active=frame==self.attach
            self.attacks=self.new_mode(frame,prior.stored,active)
            if not active or self.slot!=1:
                self.attacks.face_sign=prior.face_sign
            self.attacks.projectiles=prior.projectiles
            label="water_mode_start" if self.slot==2 else "dance_mode_start"
            self.log(label if active else "restore_default_mode",frame,
                     retained_projectiles=len(prior.projectiles),stored=prior.stored)
            if prior.awake_until and frame<prior.awake_until:
                self.attacks.search=frame
                self.attacks.advance(frame,rows,hp,pick,apply,move_flights=False)
            if not active and self.slot==2:
                self.log("water_auras_detached",frame,owners_losing_water=sorted(self.wet))
                self.wet.clear()
                self.dots.clear()

    def run(self):
        result=super().run()
        result.update(casts=self.casts,stored=self.attacks.stored if self.attacks else 0,
                      skill_end_frame=self.finish,first_unblocked_recovery_tick=self.recovery)
        return result
