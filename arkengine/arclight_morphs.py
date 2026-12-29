"""莫菲丝 S3 与卡尔顿在弧光主图的共享受击、阻挡和投射物接口。"""
from math import hypot

from .animated_attack_clock import single_spine_melee_timing
from .attack_range import circle_in_range, range_cells
from .caster_model import _assets
from .damage import ordinary_arts_hit
from .fixed import ONE, mul
from .marcil_deploy import _birth
from .morphs_kaltons import Kaltons
from .morphs_stage import MorpheusBattle
from .mostima_aura import set_period
from .necras_servants import permits_summon, tile_of
from .recal_battle import Operator
from .skill_recovery import _divide, deploy_skill
from .volley_damage import _raw_f32


class ReceiverView:
    """既有追踪弹从同一个活体敌人表读取当前位置与命中挂点。"""
    def __init__(self,handler):
        self.handler=handler

    @property
    def present(self):
        return self.handler.actor.alive

    def by_id(self,key,frame,**unused):
        enemy=self.handler.arena.live.get(key)
        if not enemy or enemy.cursor.hidden:
            return None
        def note(rule):
            self.note_mount(key,frame,rule)
        return dict(id=key,row=enemy.row,col=enemy.col,airborne=enemy.airborne,prefab=enemy.prefab,
                    tile_z=0,receiver_mount_rule=note)

    receiver_at=by_id

    def note_mount(self,key,frame,rule):
        h=self.handler
        if (key,rule) not in h.notes:
            h.notes.add((key,rule))
            h.log("rule_applied",frame,target=key,rule=rule)


class KaltonReceiver:
    uses_deployment_slot=False

    def __init__(self,group,token):
        self.group=group
        self.token=token
        self.body=(group.radius,group.offset)

    def receive_packet(self,source,damage,damage_type):
        return self.group.damage(self.group.b.arena.frame,self.token["id"],source.id,damage)[1]


class SharedKaltons(Kaltons):
    def __init__(self,battle):
        self.load_model(battle)
        self.max_hp=mul(self.max_hp,_raw_f32(1+battle.arena.scene.recal.lowland_hp))
        self.prefab=battle.ev["tokens"][self.token_id]

    def spawn_tile(self,frame,preferred,outside):
        h=self.b
        arena=h.arena
        cells=h.owner_cells()
        occupied=arena.occupied() | {p for a in arena.operators.values() if hasattr(a.handler,"active_relay_cells")
                                      for p in a.handler.active_relay_cells()}
        def permitted(pos):
            return pos not in occupied and permits_summon(arena.scene.tile(*pos),self.options,pos in arena.forbidden)
        candidates=[p for p in sorted(cells) if permitted(p)]
        if preferred in arena.tiles and (outside or preferred in cells) and permitted(preferred):
            candidates.append(preferred)
        enemies=[e for e in arena.live.values() if not e.airborne and arena.targetable(h.actor,e)]
        anchors=[(e.row,e.col) for e in enemies if circle_in_range(e.row,e.col,e.radius,cells,box_query=True)]
        return self.choose_tile(candidates,preferred,[(e.row,e.col) for e in enemies],anchors)

    def spawn(self,frame,pos,reason,preferred,rule):
        h=self.b
        b=h.arena
        b.token_serial+=1
        serial=b.token_serial
        key=f"{self.token_id}#{serial}"
        place=dict(frame=frame,row=pos[0],col=pos[1],direction=h.actor.direction)
        t=dict(id=key,position=pos,placement=place,hp=self.max_hp,maximum=self.max_hp,
               order=serial,stacked=False,pending=None,radius=self.radius,
               next_attack=frame+(ONE+h.step-1)//h.step+1)
        self.live[key]=t
        self.at[pos]=key
        panel=dict(self.base,maxHp=self.max_hp/ONE,atk=self.atk/ONE)
        panel["def"]=self.defense/ONE
        panel["attackSpeed"]+=b.scene.recal.attack_speed_add
        card=dict(operator_id=self.token_id,panel_attributes=panel)
        actor=Operator(self.token_id,card,place,self.max_hp,0,key,handler=KaltonReceiver(self,t))
        b.operators[key]=b.ground_blockers[key]=actor
        h.log("kalton_spawn",frame,servant=key,position=pos,reason=reason,capacity=h.capacity(),
              preferred=preferred,tile_rule=rule,hp_q32=self.max_hp)

    def stack(self,frame,t,stacked):
        t["stacked"]=stacked
        b=self.b.arena
        b.operators[t["id"]].card["panel_attributes"]["blockCnt"]=int(self.base["blockCnt"]+stacked*self.b.talent1["block_cnt"])
        b.trim_blocks(t["id"])

    def health(self,t,hp):
        t["hp"]=self.b.arena.operators[t["id"]].hp=hp

    def remove(self,frame,t,reason,**unused):
        b=self.b.arena
        key=t["id"]
        del self.live[key],self.at[t["position"]]
        b.release_blocks(key)
        actor=b.operators.pop(key)
        actor.alive=False
        b.ground_blockers.pop(key)
        self.b.log("kalton_leave",frame,servant=key,position=t["position"],reason=reason,stacked=t["stacked"])

    def advance(self,frame):
        b=self.b.arena
        if self.queue and frame>=self.spawn_at:
            self.attempt(frame,self.queue.popleft())
            self.spawn_at=frame+self.delay
        for key,t in list(self.live.items()):
            a=b.operators[key]
            if t["pending"] and frame==t["pending"][0]:
                _,e=t["pending"]
                t["pending"]=None
                for _ in range(1+int(t["stacked"])):
                    if e.alive and not e.cursor.hidden:
                        self.b.hit(frame,e.id,key,self.atk,1,"kalton_hit",mark=True)
            if frame<t["next_attack"]:
                continue
            cells=range_cells(self.area,a.place,b.rows,b.cols)
            held={e for e,holder in b.block_assignments.items() if holder==key}
            targets=self.b.targets(frame,cells,held=held,ground_only=True,observer=a)
            targets.sort(key=lambda target:target not in held)
            if not targets:
                t["next_attack"]=frame+3
                continue
            stats=dict(self.base,attackSpeed=b.attack_speed(a))
            timing,_=single_spine_melee_timing(b.tables,self.token_id,self.prefab,stats)
            t["pending"]=frame+timing.hit_delay,b.live[targets[0]]
            t["next_attack"]=frame+timing.repeat_frames(self.b.step)


class ArclightMorpheus(MorpheusBattle):
    """复用 V080 的技能提交、攻击动画、弹道、命中范围、再生随机数与队列。"""
    def __init__(self,arena,actor):
        self.arena,self.actor,self.card=arena,actor,actor.card
        self.tables,self.dt,self.rng=arena.tables,arena.dt,arena.rng
        self.step=_raw_f32(self.dt)
        self.ev=_assets(self.tables,self.card)
        self.bb={r["key"]:r["value"] for r in self.ev["skill_blackboard"]}
        self.slot=3
        self.panel=self.card["panel_attributes"]
        self.configure_morpheus()
        self.world=ReceiverView(self)
        self.notes=set()
        self.placement=dict(actor.place,tile_z=actor.place["tile_z"]-arena.tiles[actor.row,actor.col]["locate_height_offset"])
        self.view="Back" if actor.direction=="UP" else "Front"
        self.sign=-1 if actor.direction=="LEFT" else 1
        self.generation=arena.frame
        self.scene=dict(rows=arena.rows,cols=arena.cols)
        self.cells=self.area("base_range")
        self.skill_cells=self.area("skill_range")
        self.next_attack=arena.frame+_birth(self.tables,self.card,self.ev,self.view)["born_exit_update"]+1
        self.gauge,_=deploy_skill(self.tables,self.card,arena.frame)
        self.sp=self.gauge.state
        self.resume_sp=arena.frame+1
        self.flights=[]
        self.morphs_flights=self.flights
        self.kaltons=SharedKaltons(self)

    def log(self,kind,frame,**data):
        data.setdefault("operator_id", self.uid)
        self.arena.log(kind,**data)

    def alive(self,key):
        return key in self.arena.live

    def invincible(self,key,frame):
        return self.arena.live[key].cursor.hidden or getattr(self.arena.live[key],"hp_locked",False)

    def owner_attack_speed(self):
        return self.arena.attack_speed(self.actor)

    def power(self):
        return self.arena.attack(self.actor,self.bb["atk"] if self.mode else 0)

    def blocks(self):
        return {e for e,h in self.arena.block_assignments.items() if h in self.kaltons.live}

    def outside_blockers(self,frame,targets):
        return {k:self.arena.block_assignments[k] for k in self.blocks().intersection(targets)
                if not self.in_range(self.arena.live[k])}

    def in_range(self,e):
        return circle_in_range(e.row,e.col,e.radius,self.owner_cells(),box_query=True)

    def targets(self,frame,cells,*,held=(),ground_only=False,observer=None,**unused):
        a=observer or self.actor
        enemies=[e for e in self.arena.live.values() if (not ground_only or not e.airborne)
                 and self.arena.targetable(a,e) and (e.id in held or circle_in_range(e.row,e.col,e.radius,cells,box_query=True))]
        return [e.id for e in sorted(enemies,key=lambda e:e.priority())]

    def nearby(self,frame,center,radius,*,contact):
        enemies=[e for e in self.arena.live.values() if not e.cursor.hidden
                 and hypot(e.row-center[0],e.col-center[1])<=radius+(e.radius if contact else 0)]
        return [e.id for e in sorted(enemies,key=lambda e:e.priority())]

    def death_of(self,e):
        if self.actor.alive and self.in_range(e):
            f=self.arena.frame
            pos=tile_of((e.row,e.col))
            self.log("morphs_death_listener",f,target=e.id,preferred=pos)
            self.kaltons.preferred.append((pos,False))
            if len(self.kaltons.live)>=self.capacity():
                self.kaltons.attempt(f,"enemy_defeated")
            else:
                self.kaltons.enqueue(f,"enemy_defeated")

    def hit(self,frame,key,source,power,scale,kind,*,mark=False,generation=None,**unused):
        e=self.arena.live.get(key)
        if not e or e.cursor.hidden:
            return
        own=self.actor.alive and (generation is None or generation==self.generation)
        a=self.actor if source==self.uid else self.arena.operators[source]
        attack=mul(power,_raw_f32(scale))
        pen=self.penetration.get(key,0) if own and a is self.actor else 0
        if own and a is self.actor and key in self.blocks():
            attack=mul(attack,_raw_f32(self.trait.get("atk_scale",1)))
        loss=self.arena.arts(a,e,attack,pen*_raw_f32(self.talent2.get("pen_per_stack",0)),kind=kind)
        if loss>0 and mark and own and self.talent2:
            cap=int(self.talent2["morphs_t_2[penetrate].max_stack_cnt"])
            self.penetration[key]=min(cap,self.penetration.get(key,0)+1)

    def hit_token(self,frame,uid,attack):
        t=self.kaltons.live.get(uid)
        if t:
            damage=ordinary_arts_hit(attack_raw=attack,resistance_raw=_raw_f32(self.kaltons.base["magicResistance"]),
                                     hp_raw=t["hp"]).damage_raw
            applied,hp=self.kaltons.damage(frame,uid,self.uid,damage)
            self.log("morphs_token_hit",frame,servant=uid,attack_q32=attack,damage_q32=applied,hp_q32=hp)

    def crash(self,frame,t):
        if not self.talent2:
            return
        a=self.arena
        cells=range_cells(self.kaltons.crash_area,t["placement"],a.rows,a.cols)
        targets=sorted(self.targets(frame,cells),key=lambda k:a.live[k].order)
        for key in self.rng.select_targets(targets,1):
            row,col=t["position"]
            tile=a.tiles[row,col]
            self.launch(frame,key,self.crash_key,(col,row,tile["position"]["z"]-tile["locate_height_offset"]),-1,servant=t["id"])
            self.log("kalton_crash",frame,servant=t["id"],target=key)

    def receive_packet(self,source,damage,damage_type):
        if self.mode==3 and self.kaltons.live:
            token=min(self.kaltons.live.values(),key=lambda t:(t["hp"],-t["order"]))
            transfer=mul(damage,_raw_f32(self.bb["damage_ghost_scale"]))
            self.kaltons.damage(self.arena.frame,token["id"],None,transfer)
            damage=mul(damage,ONE-_raw_f32(self.bb["damage_morphs_resistance"]))
            self.log("morphs_transfer",self.arena.frame,source=source.id,servant=token["id"],transfer_q32=transfer,retained_q32=damage)
        return max(0,self.actor.hp-damage)

    def press(self):
        f=self.arena.frame
        previous=self.cast
        self.button(f,{})
        if previous is None and self.cast:
            self.arena.skill_started(self.actor,self.cast["cast_frame"])

    def objects(self):
        if self.actor.alive:
            f=self.arena.frame
            if self.cast:
                self.update_cast(f)
            if self.cast is None and f>=self.resume_sp:
                set_period(self.sp,_divide(ONE,_raw_f32(self.arena.sp_rate(self.actor))),stopped=False)
                self.sp.advance(self.step)
            self.kaltons.advance(f)
            self.advance_dots(f)
            self.search_attack(f)

    def coroutines(self):
        if self.actor.alive or self.flights:
            self.after_frame(self.arena.frame)

    def close(self):
        self.cast=self.windup=None
        self.mode=0
        self.attack_clock.reset()
        self.dots.clear()
        self.penetration.clear()
        self.kaltons.queue.clear()
        for t in list(self.kaltons.live.values()):
            self.kaltons.remove(self.arena.frame,t,"host_left")
