"""Shared timed LEVITATE effects, owned by living receivers, not the caster."""

from .fixed import mul
from .levitate import WalkingLevitate
from .volley_damage import _raw_f32


class LevitationField:
    def __init__(self, battle, uid):
        self.b = battle
        self.uid = uid
        self.active = {}
        self.sources = {}

    def apply(self, frame, key, release, duration, *, source=None):
        b = self.b
        adjusted = mul(duration, _raw_f32(b.resistance(key, frame)))
        if adjusted <= 0:
            return
        anchor = frame - int(b.world.births[key]["frame"] > release)
        lift = self.active.get(key)
        if lift is None:
            lift = self.active[key] = WalkingLevitate(anchor)
        else:
            anchor = lift.frame
        lift.apply(anchor, adjusted, b.step)
        self.sources[key] = source or self.uid
        if anchor < frame:
            lift.advance(frame)
        self._height(key, lift, frame)
        b.states[key].airborne = True
        b.control(key, frame)
        if b.world.incoming and key in b.world.incoming.enemies:
            b.world.incoming.stun(key, lift.expires)

    def _height(self, key, lift, start):
        # The continuous cursor has already stopped walking. Only remap height,
        # never subtract paused ticks a second time on another operator's read.
        samples = {f: (f, z) for f, (_, z) in lift.samples.items()}
        self.b.world.levitations[key] = (start, lift.expires, samples)

    def advance(self, frame):
        b = self.b
        for key, lift in tuple(self.active.items()):
            start = b.world.levitations[key][0]
            lift.advance(frame)
            self._height(key, lift, start)
            if frame == lift.expires:
                b.states[key].airborne = b.world.stats[key].get("airborne", False)
                b.log("landed", frame, target=key, operator_id=self.sources[key])
            if frame > lift.expires and not lift.height:
                del self.active[key]
                del self.sources[key]
                del b.world.levitations[key]

    def lifted(self, key, frame):
        return key in self.active and frame < self.active[key].expires

    def paused(self, key, frame):
        return key in self.active and frame <= self.active[key].expires + 1
