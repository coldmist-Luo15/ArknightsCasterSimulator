"""Nightmare's odometer follows the receiver from spawn, including caster absences."""

from .baked_mount import single
from .damage import HP_EPSILON
from .nightmare_route import _map_distance, rupture_packet
from .skill_recovery import RecoveryTimer
from .volley_damage import _raw_f32


class RuptureField:
    def __init__(self, battle, uid):
        self.b = battle
        self.uid = uid
        self.marks = {}
        self.distance = {
            k: (0.0, (b["route_start"]["row"], b["route_start"]["col"]))
            for k, b in battle.world.births.items()
        }
        self.external_marks = {}
        for hit in battle.request.get("rupture_applications", ()):
            self.external_marks.setdefault(hit["frame"], []).append(hit)

    def log(self, kind, frame, **data):
        self.b.log(kind, frame, operator_id=self.uid, **data)

    def speed(self, key):
        return self.marks.get(key, {}).get("speed", 0)

    def apply_mark(self, key, frame, source, value, duration, interval, speed):
        if key in self.marks:
            self.marks[key]["remaining"] = _raw_f32(duration)
            self.log(
                "rupture_refresh",
                frame,
                target=key,
                source=self.marks[key]["source"],
                damage_per_tile=self.marks[key]["value"],
            )
        else:
            self.marks[key] = dict(
                source=source,
                value=value,
                speed=speed,
                remaining=_raw_f32(duration),
                last=self.distance[key][0],
                pulse=RecoveryTimer(_raw_f32(interval)),
            )
            if speed:
                self.b.control(key, frame, speed)
            self.log(
                "rupture_apply",
                frame,
                target=key,
                source=source,
                damage_per_tile=value,
                total_move_distance=self.distance[key][0],
            )

    def tick_distance(self, frame):
        for key in sorted(self.b.world.active[frame], key=lambda k: self.b.world.births[k]["order"]):
            if not self.b.alive(key):
                continue
            total, last = self.distance[key]
            mark = self.marks.get(key)
            if mark:
                mark["remaining"] -= self.b.step
                finished = mark["remaining"] <= 0
                if mark["pulse"].advance(self.b.step) or finished:
                    delta, damage = rupture_packet(mark["last"], total, mark["value"])
                    mark["last"] = total
                    if damage and not self.b.invincible(key, frame):
                        state = self.b.states[key]
                        if key in self.b.receiver_buffs:
                            damage = self.b.receiver_buffs[key].damage(frame, mark["source"], "true", damage)
                        state.hp = max(0, state.hp - damage)
                        if state.hp <= HP_EPSILON:
                            state.hp = 0
                        if hasattr(self.b, "after_ally_damage"):
                            self.b.after_ally_damage(frame, key, damage)
                        self.log(
                            "rupture_damage",
                            frame,
                            target=key,
                            source=mark["source"],
                            damage_q32=damage,
                            hp_after_q32=state.hp,
                            distance_delta_q32=delta,
                            position=self.b.world.positions[frame][key],
                        )
                if finished:
                    del self.marks[key]
                    self.log("rupture_finish", frame, target=key)
            if (frame - self.b.world.births[key]["frame"]) % 5 == 0:
                current = self.b.world.positions[frame][key]
                self.distance[key] = single(total + _map_distance(current, last)), current
        for e in self.external_marks.get(frame, ()):
            key = e["target"]
            if self.b.alive(key) and key in self.b.world.active[frame]:
                self.apply_mark(
                    key,
                    frame,
                    e["source"],
                    e["damage_per_tile"],
                    e["duration"],
                    e.get("interval", 0.066),
                    e.get("move_speed", 0),
                )
