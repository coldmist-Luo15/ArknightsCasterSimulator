"""炎狱炎熔 S1 和术师阿米娅 S3 共用普通关卡的敌人、部署和攻击时钟。"""
from math import ceil, hypot

from .animated_attack_clock import attack_animation, attack_interval, timing_from_release
from .attack_range import range_cells
from .baked_mount import single
from .caster_equipment_traits import _trait_values
from .caster_first_spell import _selected_clip
from .caster_modules import splash_range_module
from .caster_ranges import skill_range_cells
from .elemental_casters import _board
from .elemental_projectiles import stationary_cast_mounts
from .fixed import ONE, mul
from .iris_haze_stage import Caster, component
from .purgatory_sp import credit_sp
from .volley_damage import _raw_f32


class Purgatory(Caster):
    def __init__(self, battle, card):
        super().__init__(battle, card)
        char = self.ev["character"]
        self.basic = component(char, "Modes/Default/Body/Attack", "MeleeAttack")
        self.skill = component(char, "Modes/S1/Body/Attack", "RangedAttack")
        projectile = self.ev["projectiles"][self.skill["_projectileKey"]]["base"]
        self.radius = next(c["fields"]["m_Radius"] for c in projectile["components"] if c["script"] == "CircleCollider2D")
        self.basic_radius = component(char, "Modes/Default/Body/Attack/Selector", "CircleCollider2D")["m_Radius"]

    def deploy(self, frame, place):
        super().deploy(frame, place)
        b = self.b
        module = splash_range_module(b.tables, self.card)
        if module:
            grid = b.tables.read("excel/range_table.json")[module["range_id"]]
            self.cells = range_cells(grid, place, b.scene["rows"], b.scene["cols"])
        self.ordinary_cells = self.cells
        self.skill_cells = skill_range_cells(b.tables, self.card, dict(placement=place, rows=b.scene["rows"],
                                                                       cols=b.scene["cols"]))["cells"]
        self.base_power = self.power = _raw_f32(self.panel["atk"])
        self.active = False
        period = attack_interval(self.panel["baseAttackTime"], self.panel["attackSpeed"])
        self.timings = {active:attack_animation(b.tables, self.ev, self.view, action["_animKey"], period, b.step,
                                                action["_maxAnimScale"])
                        for active, action in ((False,self.basic),(True,self.skill))}

    def button(self, frame, action):
        if self.cast(frame, action) and self.spell == frame:
            self.change_mode(frame, True)

    def change_mode(self, frame, active):
        self.active = active
        self.cells = self.skill_cells if active else self.ordinary_cells
        self.power = mul(self.base_power, ONE+_raw_f32(self.bb["atk"])) if active else self.base_power
        self.log(frame, "purgatory_skill_start" if active else "purgatory_skill_end", attack_q32=self.power)

    def tick(self, frame):
        if frame == self.spell and not self.active:
            self.change_mode(frame, True)
        elif frame == self.end and self.active:
            self.change_mode(frame, False)
        if frame < self.search:
            return
        rows = self.targets(frame)
        if not rows:
            self.search = frame+3
            return
        keys = self.b.world.wave.attack_order(list(rows), frame, observer_born=self.generation)
        keys = keys[:int(self.bb["attack@max_target"]) if self.active else 1]
        self.aim(rows[keys[0]])
        timing, clock = self.timings[self.active]
        release = frame+timing.hit_delay
        self.attack_end = frame+timing.end_delay
        self.search = frame+timing.repeat_frames(self.b.step)
        # Lock all selections at once. Each surviving centre runs its own area hit.
        self.shot(frame, release, rows[keys[0]], self.skill["_projectileKey"] if self.active else None,
                  clock, "purgatory_s1" if self.active else "purgatory_basic")
        self.b.pending[-1]["targets"] = keys
        self.log(frame, "attack_start", targets=keys, release_frame=release, skill_active=self.active)

    def release(self, frame, shot):
        b = self.b
        skill = shot["packet"] == "purgatory_s1"
        radius = self.radius if skill else self.basic_radius
        centers = []
        for key in shot["targets"]:
            row = b.world.by_id(key, frame, observer_born=shot["generation"]) if b.alive(key) else None
            if row:
                centers.append((key,row["row"],row["col"]))
        for key, r, c in centers:
            if skill:
                self.log(frame, "projectile_release", projectile=shot["projectile"], target=key, packet=shot["packet"])
            for target, pos in b.world.positions[frame].items():
                if target not in b.world.active[frame] or not b.alive(target) or target in b.world.sleeping:
                    continue
                if b.world.wave.flags.at(target, frame).intersection(("INVINCIBLE","TARGET_FREE","DISAPPEARED","TOWER_TARGET_FREE")):
                    continue
                if (pos[0]-r)**2+(pos[1]-c)**2 <= (radius+b.radii[target])**2:
                    b.magic(frame, self.uid, target, self.power, "purgatory_splash", center=key, packet=shot["packet"])


class Amiya(Caster):
    def __init__(self, battle, card):
        super().__init__(battle, card)
        char = self.ev["character"]
        self.basic = component(char, "Modes/Default/Body/Attack", "MultiRangedAttack")
        self.skill = component(char, "Modes/S3/Body/Attack", "RangedAttack")
        self.normal_anim = component(char, "Modes/Default/Body/Attack", "ThreePartOneshotAnimation")
        self.skill_anim = component(self.ev["skill"], "", "ThreePartChannelingAnimation")["_default"]
        proj = self.ev["projectiles"][self.basic["_projectileKey"]]["base"]
        self.motion = next(c["fields"] for c in proj["components"] if c["script"] == "AmiyaDefaultMovement")
        self.talent = _board(card, 0, "1")
        self.elite_sp = int(_trait_values(card).get("sp", 0))

    def deploy(self, frame, place):
        super().deploy(frame, place)
        self.active = False
        self.base_power = self.power = _raw_f32(self.panel["atk"])
        self.skill_cells = range_cells(self.card["skill_range"], place, self.b.scene["rows"], self.b.scene["cols"])
        period = attack_interval(self.panel["baseAttackTime"], self.panel["attackSpeed"])
        self.timings = {}
        for active, attack, action in ((False, self.basic, self.normal_anim["_oneshotAnim"]),
                                       (True, self.skill, self.skill_anim["loopAnim"])):
            delay = min(period/ONE, attack["_preDelay"])
            hit = self.b.ticks(delay)-1
            timing = timing_from_release(period, self.b.step, hit, period/ONE)
            clip, _ = _selected_clip(self.b.tables, self.ev, action, self.view)
            self.timings[active] = timing, dict(action=action, first_key_seconds=delay % clip["duration"], playback_speed=1)

    def button(self, frame, action):
        if self.cast(frame, action) and self.spell == frame:
            self.activate(frame)

    def activate(self, frame):
        self.active = True
        self.cells = self.skill_cells
        self.power = mul(self.base_power, ONE+_raw_f32(self.bb["atk"]))
        maximum = mul(_raw_f32(self.panel["maxHp"]), ONE+_raw_f32(self.bb["max_hp"]))
        hp = self.change_max_hp(maximum)
        self.b.cancel_pending(self.uid)
        self.search = frame+1
        self.attack_end = -1
        self.log(frame, "amiya_chimera_start", max_hp_q32=maximum, source_hp_q32=hp, attack_q32=self.power)

    def tick(self, frame):
        b = self.b
        if frame == self.spell and not self.active:
            self.activate(frame)
        if self.active and frame == self.end:
            field = b.orders.field
            previous = field.dp
            b.player_action(frame, dict(kind="withdraw", operator_id=self.uid))
            self.log(frame, "amiya_forced_withdraw", refunded_dp=field.dp-previous, redeploy_frame=field.available_after[self.uid])
            return
        if frame < self.search:
            return
        rows = self.targets(frame)
        if not rows:
            self.search = frame+3
            return
        key = b.world.wave.attack_order(list(rows), frame, observer_born=self.generation)[0]
        self.aim(rows[key])
        attack = self.skill if self.active else self.basic
        timing, clock = self.timings[self.active]
        release = frame+timing.hit_delay
        self.attack_end = frame+timing.end_delay
        self.search = frame+timing.repeat_frames(b.step)
        self.shot(frame, release, rows[key], attack["_projectileKey"], clock, "chimera" if self.active else "amiya_basic")
        self.log(frame, "attack_start", target=key, release_frame=release, skill_active=self.active)

    def launch_normal(self, frame, shot, row):
        b = self.b
        origin, _ = stationary_cast_mounts(b.tables, self.uid, shot["clock"], shot["placement"], row, shot["view"],
                                         caster_face_sign=shot["sign"])
        # All three projectiles draw their direction. Only the first carries damage and talent callbacks.
        for index in range(1+self.basic["_additionalTimes"]):
            x, y = (single(2*b.rng.value()-1) for _ in range(2))
            if index == 0:
                distance = self.motion["_startDistance"]/max(hypot(x,y), 1e-10)
                shot["position"] = origin[0]+x*distance, origin[1]+y*distance, origin[2]
        life = b.tables.flight_model(shot["projectile"])["lifetime"]
        shot.update(motion="AmiyaDefaultMovement", trace_frame=frame+ceil(self.motion["_startDuration"]/b.dt),
                    remaining=self.motion["_time"], expiry=frame+b.ticks(life))
        b.flights.append(shot)
        self.log(frame, "projectile_release", target=row["id"], projectile=shot["projectile"], packet=shot["packet"])

    def hit(self, frame, key, shot):
        b = self.b
        live = self.generation == shot["generation"]
        blocked = frame < self.recover
        def grant(amount, reason):
            self.log(frame, "amiya_sp", target=key, reason=reason, requested=amount, **credit_sp(self.sp, amount, blocked))
        if live and self.elite_sp and b.world.stats[key]["level"] in ("ELITE","BOSS"):
            grant(self.elite_sp, "elite_module")
        damage_type = "true" if shot["packet"] == "chimera" else "arts"
        hit = b.magic(frame, self.uid, key, self.power if live else shot["power"], "projectile_hit",
                      damage_type=damage_type, packet=shot["packet"])
        if live and hit and hit["damage_q32"] > 0:
            reason = "kill" if not b.alive(key) else "atk"
            grant(int(self.talent[f"amiya_t_1[{reason}].sp"]), reason)
