"""Morpheus with ordinary teammates on the same scene, receiver and input timeline."""

from .caster_catalog import AMIYA, HAZE, IRIS, PURGATORY
from .caster_squad_stage import CompanionCasters
from .squad_runtime import HANDLERS
from .eyja_aura import EYJA
from .morphs_stage import MorpheusBattle

LIVE_ALLIES = {HAZE: (2,), AMIYA: (3,), PURGATORY: (1,), IRIS: (2,), EYJA: (2, 3)}
for _uid, _skill in HANDLERS:
    LIVE_ALLIES[_uid] = (*LIVE_ALLIES.get(_uid, ()), _skill)


class MorpheusSquad(CompanionCasters, MorpheusBattle):
    def __init__(self, tables, request, releases):
        super().__init__(tables, request, releases)
        # Morpheus and Kalton advance homing, lost-target and crash shots after the actor tick.
        # CompanionCasters uses its own pre-coroutine release/flight list.
        self.flights = []
        picks = {p["operator_id"]: p for p in request["squad"] if p["operator_id"] in LIVE_ALLIES}
        for uid, card in picks.items():
            if card["skill"] not in LIVE_ALLIES[uid]:
                raise ValueError(f"{uid} 尚未接入该技能的同场执行")
        self.start_actors(picks)

    def button(self, frame, action):
        before = self.cast
        super().button(frame, action)
        if self.shared_board and self.cast is not before and self.cast:
            self.shared_board.skill_started(self.shared_board.allies[self.uid], self.cast["cast_frame"])

    def clear_owner(self):
        # A teammate's reserved shot remains live if only the host leaves.
        pending = [item for item in self.pending if item.get("source") in self.actors]
        super().clear_owner()
        self.pending.extend(pending)

    def sleep(self, frame, key, end):
        self.dreams.sleep(frame, key, end, source=IRIS, record=False)

    def end_sleep_buffs(self, frame, key, reason):
        if self.necras:
            self.necras.end_sleep_buff(frame,key,reason)
        iris = self.actors.get(IRIS)
        if iris and key in iris.dreams:
            _, generation = iris.dreams.pop(key)
            if self.alive(key):
                self.waking.append((key, generation))
                self.log("iris_sleep_finished_by_nightmare", frame, target=key, reason=reason)
                self.world.note_mount(key, frame, "iris_burst_on_nightmare_clear_frame")

    def advance_sleep(self, frame):
        # Iris owns her countdown even if Nightmare masks the sleeping state.
        iris = self.actors.get(IRIS)
        if iris:
            for key, (end, generation) in tuple(iris.dreams.items()):
                if frame >= end or not self.alive(key):
                    del iris.dreams[key]
                    if self.alive(key):
                        self.waking.append((key, generation))

    def after_frame(self, frame):
        super().after_frame(frame)
        # Either actor's projectile can pass the damage threshold in this frame.
        # Consume the wake events separately from next-frame Nightmare damage.
        while self.waking:
            self.wake_iris(frame)
