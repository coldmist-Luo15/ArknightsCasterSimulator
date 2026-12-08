"""滞空焦点普攻、机械冲撞、十字射线与载具死亡交接。"""
from math import hypot

from .arclight_battle import BOOTH, CROSS, POLICE, RUSH
from .arclight_fields import cardinal
from .arclight_scene import STAR
from .baked_mount import single
from .caster_prefabs import _prefab
from .lin_incoming import _ranged_attack
from .mystic_cycle import baked_key_sample
from .mystic_timing import fixed_wait_frames
from .recal_enemy_attacks import EnemyAttacks, _control, _spine_duration
from .volley_damage import _raw_f32


def overlaps_box(dr, dc, half_rows, half_cols, radius):
    return hypot(max(0,abs(dr)-half_rows),max(0,abs(dc)-half_cols))<=radius


class ArclightHostiles(EnemyAttacks):
    passive={STAR,CROSS}

    def __init__(self,battle):
        super().__init__(battle)
        self.beams=[]
        self.inside=set()
        self.rushing=set()

    def _body(self,actor):
        if hasattr(actor.handler,"body"):
            return actor.handler.body
        return super()._body(actor)

    def profile(self,e):
        b=self.b
        parts=_prefab(b.tables,"enemies",e.prefab)
        interval=e.attr("baseAttackTime")*100/e.attr("attackSpeed",100)
        ranged=e.unit["applyWay"]["m_value"]=="RANGED"
        kind="RangedAttack" if ranged else "MeleeAttack"
        path="Default/Body/Attack" if e.key=="enemy_1250_lyengs_2" else "Modes/Default/Body/"+("Attack" if ranged else "Combat")
        attack,=(c["fields"] for c in parts["components"] if c["script"]==kind and c["path"]==path)
        profile=dict(kind="spell" if ranged else "melee",limit=1,interval=interval,damage_type=attack["_damageType"],
                     radius=e.unit["rangeRadius"]["m_value"] if ranged else 0,select_at_spell=attack["_selectTargetTiming"]==1)
        if ranged:
            profile.update(_ranged_attack(b.tables,e.unit,e.prefab,attack_path=path))
            profile["height"],=(c["fields"]["_height"] for c in parts["components"] if c["path"]=="" and "_height" in c["fields"])
        else:
            anim,=(c["fields"] for c in parts["components"] if c["script"]=="SingleSpineAnimator")
            clip=next(r for r in anim["_animations"] if r["animKey"]==attack["_animKey"])
            duration=_spine_duration(b.tables,parts,e.prefab,clip,art="13")
            bake=b.tables.read("bakemuzzledata/enemy/"+e.prefab+".json")["bakedAnimDatas"]["Default"]["bakedEvents"][clip["animName"]]
            event=bake["eventTime"][bake["events"].index("OnAttack")]
            speed=max(clip["speed"],duration/interval)
            profile.update(wait=baked_key_sample(event,speed,b.dt)[0],duration=fixed_wait_frames(duration/speed/b.dt))
        return profile

    def _emit(self,e,p,actors):
        super()._emit(e,p,actors)
        if p["kind"]=="melee" and e.key in ("enemy_1326_cbagen",POLICE) and not e.silence.gates(self.b.frame)["silenced"]:
            for a in actors:
                if a.alive:
                    self.b.block_effects[a.key]=(self.b.frame+round(e.board["ReduceBlockCnt.duration"]*30),e.id)
                    self.b.log("block_count_reduced",source=e.id,operator_id=a.uid,until=self.b.block_effects[a.key][0])
        if p["kind"]=="melee" and e.key==RUSH and e.id in self.rushing:
            for a in actors:
                if a.alive:
                    self.rush(e,a,melee=True)
            self.rushing.discard(e.id)

    def rush(self,e,a,melee=False):
        speed=e.attr("moveSpeed")*self.b.fields.movement_multiplier(e)
        speed*=1-e.slow_ratio if self.b.frame<e.slow_until else 1
        for aura in self.b.movement_auras.values():
            speed*=aura.move_multiplier(e)
        prefix="Combat." if melee else "Rush."
        packets=[("vehicle_impact",e.attr("atk")*e.board[prefix+"rush_damage"]),
                 ("vehicle_speed_hit",speed*e.board[prefix+"atk_scale"])]
        for kind,amount in reversed(packets) if melee else packets:
            if not a.alive or not self.b.hurt(e,a,_raw_f32(amount),"physical",kind):
                break

    def objects(self):
        b=self.b
        for star in b.fields.moved.values():
            b.fields.collide(star)
        b.fields.moved.clear()
        super().objects()
        overlapping=set()
        b.fields.forced_directions.clear()
        b.fields.tip_slow.clear()
        stars=[e for e in b.live.values() if e.key==STAR]
        for e in tuple(b.live.values()):
            if e.key==RUSH:
                if (b.frame-e.birth)%6==0:
                    if b.disarmed(e):
                        self.rushing.discard(e.id)
                    elif not b.blocker(e):
                        self.rushing.add(e.id)
                for a in tuple(b.ground_blockers.values()):
                    if hypot(e.row-a.row,e.col-a.col)<=.3+self._body(a)[0]:
                        key=e.id,a.key
                        overlapping.add(key)
                        if key not in self.inside and a.enemy_selectable(b.frame):
                            self.rush(e,a)
            if e.key!=CROSS or e.cursor.hidden or b.frame<e.attack_ready_from:
                continue
            for rock in stars:
                dr,dc=rock.row-e.row,rock.col-e.col
                if overlaps_box(abs(dr)-1.05,dc,.15,.15,rock.radius):
                    b.fields.tip_slow[rock.id]=.3
                if overlaps_box(dr,dc,1.,.15,rock.radius) or overlaps_box(dr,dc,.15,.75,rock.radius):
                    b.fields.forced_directions[rock.id]=cardinal(dr,dc)
            if b.disarmed(e) or _control(e,b.frame)[0]:
                continue
            if (b.frame-e.attack_ready_from)%30==0:
                for a in tuple(b.operators.values()):
                    if a.enemy_selectable(b.frame) and hypot(a.row-e.row,a.col-e.col)<=.7+self._body(a)[0]:
                        b.hurt(e,a,_raw_f32(e.attr("atk")*e.board["AttackTrigger.attack@CloseAttack"]),"arts","cross_close_hit")
                for dr,dc in ((1,0),(-1,0),(0,1),(0,-1)):
                    self.beams.append((b.frame,e,e.row,e.col,dr,dc))
        self.inside=overlapping
        pending=[]
        for born,e,r,c,dr,dc in self.beams:
            age=b.frame-born
            if age>6:
                continue
            # A 6 tiles/s straight projectile checks its swept circle against live receivers.
            start=max(0,age-1)*6*b.dt
            end=age*6*b.dt
            hits=[]
            for order,a in enumerate(b.operators.values()):
                if not a.enemy_selectable(b.frame):
                    continue
                along=(a.row-r)*dr+(a.col-c)*dc
                nearest=max(start,min(end,along))
                if hypot(a.row-r-dr*nearest,a.col-c-dc*nearest)<=.2+self._body(a)[0]:
                    hits.append((along,order,a))
            if hits:
                a=min(hits)[2]
                b.hurt(e,a,_raw_f32(e.attr("atk")*e.board["AttackTrigger.attack@FourDirAttack"]),"arts","cross_beam_hit")
            else:
                pending.append((born,e,r,c,dr,dc))
        self.beams=pending
        b.death_events()
