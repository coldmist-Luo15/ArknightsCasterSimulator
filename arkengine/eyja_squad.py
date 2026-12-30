"""让点燃和火山使用普通术师小队的敌方状态、战斗随机流及部署指令。"""

from copy import copy

from .eyja_aura import EYJA
from .eyja_live import EyjaAttacks
from .fixed import ONE, mul
from .volley_damage import _raw_f32


class _TeamAttacks(EyjaAttacks):
    def __init__(self, battle, card, log):
        self.battle = battle
        # enter 改写观察者的部署帧。坐标、出场序号、伤害接收器仍与主控共享。
        super().__init__(battle.tables, card, battle.scene, copy(battle.world), battle.rng, battle.states, log)

    def candidates(self, frame, cells, completed=False):
        return [
            e for e in super().candidates(frame, cells, completed) if e["id"] not in self.battle.world.sleeping
        ]

    def mark_ignition(self, frame, key):
        b = self.battle
        if not b.alive(key) or key in b.world.sleeping or b.invincible(key, frame):
            return
        duration = _raw_f32(self.ignition["duration"])
        delta = self.ignition["debuff_ratio"]
        self.states[key].apply_resistance_mark(
            frame, EYJA, ONE + _raw_f32(delta), duration, "eyja_res_restored"
        )
        b.log(
            "eyja_res_down",
            frame,
            source=EYJA,
            target=key,
            until=frame + (duration + self.step - 1) // self.step,
            res_delta=delta,
        )

    def impact(self, frame, key, kind, atk, scale=1):
        hit = self.battle.magic(frame, EYJA, key, mul(atk, _raw_f32(scale)), kind, penetration=self.pen)
        if hit is not None:
            self.hit_sp(frame, key, kind)


class SquadEyja:
    def __init__(self, battle, card):
        self.b = battle
        self.generation = None
        self.core = _TeamAttacks(battle, card, self)

    def append(self, event):
        self.b.events.append(dict(event, source=EYJA, operator_id=EYJA))
        if self.b.shared_board and event["kind"] in ("volcano_cast", "replacement"):
            self.b.shared_board.skill_started(self.b.shared_board.allies[EYJA], event["frame"])

    @property
    def sp(self):
        return self.core.gauge

    @property
    def recover(self):
        return self.core.recovery

    def deploy(self, frame, place):
        self.generation = frame
        self.core.enter(frame, place)

    def leave(self):
        self.generation = None
        self.core.leave()

    def button(self, frame, action):
        if self.core.slot == 2:
            self.append(dict(kind="skill_input_rejected", frame=frame, reason="auto_trigger"))
            return
        self.core.press(frame, action)

    def advance(self, frame):
        # 独立执行器已经处理充能、技力锁、前摇、弹道，以及离场后仍在飞行的弹丸。
        if self.generation is not None:
            self.core.tick(frame, stunned=self.b.stunned(EYJA,frame))
        elif self.core.shots:
            self.core.advance_shots(frame)
