"""Harmonie S1 restarts the attack FSM. Release uses the owner's current selector."""

from .animated_attack_clock import attack_interval_raw, timing_from_release
from .attack_range import circle_in_range
from .baked_mount import single
from .caster_first_spell import _selected_clip
from .damage import HP_EPSILON
from .fixed import ONE, mul
from .harmonie_battle import _assets
from .harmonie_water import WaterAttacks
from .mystic_timing import fixed_wait_frames
from .volley_damage import _raw_f32


class DanceAttacks(WaterAttacks):
    """Keep the attack group's storage and flights. Only S1 chooses at spell time."""

    def __init__(self, battle, frame, stored):
        b = battle
        super().__init__(
            b.tables,
            b.card,
            b.ev,
            b.placement,
            b.view,
            b.cells,
            frame,
            stored,
            b.charge_key,
            b.events,
            active=False,
        )
        data = _assets(b.tables, b.card, b.view)
        self.active = True
        self.mounts = data["mounts"]
        self.keys = data["keys"]
        self.start = frame
        self.channel = data["channel"]
        self.loops = data["clip"]["duration"]
        begin = _selected_clip(b.tables, b.ev, self.channel["beginAnim"], b.view)[0]["duration"]
        end = _selected_clip(b.tables, b.ev, self.channel["endAnim"], b.view)[0]["duration"]
        self.loop_frame = frame + fixed_wait_frames(begin / self.dt)
        self.end_frame = b.finish - fixed_wait_frames(end / self.dt)
        self.face_sign = -1 if self.place["direction"] == "LEFT" else 1
        self.scale = _raw_f32(b.bb["attack@atk_scale"])
        self.pre = fixed_wait_frames(data["pre_delay"] / self.dt)
        base = mul(_raw_f32(b.panel["baseAttackTime"]), _raw_f32(b.bb["base_attack_time"]))
        period = attack_interval_raw(base, _raw_f32(self.speed))
        self.cycle = timing_from_release(period, b.step, self.pre, period / ONE).repeat_frames(b.step)

    def pose(self, frame):
        if frame < self.loop_frame:
            return self.channel["beginAnim"], single((frame - self.start) * self.dt)
        if frame >= self.end_frame:
            return self.channel["endAnim"], single((frame - self.end_frame) * self.dt)
        return self.channel["loopAnim"], single((frame - self.loop_frame) * self.dt) % self.loops

    def advance(self, frame, enemies, hp, pick, damage, *, move_flights=True):
        if move_flights:
            self.move(frame, enemies, hp, damage)
        if frame not in (self.search, self.pending):
            return
        pool = [
            key
            for key, e in enemies.items()
            if hp[key] > HP_EPSILON
            and e.get("targetable", True)
            and circle_in_range(*e["position"], e["radius"], self.cells, box_query=True)
        ]
        if frame == self.search:
            if pool or self.stored < self.capacity:
                self.pending = frame + self.pre
                self.events.append(
                    dict(
                        kind="attack_start" if pool else "charge_start",
                        frame=frame,
                        mode="skill",
                        target=None,
                        select_frame=self.pending,
                    )
                )
                self.search = frame + self.cycle
                self.awake_until = self.search
            else:
                self.search += 3
        if frame == self.pending:
            self.pending = None
            if not pool:
                if self.stored < self.capacity:
                    self.stored += 1
                    self.events.append(dict(kind="stored", frame=frame, energy=self.stored))
                return
            key = pick(pool, frame)
            action, seconds = self.pose(frame)
            self.events.append(dict(kind="select_and_release", frame=frame, target=key, stored=self.stored))
            self.emit(frame, key, enemies, dict(action=action), sample=seconds, scale=self.scale)
