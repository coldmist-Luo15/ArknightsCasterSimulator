"""夜烟 S2 复用普通关卡攻击与切态时钟，在弧光的同一组活体上施加减抗。"""
from dataclasses import dataclass

from .baked_mount import single
from .elemental_projectiles import stationary_cast_mounts
from .fixed import ONE, mul
from .iris_haze_stage import Haze
from .mostima_aura import set_period
from .mystic_timing import fixed_wait_frames
from .recal_logos import LogosElements
from .skill_recovery import _divide
from .trace_motion import ordinary_trace_step
from .volley_damage import _raw_f32


@dataclass
class HazeBolt:
    target: object
    position: tuple
    offset: tuple
    speed: float
    expires: int
    released_attack: int


class ArclightHaze(Haze):
    def __init__(self, battle, actor):
        super().__init__(battle, actor.card)
        self.actor = actor
        self.maximum = actor.hp
        self.pending = None
        self.bolts = []
        self.mount_notes = set()
        tile = battle.tiles[actor.row, actor.col]
        place = dict(actor.place, tile_z=tile["position"]["z"]-tile["locate_height_offset"])
        self.begin_deployment(battle.frame, place, battle.rows, battle.cols)
        if battle.logos is None:
            battle.logos = LogosElements(battle)

    def log(self, frame, kind, **fields):
        self.b.log(kind, operator_id=self.uid, **fields)

    def change_max_hp(self, maximum):
        self.actor.hp = _divide(mul(self.actor.hp, maximum), self.maximum)
        self.maximum = maximum
        return self.actor.hp

    def speed(self):
        return self.b.attack_speed(self.actor, self.bb["attack_speed"] if self.active else 0)

    def attack_power(self):
        return self.b.attack(self.actor, self.bb["atk"] if self.active else 0)

    def attack_target(self, frame):
        rows = self.b.targets(self.actor, self.cells)
        if rows:
            target = rows[0]
            return dict(id=target.id, row=target.row, col=target.col)

    def shot(self, frame, release, row, projectile, clock, packet):
        self.pending = release, self.b.live[row["id"]], projectile, clock, self.view, self.sign

    def coroutines(self):
        if self.pending is None or self.pending[0] != self.b.frame:
            return
        frame, target, projectile, clock, facing, sign = self.pending
        self.pending = None
        if not target.alive or target.cursor.hidden:
            return

        def note(rule):
            key = target.id, rule
            if key not in self.mount_notes:
                self.mount_notes.add(key)
                self.b.log("rule_applied", rule=rule, operator_id=self.uid, target=target.id)

        row = dict(prefab=target.prefab, row=target.row, col=target.col, tile_z=0,
                   airborne=target.airborne, receiver_mount_rule=note)
        origin, dest = stationary_cast_mounts(self.b.tables, self.uid, clock, self.place, row,
                                               facing, caster_face_sign=sign)
        model = self.b.tables.flight_model(projectile)
        if model["movement"] != "AdvancedMovement":
            raise ValueError("夜烟 V079 追踪弹运动类型已改变")
        duration = fixed_wait_frames(single(single(model["lifetime"])/self.b.dt))
        self.bolts.append(HazeBolt(target, origin, (dest[0]-target.col, dest[1]-target.row, dest[2]),
                                   model["speed"], frame+duration, self.attack_power()))
        self.log(frame, "projectile_release", target=target.id, projectile=projectile)

    def objects(self):
        frame = self.b.frame
        if self.actor.alive:
            stopped = frame < self.recover
            set_period(self.sp, _divide(ONE, _raw_f32(self.b.sp_rate(self.actor))), stopped=stopped)
            self.sp.advance(self.gauge.step, stopped=stopped)
            self.tick(frame)

        flying = []
        for bolt in self.bolts:
            target = bolt.target
            if not target.alive or target.cursor.hidden:
                continue
            dx, dy, z = bolt.offset
            move = ordinary_trace_step(bolt.position, (target.col+dx, target.row+dy, z),
                                      effective_dt=self.b.dt, round_position=True, speed=bolt.speed)
            if not move.reached and frame < bolt.expires:
                bolt.position = move.position
                flying.append(bolt)
                continue
            live = self.actor.alive
            if live and not target.hp_locked:
                self.apply_mark(frame, target.id, self.b.logos.receiver(target))
            self.b.arts(self.actor, target, self.attack_power() if live else bolt.released_attack,
                        pen_raw=self.penetration if live else 0, kind="haze_hit")
        self.bolts = flying

    def press(self):
        cast = self.button(self.b.frame, {})
        if cast and cast["cast_frame"] is not None:
            self.b.skill_started(self.actor, cast["cast_frame"])
            self.log(self.b.frame, "skill_pressed", skill=2, mode_frame=self.spell, end_frame=self.end)
        elif self.b.frame < self.end:
            self.log(self.b.frame, "skill_rejected", reason="skill_active")

    def close(self):
        self.pending = None
