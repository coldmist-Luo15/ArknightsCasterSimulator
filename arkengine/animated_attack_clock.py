"""V079 and V080 attack animation and ability cooldown on the shared fixed clock."""

from fractions import Fraction
from typing import NamedTuple

from .baked_mount import baked_position, mount_parents, single, transform_point
from .caster_first_spell import _selected_clip
from .fixed import ONE, mul
from .mystic_cycle import baked_key_sample
from .mystic_timing import fixed_wait_frames
from .skill_recovery import READY_EPSILON, _divide
from .volley_damage import _raw_f32


class _AttackCooldown:
    """PeriodicTimer remaining time and progress, in raw Q32.32 seconds."""

    def __init__(self, frame, period):
        self.frame = frame
        self.period = self.remaining = period

    def remaining_at(self, frame, step):
        return max(0, self.remaining - (frame - self.frame) * step)

    def change_period(self, frame, step, period):
        progress = ONE - _divide(self.remaining_at(frame, step), self.period)
        self.remaining = period - mul(max(0, min(ONE, progress)), period)
        self.frame = frame
        self.period = period


class AttackTiming(NamedTuple):
    hit_delay: int
    end_delay: int
    cast_duration: int
    cooldown_period: int

    def repeat_frames(self, step):
        """Stable-speed cadence for consecutive casts with an available target."""
        clock = AnimatedAttackClock(step)
        clock.start(0, self)
        if clock.finish_in_coroutines(self.end_delay):
            return self.end_delay
        return (self.cooldown_period - READY_EPSILON) // step + 2


def attack_interval(base, attack_speed):
    """BattleFormula.CalculateAttackInterval in raw Q32.32 seconds."""
    return attack_interval_raw(_raw_f32(base), _raw_f32(attack_speed))


def attack_interval_raw(base, speed):
    speed = max(10 * ONE, min(600 * ONE, speed))
    return _divide(base, _divide(speed, 100 * ONE))


def timing_from_release(period, step, hit_delay, duration_seconds):
    """Post-key wait and timer for an attack with HALF_FRAME reset."""
    duration = _raw_f32(duration_seconds)
    post = fixed_wait_frames(Fraction(max(0, duration - hit_delay * step), step))
    return AttackTiming(hit_delay, hit_delay + post, duration, period)


def projectile_timing(shot, period, step):
    return timing_from_release(period, step, shot["release_frame"] - shot["attack_frame"],
                               shot["clock"]["cached_duration_seconds"])


def baked_attack_timing(period, step, clip_seconds, key_seconds, max_scale):
    """BY_PERIOD timing using the bound clip, its OnAttack key and scale limit."""
    length = single(clip_seconds)
    scale = max(single(.1), single(single(period / ONE) / length))
    if max_scale >= 0:
        scale = min(scale, max_scale)
    playback = single(1 / scale)
    delay, _ = baked_key_sample(key_seconds, playback, single(step / ONE))
    return timing_from_release(period, step, delay, single(length * scale)), playback


def single_spine_melee_timing(tables, token_id, prefab, stats):
    """Default melee action and hit mount of a single-view summon."""
    period = attack_interval(stats["baseAttackTime"],stats["attackSpeed"])
    cache = ("single_spine_melee",token_id,period)
    if cache in tables._prefab_data:
        return tables._prefab_data[cache]
    parts = prefab["components"]
    attack, = (c["fields"] for c in parts if c["script"] == "MeleeAttack"
               and c["path"] == "Modes/Default/Body/Attack" and c["active"] and c["enabled"])
    action = attack["_animKey"]
    source = prefab["source"]
    root = tables.battle_bundle(source["member"])[0].container[source["container"]].deref()
    objects = root.assets_file.objects
    def read(ref):
        return objects[ref["m_PathID"]].read_typetree()
    skin, = (c["fields"] for c in parts if c["script"] == "SingleSpineAnimator")
    skeleton = read(read(skin["_skeleton"])["skeletonDataAsset"])
    clips = tables.spine_events(read(skeleton["skeletonJSON"])["m_Script"])["animations"]
    length, = (c["duration"] for c in clips if c["name"] == action)
    bake = tables.read(f"bakemuzzledata/character/{token_id}_default.json")["bakedAnimDatas"]["Default"]
    key, = bake["bakedEvents"][action]["eventTime"]
    dt = tables.fixed_timestep()
    timing,_ = baked_attack_timing(period,int(dt*ONE),length,key,attack["_maxAnimScale"])
    parents = mount_parents(objects,read(skin["_hitTransform"]),root.path_id)
    mount = transform_point(baked_position(bake["bakedMPDatas"]["Idle"]["1"],0,dt),parents)
    tables._prefab_data[cache] = timing, mount
    return timing, mount


def timed_attack(tables, evidence, facing, action, base_interval, attack_speed, step):
    """Profile for BY_PERIOD, maximum animation scale 1 and HALF_FRAME reset."""
    period = attack_interval(base_interval, attack_speed)
    timing, _ = attack_animation(tables, evidence, facing, action, period, step)
    return timing


def attack_animation(tables, evidence, facing, action, period, step, max_scale=1):
    clip, _ = _selected_clip(tables, evidence, action, facing)
    key, = (event["seconds"] for event in clip["events"] if event["name"] == "OnAttack")
    timing, playback = baked_attack_timing(period, step, clip["duration"], key, max_scale)
    return timing, dict(action=action, first_key_seconds=key, playback_speed=playback)


class AnimatedAttackClock:
    def __init__(self, step):
        self.step = step
        self.reset()

    def reset(self):
        self.cooldown = self.cast_end = self.cast_duration = None

    def start(self, frame, timing):
        self.cooldown = _AttackCooldown(frame, timing.cooldown_period)
        self.cast_end = frame + timing.end_delay
        self.cast_duration = timing.cast_duration
        return frame + timing.hit_delay

    def ready_in_objects(self, frame, period):
        if self.cooldown.period != period:
            self.cooldown.change_period(frame - 1, self.step, period)
        # Entity.OnTick reads readiness before Ability.OnTick deducts this frame.
        # The ability timer skips the frame on which the cast starts.
        return self.cast_end is None and self.cooldown.remaining_at(frame - 1, self.step) < READY_EPSILON

    def next_ready_frame(self, frame, period):
        """Project the next search from OBJECTS, keeping the current cast's locked end."""
        if self.cooldown.period != period:
            self.cooldown.change_period(frame - 1, self.step, period)
        remaining = self.cooldown.remaining_at(frame - 1, self.step)
        objects = frame + max(0, (remaining - READY_EPSILON) // self.step + 1)
        if self.cast_end is None or self.cast_end < frame:
            return objects
        if self._ready_at_end(self.cast_end):
            return self.cast_end
        return max(self.cast_end + 1, objects)

    def reschedule(self, frame, deadline, period):
        if (deadline is not None and frame<=deadline and self.cooldown is not None
                and self.cooldown.period != period):
            return self.next_ready_frame(frame,period)
        return deadline

    def _half_frame_reset(self, remaining):
        return (abs(self.cast_duration - self.cooldown.period) < READY_EPSILON
                and remaining < self.step // 2 - READY_EPSILON)

    def _ready_at_end(self, frame):
        remaining = self.cooldown.remaining_at(frame, self.step)
        return remaining < READY_EPSILON or self._half_frame_reset(remaining)

    def finish_in_coroutines(self, frame):
        if self.cast_end != frame:
            return False
        self.cast_end = None
        remaining = self.cooldown.remaining_at(frame, self.step)
        # EasyToStartAbility's HALF_FRAME reset is available at cast end only.
        if self._half_frame_reset(remaining):
            self.cooldown = None
            return True
        return remaining < READY_EPSILON


class RangedAttackClock(AnimatedAttackClock):
    """Keep the projectile's animation key and its attack timer on the same cast."""

    def __init__(self, tables, evidence, base_interval):
        super().__init__(int(tables.fixed_timestep() * ONE))
        self.tables = tables
        self.evidence = evidence
        self.base_interval = base_interval
        self._periods = {}
        self._animations = {}

    def period(self, attack_speed):
        if attack_speed not in self._periods:
            self._periods[attack_speed] = attack_interval(self.base_interval, attack_speed)
        return self._periods[attack_speed]

    def animation(self, facing, action, attack_speed):
        period = self.period(attack_speed)
        key = facing, action, period
        if key not in self._animations:
            self._animations[key] = attack_animation(self.tables, self.evidence, facing, action, period, self.step)
        return self._animations[key]

    def start_shot(self, frame, facing, action, attack_speed):
        timing, animation = self.animation(facing, action, attack_speed)
        return self.start(frame, timing), animation

    def ready(self, frame, attack_speed):
        return self.cooldown is not None and self.ready_in_objects(frame, self.period(attack_speed))
