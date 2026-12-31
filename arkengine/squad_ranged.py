"""Run a ranged specialist as an actor in the current battle, without creating a second world."""

from collections import defaultdict
from types import SimpleNamespace

from .carnelian_live import CarnelianBattle
from .caster_model import _assets
from .ceobe_live import CeobeBattle
from .harmonie_live import HarmonieBattle
from .hoolheyak_live import HoolheyakBattle
from .nightmare_live import NightmareBattle
from .passenger_live import PassengerBattle


class ActorWorld:
    """Owner-specific observation phase, with shared motion, flags, enemies and allies."""

    def __init__(self, owner):
        self.source = owner.arena.b.world
        self.owner = owner
        self.present = owner.actor.alive
        self.deployment_frame = owner.actor.deployed_frame if self.present else None

    def __getattr__(self, key):
        return getattr(object.__getattribute__(self, "source"), key)

    def by_id(self, key, frame, *, projectile_born=None, observer_born=None):
        return self.source.by_id(
            key,
            frame,
            projectile_born=projectile_born,
            observer_born=self.deployment_frame if observer_born is None else observer_born,
        )

    def snapshot(self, frame, *, projectile_born=None, observer_born=None):
        return self.source.snapshot(
            frame,
            projectile_born=projectile_born,
            observer_born=self.deployment_frame if observer_born is None else observer_born,
        )

    def select(self, rows, frame, *, frame_by_target=None):
        return self.source.select(
            rows, frame, frame_by_target=frame_by_target, observer_born=self.deployment_frame
        )

    @property
    def hp(self):
        u = self.owner.units.get(self.owner.uid)
        return u["hp"] if self.present and u else 0

    @hp.setter
    def hp(self, value):
        if self.owner.generation is not None and self.present:
            u = self.owner.units.get(self.owner.uid)
            if u and u["hp"] != value:
                u["hp"] = value
                if self.source.incoming and self.owner.uid in self.source.incoming.units:
                    self.source.incoming.units[self.owner.uid]["hp"] = value
                if self.owner.arena.b.uid == self.owner.uid:
                    self.source.hp = value


class ActorEvents:
    """Cast schedules can describe later frames. Publish each callback on its own tick."""

    def __init__(self, member):
        self.member = member
        self.scheduled = defaultdict(list)

    def append(self, event):
        m = self.member
        if event["kind"] == "deployed":
            return  # The team deployment ledger owns this event.
        frame = event["frame"]
        if frame > m.arena.frame:
            if m.closed:
                m.arena.late_events.setdefault(frame, []).append(dict(event, operator_id=m.uid))
            else:
                self.scheduled[frame].append(event)
            return
        row = dict(event)
        row.setdefault("operator_id", m.uid)
        m.arena.events.append(row)
        if row["kind"] == "cast_commit":
            m.arena.skill_started(m.actor, frame)

    def extend(self, events):
        for event in events:
            self.append(event)

    def flush(self, frame):
        self.extend(self.scheduled.pop(frame, ()))


class RangedMember:
    """Mixin for RangedOperatorBattle implementations with a per-card setup method."""

    external_recovery = True

    def __init__(self, arena, actor):
        self.bind(arena, actor)
        self.enter(actor.deployed_frame, actor.place)

    def bind(self, arena, actor):
        self.arena, self.actor = arena, actor
        b = arena.b
        self.tables, self.request = b.tables, b.request
        self.scene, self.stage, self.world = b.scene, b.stage, ActorWorld(self)
        self.orders, self.rng = b.orders, b.rng
        self.dt, self.step = b.dt, b.step
        self.states, self.radii = b.states, b.radii
        self.units, self.walks, self.blockers = b.units, b.walks, b.blockers
        self.melee_clocks, self.melee_profiles = b.melee_clocks, b.melee_profiles
        self.receiver_buffs = b.receiver_buffs
        self.card = actor.card
        self.first = actor.place if actor.alive else None
        self.slot = self.card["skill"]
        self.ev = _assets(b.tables, self.card)
        self.panel = self.card["panel_attributes"]
        self.bb = {x["key"]: x["value"] for x in self.card["skill_row"]["blackboard"]}
        self.pending = []
        self.flights = []
        self.generation = None
        self.closed = False
        self.events = ActorEvents(self)
        self.configure(self.tables, self.request)

    def enter(self, frame, place):
        self.closed = False
        self.first = place
        self.deploy(frame, place)
        self.gauge = SimpleNamespace(state=self.sp)

    @property
    def frame(self):
        return self.arena.frame

    @property
    def member_recovery(self):
        return self.frame + 1 if self.sp_locked(self.frame) else self.frame

    def pool(self, frame, cells, *, observer_born=None):
        return [
            r
            for r in super().pool(frame, cells, observer_born=observer_born)
            if r["id"] not in self.world.sleeping
        ]

    def control(self, key, frame, ratio=0):
        self.arena.b.control(key, frame, ratio)

    def objects(self):
        if self.closed:
            self.after_frame(self.frame)
            return
        self.events.flush(self.frame)
        self.tick(self.frame)

    def coroutines(self):
        if not self.closed:
            self.after_frame(self.frame)

    def press(self, phase="after_tick"):
        self.button(self.frame, dict(kind="skill", operator_id=self.uid, phase=phase))

    def close(self):
        if not self.closed:
            self.closed = True
            self.world.present = False
            self.events.scheduled.clear()
            self.clear_owner()

    def after_hit(self, frame, key, damage):
        if damage and hasattr(self.arena.b, "after_ally_damage"):
            self.arena.b.after_ally_damage(frame, key, damage)


class SquadCeobe(RangedMember, CeobeBattle):
    def configure(self, tables, request):
        self.binds = self.arena.binds
        super().configure(tables, request)


class SquadHoolheyak(RangedMember, HoolheyakBattle):
    def configure(self, tables, request):
        self.lift_field = self.arena.lift
        super().configure(tables, request)


class SquadNightmare(RangedMember, NightmareBattle):
    def configure(self, tables, request):
        self.rupture = self.arena.rupture
        super().configure(tables, request)


class SquadPassenger(RangedMember, PassengerBattle):
    def configure(self, tables, request):
        self.slows = self.arena.chain_slows
        super().configure(tables, request)

    @property
    def current_frame(self):
        return self.frame


class SquadHarmonie(RangedMember, HarmonieBattle):
    def configure(self, tables, request):
        self.motion = self.arena.harmonie_motion
        super().configure(tables, request)

    def objects(self):
        if self.closed:
            self.tick(self.frame)
        else:
            super().objects()

class SquadCarnelian(RangedMember, CarnelianBattle):
    def configure(self, tables, request):
        super().configure(tables, request)
        if not hasattr(self.arena.b, "taunts"):
            self.arena.b.taunts = {}
        self.taunts = self.arena.b.taunts
        # A bind or a slow can outlive the deployment that applied it.
        self.controls = self.arena.carnelian_controls
        self.arena.carnelian_sluggish = self.sluggish

    def recovery_period(self, bonus):
        return self.charge.recovery_period(bonus)
