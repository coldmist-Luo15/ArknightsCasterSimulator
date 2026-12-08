"""Gravity controller, pressure plates, and the two non-objective rail obstacles."""
from math import floor, hypot

from .arclight_scene import GRAVITY, STAR
from .caster_prefabs import _prefab
from .enemy_motion import ROUTE_REACH_DISTANCE, advance_direct_move
from .enemy_speed import movement_cap, scaled_move_attribute
from .volley_damage import _raw_f32


def cell(row,col):
    return floor(row+.5),floor(col+.5)


def bb(rows):
    return {r["key"]:r["value"] if not r.get("valueStr") else r["valueStr"] for r in rows or ()}


def cardinal(dr,dc):
    # MapUtil.ParseDirection selects the first largest dot product in four-way enum order.
    return max((("UP",dr),("RIGHT",dc),("DOWN",-dr),("LEFT",-dc)),key=lambda p:p[1])[0]


class Gravity:
    def __init__(self,battle):
        self.b=battle
        scene=battle.scene
        preset,=scene.predefines
        self.direction=preset["direction"]
        self.plates={}
        self.rails=set()
        for r in range(battle.rows):
            for c in range(battle.cols):
                tile=scene.tile(r,c)
                if tile["tileKey"]=="tile_grvtybtn":
                    board=bb(tile["blackboard"])
                    self.plates[r,c]=(("UP","RIGHT","DOWN","LEFT")[int(board["source_direction"])],board["activate_block_cnt"])
                if tile["tileKey"] in ("tile_ristar_road","tile_ristar_road_forbidden"):
                    self.rails.add((r,c))
        self.plate_order=[]
        self.blocked=set()
        self.star_goals={}
        self.star_charges={}
        self.started={}
        self.facing={}
        self.speeds={}
        self.collisions={}
        self.forced_directions={}
        self.moved={}
        self.tip_slow={}
        self.mass_limit=next(
            c["fields"]["_activateMass"] for c in _prefab(battle.tables,"[uc]tiles","tile_grvtybtn")["components"] if c["script"]=="GravityButtonTile")
        unit=battle.tables.device_table("excel/character_table.json")[GRAVITY]
        skill=unit["skills"][preset["skillIndex"]]["skillId"]
        row=battle.tables.device_table("excel/skill_table.json")[skill]["levels"][preset["mainSkillLvl"]-1]
        self.board=bb(row["blackboard"])
        buffs={b["buffKey"]:b for c in _prefab(battle.tables,"[uc]skills",row["prefabId"])["components"] for b in c["fields"].get("_buffs",())}
        self.ally_interval=_raw_f32(buffs["gractrl_s_ally[equal]"]["triggerInterval"])
        self.step=_raw_f32(battle.dt)
        self.ally_status={}
        self.mass={rel:bb(buffs["gractrl_s_enemy["+rel+"]"]["blackboard"]) for rel in ("equal","opposite")}
        self.rock=bb(scene.enemies[STAR]["talentBlackboard"])
        self.changed=None

    def _relation(self,direction):
        if direction==self.direction:
            return "equal"
        if {direction,self.direction}=={"UP","DOWN"}:
            return "opposite"
        return None

    def attack_bonus(self,actor):
        state=self.ally_status.get(actor.key)
        if state and state[0]==actor.deployed_frame:
            return state[2]
        return self.observe_ally(actor)

    def observe_ally(self,actor):
        slot=(self.b.frame-actor.deployed_frame)*self.step//self.ally_interval
        previous=self.ally_status.get(actor.key)
        if previous and previous[:2]==(actor.deployed_frame,slot):
            return previous[2]
        rel=self._relation(actor.direction)
        bonus=self.board["gractrl_s_ally["+rel+"].attack_speed"] if rel else 0
        self.ally_status[actor.key]=(actor.deployed_frame,slot,bonus)
        if not previous or previous[0]!=actor.deployed_frame or previous[2]!=bonus:
            self.b.log("gravity_attack_speed",operator_id=actor.uid,direction=actor.direction,gravity=self.direction,bonus=bonus)
        return bonus

    def attack_speed_multiplier(self,actor):
        return 1.

    def damage_multiplier(self,actor,enemy,kind):
        return self.b.scene.recal.received.get(kind,1.)

    def movement_multiplier(self,enemy):
        speed=self.speeds.get(enemy.id,1.)
        if self.b.frame<getattr(enemy,"invisible_until",0):
            speed *= 1+enemy.board["Invisible.move_speed"]
        return speed

    def disarmed(self,enemy):
        return False

    def reflected_attack(self,target,kind):
        return 0

    def _obstacles(self):
        occupied={cell(e.row,e.col) for e in self.b.live.values() if e.key==STAR and e.id not in self.star_goals}
        if occupied!=self.blocked:
            nav=self.b.navigation
            for pos in self.blocked-occupied:
                nav.cost[pos]=1
            for pos in occupied:
                nav.cost.pop(pos,None)
            nav.maps.clear()
            self.blocked=occupied

    def physics(self):
        b=self.b
        enabled=set()
        for pos,(direction,need) in self.plates.items():
            for a in b.ground_blockers.values():
                if (a.row,a.col)==pos and b.active_block(a)>=need:
                    enabled.add(pos)
            if any(e.key!=STAR and not e.airborne and e.attr("massLevel")>=self.mass_limit
                   and cell(e.row,e.col)==pos for e in b.live.values()):
                enabled.add(pos)
        self.plate_order=[p for p in self.plate_order if p in enabled]
        self.plate_order.extend(sorted(enabled-set(self.plate_order)))
        if self.plate_order:
            direction=self.plates[self.plate_order[0]][0]
            if direction!=self.direction:
                self.direction=direction
                self.changed=b.frame
                b.log("gravity_changed",direction=direction,tile=self.plate_order[0])
        for actor in b.operators.values():
            self.observe_ally(actor)
        for e in b.live.values():
            if e.key==STAR:
                continue
            dr,dc=e.row-e.previous[0],e.col-e.previous[1]
            if dr or dc:
                self.facing[e.id]=("UP" if dr>0 else "DOWN") if abs(dr)>abs(dc) else ("RIGHT" if dc>0 else "LEFT")
            if (b.frame-e.birth)%3==0:
                rel=self._relation(self.facing.get(e.id,"UP"))
                mass=min(4,max(0,int(e.attr("massLevel"))))
                self.speeds[e.id]=self.mass[rel]["mass"+str(mass)]*self.board["gractrl_s_enemy["+rel+"].move_speed"] if rel else 1.
        self._obstacles()

    def propel(self,star,direction):
        if direction not in ("UP","DOWN"):
            return
        r,c=cell(star.row,star.col)
        step=1 if direction=="UP" else -1
        while (r+step,c) in self.rails:
            r+=step
        dest=(r,c)
        if self.star_goals.get(star.id)==dest or hypot(star.row-r,star.col-c)<=ROUTE_REACH_DISTANCE:
            return
        self.star_goals[star.id]=dest
        self.star_charges[star.id]=0
        self.started[star.id]=self.b.frame
        self.b.log("debris_moving",target=star.id,destination=dest,direction=direction)

    def hit_star(self,actor,star):
        charges=self.star_charges.get(star.id,0)+1
        self.star_charges[star.id]=charges
        if charges>=self.rock["HitCounter.max_hit_count"] and actor.direction==self.direction:
            self.propel(star,actor.direction)

    def move_star(self,star):
        b=self.b
        star.previous=star.cursor.position
        if star.id in self.forced_directions:
            self.propel(star,self.forced_directions[star.id])
        elif (b.frame-star.birth)%3==0 and star.id not in self.tip_slow:
            self.propel(star,self.direction)
        goal=self.star_goals.get(star.id)
        if goal is None:
            return
        dr=goal[0]-star.row
        direction="UP" if dr>0 else "DOWN"
        rel=self._relation(direction)
        scale=self.board["gractrl_s_enemy["+rel+"].mass_ristar"]*self.board["gractrl_s_enemy["+rel+"].move_speed"]
        if star.id in self.forced_directions or star.id in self.tip_slow:
            scale=self.tip_slow.get(star.id,1.)
        if b.frame-self.started[star.id]<6:
            scale*=2
        if self.changed is not None and b.frame-self.changed<66:
            scale*=max(0.,1-1.28*(1-(b.frame-self.changed)/66))
        cap=movement_cap(scaled_move_attribute(star.attr("moveSpeed"),_raw_f32(scale)),star.cursor.route["level_move_multiplier"])
        move=advance_direct_move(star.cursor.position,star.cursor.velocity,goal,cap,star.cursor.steering,b.dt,True)
        if move:
            pos,vel=move
            reached=(goal[0]-pos[0])*dr<=0 or abs(pos[0]-goal[0])<=ROUTE_REACH_DISTANCE
            star.cursor.position,star.cursor.velocity=(goal,(0.,0.)) if reached else (pos,vel)
            if reached:
                del self.star_goals[star.id]
                b.log("debris_stopped",target=star.id,tile=goal)
        self.moved[star.id]=star

    def collide(self,star):
        b=self.b
        for e in tuple(b.live.values()):
            if e.key==STAR or e.airborne or hypot(e.row-star.row,e.col-star.col)>.6+e.radius:
                continue
            key=(star.id,e.id)
            if b.frame>=self.collisions.get(key,-1):
                self.collisions[key]=b.frame+60
                b.debris_collision(star,e)
        for actor in tuple(b.ground_blockers.values()):
            key=(star.id,actor.key)
            if hypot(actor.row-star.row,actor.col-star.col)<=.6+b.hostile._body(actor)[0] and b.frame>=self.collisions.get(key,-1):
                self.collisions[key]=b.frame+60
                b.hurt(star,actor,_raw_f32(self.rock["HitAlly.ally_damage"]*self.rock["HitAlly.damage_scale"]),"physical","debris_hit_ally")
