"""林的普通图输入与共享战场。复用专项入口的施法、破壁、模组和攻击时钟。"""

from collections import defaultdict

from .attack_range import range_cells
from .caster_cast import run_committed_cast
from .caster_prefabs import caster_prefab_evidence
from .caster_special_start import resolve_special_start
from .caster_start import resolve_cast_start
from .damage import HP_EPSILON
from .fixed import ONE
from .lin_active import lin_s3_profile
from .lin_equipment import LinDefenseClock
from .lin_interactions import LIN
from .lin_output_aura import LinStageAura, verify_aura
from .lin_shared_barrier import SharedLinBarriers
from .lin_stage import _mode_timing
from .skill_assets import lin_hit_talent
from .skill_recovery import deploy_skill
from .volley_damage import _raw_f32


class SquadLin:
    external_recovery = True

    def __init__(self, board, actor):
        self.board, self.actor, self.card = board, actor, actor.card
        t, c = board.tables, actor.card
        self.slot = c["skill"]
        self.first = actor.deployed_frame
        self.gauge, _ = deploy_skill(t, c, self.first)
        self.recovery = self.first + 1
        self.evidence = caster_prefab_evidence(
            t,
            LIN,
            self.slot,
            skill_level=c["skill_level"],
            module_id=c["module"],
            module_level=c["module_level"],
        )
        self.facing = "Back" if actor.direction == "UP" else "Front"
        self.direction = actor.direction
        self.normal = range_cells(c["base_range"], actor.place, board.rows, board.cols)
        self.cells = self.normal
        self.big = self.normal
        self.shared = SharedLinBarriers(t, c, self.evidence)
        self.shared.attach(LIN)
        self.generations = {LIN: self.first}
        (self.roll,) = lin_hit_talent(t, c)["rolls"]
        self.defense = LinDefenseClock(t, c)
        self.stacks = self.shared.stacks
        self.aura = None
        if self.stacks:
            verify_aura(t, c)
            self.aura = LinStageAura(t, board.b.world.wave, actor.place, c["base_range"])
        self.stun_ticks = (_raw_f32(self.shared.talent["stun"]) + self.gauge.step - 1) // self.gauge.step
        if self.slot != 1:
            self.clock = run_committed_cast(
                t, self.evidence, horizon=0, facing=self.facing, direction=self.direction
            )["natural_end"]
            if self.clock["end_phase"] != "objects":
                raise ValueError("林的自然退态时相已变化")
        if self.slot == 3:
            p = self.profile = lin_s3_profile(t, c)
            if p["status"] != "lin_s3_profile":
                raise ValueError(p["reason"])
            self.bb = {v["key"]: v["value"] for v in c["skill_row"]["blackboard"]}
            self.interval, self.delay = p["interval_frames"], p["ticks_to_event"]
            self.big = range_cells(c["skill_range"], actor.place, board.rows, board.cols)
        else:
            self.bb, self.interval, self.delay = _mode_timing(t, c, self.evidence)
            if self.slot == 1:
                self.slow_ticks = (
                    _raw_f32(self.bb["attack@sluggish"]) + self.gauge.step - 1
                ) // self.gauge.step
                self.slow_ratio = -t.read("buff_table.json")["sluggish"]["attributes"]["attributeModifiers"][
                    0
                ]["value"]
        if not hasattr(board.b, "taunts"):
            board.b.taunts = {}
        self.active = self.closed = self.pending_break = False
        self.cast = self.switch = self.end = self.started = self.search = self.impact = None
        self.locked = []
        self.refreshes = {}
        self.disable = None
        self.late = defaultdict(list)
        self._defenses("deployment")

    def _log(self, kind, **data):
        self.board.log(kind, operator_id=LIN, **data)

    def _defenses(self, reason):
        stats = self.defense.stats(self.active)
        recv = self.board.b.world.receiver
        recv.defenses[LIN] = stats["defense_q32"]
        recv.resistances[LIN] = stats["resistance_q32"]
        self._log("lin_defense_update", reason=reason, **stats)

    def _set_mode(self, active, reason):
        f = self.board.frame
        self.active = active
        self.search = f + 1 if active else None
        self.started = f if active else None
        self.switch = self.cast = self.impact = None
        self.locked = []
        if not active:
            self.end = None
            if self.slot == 2:
                self._log("shared_barriers_detached", removed=self.shared.detach())
                self.generations = {LIN: self.first}
        self.board.b.taunts[LIN] = self.bb.get("taunt_level", 0) if active else 0
        self.cells = self.big if active else self.normal
        self._log("mode_switch", mode=self.slot if active else 0, reason=reason)
        self._defenses(reason)
        if self.aura:
            self.aura.detach()
            self.aura.set_range(
                self.card["skill_range"] if self.slot == 3 and active else self.card["base_range"]
            )

    def press(self):
        f = self.board.frame
        state = self.gauge.state
        if self.slot == 3 and (self.active or self.cast is not None and self.cast <= f < self.end):
            self._log("skill_pressed", skill=3, outcome="stopped", sp=state.points)
            self._set_mode(False, "manual_stop")
            self.recovery = f + 2
            return
        if self.switch or (self.active and self.slot != 1) or f < self.recovery - 1:
            self._log(
                "skill_rejected",
                reason="toggle_animation_in_progress" if self.slot == 1 and self.switch else "skill_busy",
            )
            return
        kw = dict(frame=f, phase="after_tick", sp=state.points, facing=self.facing, direction=self.direction)
        if self.slot == 1:
            cast = resolve_special_start(self.board.tables, self.evidence, toggled=self.active, **kw)
        else:
            cast = resolve_cast_start(self.board.tables, self.evidence, **kw)
        spell = cast.get("spell_frame")
        if spell is None:
            self._log("skill_rejected", reason=cast["status"], sp=state.points)
            return
        self._log("skill_pressed", skill=self.slot, outcome=cast["status"], sp=state.points)
        self.cast = cast["cast_frame"]
        self.board.skill_started(self.actor, self.cast)
        self.switch = spell, cast.get("toggled_after", True)
        if self.slot != 3:
            state.points = cast["sp_after"]
            if self.impact:
                self._log("attack_interrupted_by_skill_input", scheduled_impact=self.impact)
            self.search = self.impact = None
            self.locked = []
        if self.slot == 1:
            self.recovery = spell + 1
        else:
            self.end = self.cast + self.clock["end"]
            self.recovery = self.cast + self.clock["first_recovery_tick"]

    def _output(self):
        if not self.aura:
            return ONE
        count = sum(
            1 for k, touch in self.aura.contacts.items() if touch and self.board.targets_by_key[k].alive
        )
        return ONE + _raw_f32(self.stacks["per_enemy"]) * min(count, self.stacks["maximum"])

    def _attack(self):
        return self.board.attack(self.actor, self.bb.get("atk", 0) if self.active else 0)

    def shatter(self, reason, holder=LIN):
        board = self.board
        f = board.frame
        refresh = reason.startswith("kill_refresh")
        cells = self.big if refresh else self.cells
        if holder != LIN:
            cells = range_cells(self.card["base_range"], board.allies[holder].place, board.rows, board.cols)
        targets = board.targets(self.actor, cells) if reason == "kill_refresh" else board.aura_targets(cells)
        for t in targets:
            later = reason != "kill_refresh" or board.b.world.births[t.id]["frame"] < self.first
            damage_at = f + int(later)
            self.late[damage_at].append(t.id)
            board.stun(t, self.stun_ticks, damage_at)
        self._log("barrier_shatter", holder=holder, reason=reason, targets=[t.id for t in targets])

    def _settle(self, keys):
        for k in sorted(keys, key=lambda k: self.board.targets_by_key[k].order):
            t = self.board.targets_by_key[k]
            if t.alive:
                self.board.arts(
                    self.actor,
                    t,
                    self._attack(),
                    scale_raw=_raw_f32(self.shared.talent["atk_scale"]),
                    output_raw=self._output(),
                    kind="barrier_shatter_damage",
                )

    def _prune(self):
        for uid, gen in list(self.generations.items()):
            a = self.board.allies[uid]
            if not a.alive or a.deployed_frame != gen:
                self.generations.pop(uid)
                self.shared.holders.pop(uid, None)

    def before_incoming(self):
        b = self.board
        f = b.frame
        self._prune()
        if f in self.late:
            self._settle(k for k in self.late[f] if b.b.world.births[k]["frame"] < self.first)
        if f > self.first and self.defense.advance(self.active, self.gauge.step):
            self._defenses("module_poll")
        if f >= self.recovery:
            self.gauge.state.advance(self.gauge.step)
        if self.cast == f:
            if self.slot == 3:
                self.gauge.state.points -= self.gauge.state.cost
            self._log("skill_commit", sp=self.gauge.state.points)
        if f == self.end:
            self._set_mode(False, "natural_end")
        for uid in self.shared.advance(f):
            self._log("barrier_restored", holder=uid, reason="timer")
        if f in self.refreshes:
            del self.refreshes[f]
            if self.shared.holders[LIN] is None:
                self.shatter("kill_refresh")
            else:
                self.shared.holders[LIN] = None
                self._log("barrier_restored", holder=LIN, reason="kill_refresh")
        if f in self.late:
            self._settle(k for k in self.late.pop(f) if b.b.world.births[k]["frame"] >= self.first)

    def receive(self, uid, source, amount, packet):
        b = self.board
        f = b.frame
        if uid not in self.shared.holders:
            return amount
        enhanced = self.slot == 3 and self.active
        hit = self.shared.receive(
            f,
            uid,
            amount,
            packet=packet,
            defer_break=enhanced,
            threshold_q32=self.profile["barrier_threshold_q32"] if enhanced else None,
        )
        self._log("lin_barrier_hit", holder=uid, source=source, **hit)
        if hit["breaks"]:
            if enhanced:
                self.pending_break = True
            else:
                self.disable = (f, False)
                self.shatter("incoming_hit", uid)
        loss = hit["hp_loss_q32"]
        if uid == LIN:
            world = b.b.world
            hp = (
                world.incoming.units[uid]["hp"]
                if world.incoming and uid in world.incoming.units
                else b.b.units[uid]["hp"]
            )
            if hp - loss <= HP_EPSILON and self.slot == 3:
                for attached in self.refreshes.values():
                    if attached < f and (self.shared.holders[LIN] is None or self.disable < (attached, True)):
                        self.shatter("kill_refresh_on_defeat")
                self.pending_break = False
                self.refreshes.clear()
                return loss
            proc = not packet.get("ignore_for_sp", False) and b.rng.dice(self.roll["probability"])
            state = self.gauge.state
            before = state.points
            if proc and f >= self.recovery:
                state.points = min(state.maximum, before + self.roll["sp"])
            self._log("lin_hit_sp", success=proc, sp_before=before, sp_after=state.points)
        return loss

    def objects(self):
        b = self.board
        f = b.frame
        if self.closed:
            if f in self.late:
                self._settle(self.late.pop(f))
            return
        if self.search == f:
            chosen = [] if b.stunned(self.actor) else b.targets(self.actor, self.cells)
            if chosen:
                self.locked = [t.id for t in chosen]
                self.impact = f + self.delay
                self.search = f + self.interval if self.slot == 3 else None
                self._log("attack_start", targets=self.locked)
            else:
                self.search = f + 3

    def _direct(self):
        b = self.board
        f = b.frame
        killed = False
        for k in self.locked:
            t = b.targets_by_key[k]
            if t.hidden:
                continue
            dealt = b.arts(
                self.actor, t, self._attack(), output_raw=self._output(), kind="lin_arts_hit", skill=self.slot
            )
            if dealt and not t.alive:
                killed = True
            elif self.slot == 1 and dealt:
                b.slow(t, self.slow_ratio, f + self.slow_ticks + 1)
        if self.slot == 3:
            if killed:
                attach = f + 1
                self.refreshes[attach + self.profile["kill_refresh"]["minimum_object_ticks_to_expiry"]] = (
                    attach
                )
        else:
            self.search = f + max(1, self.interval - self.delay)
        self.locked = []
        self.impact = None

    def coroutines(self):
        b = self.board
        f = b.frame
        if self.slot == 2 and self.active and f >= self.started + 2:
            added = []
            for uid, a in b.operators.items():
                if uid in self.shared.holders or (a.row, a.col) not in self.cells:
                    continue
                self.shared.attach(uid)
                self.generations[uid] = a.deployed_frame
                added.append(uid)
            if added or f == self.started + 2:
                self._log("barrier_holders_snapshot", holders=list(self.shared.holders), added=added)
        if self.impact == f:
            self._direct()
        if self.pending_break:
            self.shatter("incoming_hit")
            self.disable = (f, True)
            self.shared.holders[LIN] = f + self.shared.cooldown
            self.pending_break = False
        if self.aura:
            self.aura.advance(f)
        if self.switch and self.switch[0] == f:
            self._set_mode(self.switch[1], "skill_input")

    def close(self):
        if self.active:
            self._set_mode(False, "leave")
        self.board.b.taunts.pop(LIN, None)
        if self.aura:
            self.aura.detach()
        self.closed = True
        self.shared.holders.clear()
