"""Ho'olheyak's independent directional tornadoes, aura receivers and levitation."""
from .animated_attack_clock import attack_interval
from .attack_range import circle_in_range
from .baked_mount import single
from .caster_equipment_traits import _trait_values
from .caster_runtime import default_attack
from .caster_start import resolve_cast_start
from .core_caster_skills import _talent
from .damage import HP_EPSILON
from .fixed import ONE, mul
from .hoolheyak_curve import tornado_scale
from .hoolheyak_stage import _magic_aura, _mass_aura, _vulnerability
from .hoolheyak_tornado import _profile
from .levitate import ordinary_levitate
from .hoolheyak_effects import LevitationField
from .hoolheyak_salvo import Salvo
from .ranged_operator_battle import RangedOperatorBattle
from .stage_channel import object_position_frame
from .volley_damage import _raw_f32


class HoolheyakBattle(RangedOperatorBattle):
    uid="char_4027_heyak"
    exact_contacts=True

    def __init__(self,tables,request,releases):
        super().__init__(tables,request,releases)
        self.lift_field=LevitationField(self,self.uid)
        self.configure(tables,request)

    def configure(self,tables,request):
        self.tornadoes=[]
        self.emissions={}
        self.lifts=self.lift_field.active
        self.recover_from=-1
        self.salvo=None
        self.volley=0
        self.talent=_talent(tables,self.card,0)
        self.trait=_trait_values(self.card)
        self.ordinary=default_attack(tables,self.uid)["fields"]
        self.power=_raw_f32(self.panel["atk"])
        self.mass=self.magic=None
        self.mode=self.expiry=None
        self.cleanses={}
        for event in request.get("silence_clears",()):
            self.cleanses.setdefault((event["frame"],event["phase"]),[]).append(event["target"])
        self.probes={}
        for event in request.get("silence_checks_after_objects",()):
            self.probes.setdefault(event["frame"],[]).append(event)

    def sp_locked(self, frame):
        return self.mode is not None or frame<self.recover_from

    def deploy(self,frame,place):
        super().deploy(frame,place)
        self.base_cells=self.cells
        self.mode=self.expiry=None
        self.heading=dict(UP=(1,0),DOWN=(-1,0),LEFT=(0,-1),RIGHT=(0,1))[place["direction"]]
        self.recover_from=frame+1
        if self.slot==2:
            self.salvo=Salvo(self)
        else:
            _,self.mounts,self.pre,self.repeat,self.life,self.mover,self.curve=_profile(self.tables,self.card,self.ev,self.view)
        self.auras(frame,False)

    def auras(self,frame,active):
        self.cells=self.skill_cells if active else self.base_cells
        self.mass=_mass_aura(self.tables,self.card,self.ev,self,frame,mode=f"S{self.slot}" if active else "Default")
        self.magic=_magic_aura(self.tables,self.ev,self,frame,self.trait)
        self.refresh_fragility()

    def refresh_fragility(self):
        if self.magic and hasattr(self,"arena"):
            for key,state in self.states.items():
                state.magic_fragility=_vulnerability(self.magic,key,self.trait)[0]

    def by_id(self,key,frame,*,after_objects=False,projectile_born=None):
        row=self.world.receiver_at(key,frame) if after_objects else self.world.by_id(key,frame,projectile_born=projectile_born)
        if row and self.lift_field.lifted(key,frame):
            row["airborne"]=True
        return row

    def projectile_receiver(self,key,frame,birth):
        return self.by_id(key,frame,projectile_born=birth)

    def ally_magic(self,hit,key,attack,res):
        scale=_vulnerability(self.magic,key,self.trait)[0] if self.magic else ONE
        return attack,res,scale

    def unblockable(self,key,frame):
        return key in self.lifts and frame<self.lifts[key].expires

    def movement(self,key,frame):
        lift=self.lifts.get(key)
        return bool(lift and frame<=lift.expires+1),False,0

    def cleanse(self,frame,phase):
        for key in self.cleanses.get((frame,phase),()):
            self.states[key].silence.clear()
            self.log("silence_cleared",frame,target=key,phase=phase)

    def update_walks(self,frame):
        self.cleanse(frame,"before_objects")
        self.lift_field.advance(frame)
        super().update_walks(frame)

    def clear_owner(self):
        super().clear_owner()
        if self.salvo:
            self.salvo.rounds.clear()
        if self.magic and hasattr(self,"arena"):
            for state in self.states.values():
                state.magic_fragility=ONE
        self.mass=self.magic=None
        self.emissions.clear()
        self.mode=self.expiry=None

    def button(self,frame,a):
        if self.mode is not None or self.sp.points<self.sp.cost:
            self.log("skill_rejected",frame,sp=self.sp.points)
            return
        cast=resolve_cast_start(self.tables,self.ev,frame=frame,facing=self.view,direction=self.placement["direction"],
            owner_state="attack" if self.pending else "idle",phase=a.get("phase","after_tick"),trigger="MANUAL",sp=self.sp.points)
        if cast.get("spell_frame") is None:
            self.log("skill_rejected",frame,reason=cast["status"],sp=self.sp.points)
            return
        self.sp.points=cast["sp_after"]
        self.mode=cast["spell_frame"]
        self.expiry=self.mode+self.ticks(self.card["skill_row"]["duration"])
        self.recover_from=self.expiry+1
        self.pending.clear()
        self.events.extend(cast["events"])

    def tick(self,frame):
        if not self.world.present or frame==self.generation:
            return
        if hasattr(self,"arena"):
            self.power=self.arena.attack(self.actor)
        if self.mass:
            self.mass.advance()
        if self.magic:
            self.magic.advance(save_before_update=True)
            self.refresh_fragility()
        if frame==self.mode:
            self.auras(frame,True)
            self.next_attack=frame+1
        if frame==self.expiry:
            self.auras(frame,False)
            self.mode=self.expiry=None
            self.emissions.clear()
            if self.salvo:
                self.salvo.detach()
            self.next_attack=frame+1
            self.log("skill_mode_ended",frame)
        self.sp.advance(self.step,stopped=self.sp_locked(frame))
        if self.stunned(self.uid,frame):
            return
        if frame<self.next_attack or self.mode is not None and frame<=self.mode:
            return
        rows=self.pool(frame,self.cells)
        if not rows:
            self.next_attack=frame+3
        elif self.mode is not None and self.salvo:
            self.salvo.start(frame,rows)
        elif self.mode is not None:
            self.volley+=1
            emission=frame+self.ticks(self.pre)
            self.emissions[emission]=self.volley
            self.next_attack=frame+self.repeat
            self.log("tornado_attack",frame,volley=self.volley,parallel_ability_frame=emission-1)
        else:
            target=self.world.select(rows,frame)
            self.release_attack(frame,target,self.ordinary,attack_interval(self.panel["baseAttackTime"],self.panel["attackSpeed"]))
            self.log("ordinary_attack_start",frame,target=target["id"])

    def strike(self,frame,row,shot,scale,effect):
        key=row["id"]
        state=self.states[key]
        live=self.generation==shot["generation"]
        talent=self.talent if live and effect["airborne_after"] else {}
        pen=_raw_f32(self.trait.get("magic_resist_penetrate_fixed",0)) if live else 0
        power=mul(mul(self.power if live else shot.get("power",self.power),scale),_raw_f32(talent.get("atk_scale",1)))
        if live and hasattr(self,"arena"):
            pen+=self.arena.penetration(self.uid)
        before=self.world.births[key]["frame"]>shot["release_frame"]
        vulnerable=_vulnerability(self.magic,key,self.trait,before_update=before)[0] if live else ONE
        packet=state.receive_ordinary(frame,source=self.uid,damage_type="arts",attack_q32=power,
            mitigation_q32=_raw_f32(row["res"])+state.res_add,fixed_res_penetration_q32=pen,
            source_card=self.card if live else None,magic_fragility=vulnerable if live else None)
        if hasattr(self,"arena"):
            self.after_hit(frame,key,packet["damage_q32"])
        seconds=talent.get("silence",0)*self.resistance(key,frame) if not row["silence_immune"] else 0
        expiry=None
        if seconds and state.hp>HP_EPSILON:
            expiry=state.silence.attach(self.tables,frame,seconds,receiver_born=self.world.births[key]["frame"],
                                 projectile_born=shot["release_frame"],receiver_first_on_tie=True)
        return dict(attack_q32=power,damage_q32=packet["damage_q32"],hp_after_q32=state.hp,silence_seconds=seconds,
                    silence_expiry_receiver_tick=expiry,source_alive=live)

    def levitate(self,frame,row,shot,seconds,scale):
        key=row["id"]
        mass=self.mass.weight(row) if self.mass else row["mass_level"]
        raw=self.world.stats[key].get("airborne",False)
        effect=ordinary_levitate(seconds,dict(raw_airborne=raw,mass_level=mass,
            levitate_immune=row["levitate_immune"],levitate_sequence=int(self.lift_field.lifted(key,frame))))
        result=self.strike(frame,row,shot,scale,effect)
        if effect["levitate_applied"] and self.alive(key):
            self.lift_field.apply(frame,key,shot["release_frame"],effect["initial_levitate_lifetime_q32"])
        return dict(**result,**effect,effective_mass=mass)

    def impact(self,frame,row,shot):
        key=row["id"]
        if "round" in shot:
            before=self.rng.draws
            seconds=self.bb["attack@levitate"] if self.rng.dice(self.bb["attack@prob"]) else 0
            result=self.levitate(frame,row,shot,seconds,_raw_f32(self.bb["attack@atk_scale"]))
            self.log("impact",frame,target=key,round=shot["round"],release_frame=shot["release_frame"],
                draws=[before,self.rng.draws],skill_attack=True,requested_levitate_seconds=seconds,
                position=[row["row"],row["col"],row.get("height_offset",0)],
                skill_scale=self.bb["attack@atk_scale"],talent_applies=result["airborne_after"] and result["source_alive"],
                silence_accepted=bool(result["silence_seconds"]),**result)
            return
        airborne=row.get("airborne",False) or key in self.lifts and frame<self.lifts[key].expires
        result=self.strike(frame,row,shot,ONE,dict(airborne_after=airborne))
        if self.generation==shot["generation"] and self.mode is None and row["level"] in ("ELITE","BOSS"):
            self.sp.points=min(self.sp.maximum,self.sp.points+int(self.trait.get("sp",0)))
        self.log("ordinary_hit",frame,target=key,airborne=airborne,release_frame=shot["release_frame"],**result)

    def after_frame(self,frame):
        for shot in sorted(self.tornadoes,key=lambda s:s["born"]):
            if frame<=shot["born"]:
                continue
            self.bolts(frame,before_birth=shot["born"])
            shot["age"]+=self.step
            if shot["age"]>=_raw_f32(self.life["_lifeTime"]):
                self.tornadoes.remove(shot)
                self.log("tornado_lifetime",frame,volley=shot["volley"],mount=shot["mount"])
                continue
            pos=shot["pos"]
            rows=[r for r in self.world.snapshot(frame,projectile_born=shot["release_frame"])
                  if self.alive(r["id"]) and r["id"] not in getattr(self.world,"sleeping",()) and circle_in_range(r["row"],r["col"],self.radii[r["id"]],[pos],box_query=True)]
            if rows:
                ticks={r["id"]:object_position_frame(self.world.births[r["id"]],frame,self.world.positions,self.world.active,r["id"],
                           observer_born=shot["release_frame"],observer_phase="COROUTINES",same_phase_rule=self.world.enemy_before_projectile)
                       for r in rows}
                ranked=self.world.priority(set(ticks),frame,frame_by_target=ticks) if len(rows)>1 else None
                row=next(r for r in rows if r["id"]==ranked["target"]) if ranked else self.world.select(rows,frame)
                key=row["id"]
                scale=tornado_scale(self.curve,shot["age"],_raw_f32(self.life["_lifeTime"]),self.bb)
                prior_hp=self.states[key].hp
                result=self.levitate(frame,row,shot,self.bb["attack@levitate"],scale)
                self.log("tornado_hit",frame,target=key,volley=shot["volley"],mount=shot["mount"],age_q32=shot["age"],
                    emission_frame=shot["release_frame"],born_frame=shot["born"],skill_scale_q32=scale,
                    position=[row["row"],row["col"]],hp_lost_q32=prior_hp-self.states[key].hp,
                    projected_damage_q32=[result["damage_q32"]]*2,**result)
                self.tornadoes.remove(shot)
            else:
                speed=single(self.mover["_speed"]*self.dt)
                shot["pos"]=tuple(single(round(single(v+single(d*speed))*10000)/10000) for v,d in zip(pos,shot["direction"]))
        self.bolts(frame)
        if self.mass:
            self.mass.contacts(frame)
        if self.magic:
            self.magic.contacts(frame)
            self.refresh_fragility()
        if self.salvo:
            self.salvo.release(frame)
        if frame in self.emissions:
            volley=self.emissions.pop(frame)
            dr,dc=self.heading
            for mount,off in self.mounts:
                delay=single(self.rng.value()*self.life["_randomDelayToBorn"])
                born=frame+(self.ticks(delay) if delay>single(1e-5) else 0)
                pos=(self.placement["row"]-dc*off,self.placement["col"]+dr*off)
                self.tornadoes.append(dict(release_frame=frame,born=born,mount=mount,pos=pos,direction=self.heading,age=0,
                                           volley=volley,generation=self.generation,power=self.power))
                self.log("tornado_emit",frame,volley=volley,mount=mount,born_frame=born,first_fixed_update=born+1,
                         birth_delay_seconds=delay,position=list(pos),direction=self.heading)
        self.cleanse(frame,"after_objects")
        for probe in self.probes.get(frame,()):
            key=probe["target"]
            gates=self.states[key].silence.gates(frame,ignore_silence=probe.get("ignore_silence",False),
                                                  silenceable_buff=probe.get("silenceable_buff",True))
            self.log("silence_check",frame,target=key,**gates)
