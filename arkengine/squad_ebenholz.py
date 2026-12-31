"""黑键 S3 共用原生蓄力、切态、挂点与飞行，按当局输入推进。"""

from types import SimpleNamespace

from .attack_switch import attack_switches
from .ebenholz_stage import EBENHOLZ, EbenholzBattle, _prepare_projectiles
from .mode_replay import _attack_frames
from .mystic_cycle import ordinary_profile
from .mystic_damage import resolve_delta_packets
from .mystic_timing import ebenholz_timing
from .skill_assets import suspendable_buff
from .skill_recovery import deploy_skill
from .volley_damage import _raw_f32


class SquadEbenholz(EbenholzBattle):
    external_recovery = True

    def __init__(self, board, actor):
        self.board, self.actor = board, actor
        self.closed = False
        host = board.b
        battle = SimpleNamespace(
            tables=board.tables, card=actor.card, scene=board.scene, deploy=actor.place, opening=host.stage
        )
        super().__init__(battle, host.request, board.events, wave=host.world.wave)
        self.receivers = host.states
        self.tiles = board.tiles
        self.levels = {k: t.level for k, t in board.targets_by_key.items()}
        self.gauge, sp = deploy_skill(self.tables, self.card, self.frame)
        sp["button_profile"] = suspendable_buff(self.tables, self.card["skill_row"]["prefabId"])
        timing = ebenholz_timing(self.tables, self.card)
        self.profile = ordinary_profile(self.tables, self.card, timing)
        switch = attack_switches(
            self.tables, self.card, dict(profile=self.profile, scenarios=[]), timing, sp, live_input=True
        )
        if switch.get("status") != "conditional_mode_switch":
            raise ValueError(f"黑键三技能切态参数缺失 {switch.get('reason')}")
        _prepare_projectiles(self, self.profile, switch)
        self.changes = {}
        self.switch = switch
        self.input_state = {}
        self.first_frame = self.frame + 1
        self._open_clock()
        self.unblock = self.frame + 1
        self.attack_bonus = {v["key"]: v["value"] for v in self.card["skill_row"]["blackboard"]}["atk"]

    def _open_clock(self):
        self.clock = _attack_frames(
            self.switch,
            self.changes,
            {},
            {},
            self.levels,
            None,
            self.release,
            self.first_frame,
            self.first_frame + self.profile["birth_updates"],
            self.end,
            self.profile["step_q32"],
            None,
            live=self,
            input_state=self.input_state,
        )
        self.cursor = next(self.clock, None)

    def __getstate__(self):
        return {k: v for k, v in self.__dict__.items() if k not in ("clock", "cursor")}

    def __setstate__(self, state):
        self.__dict__.update(state)
        self.clock = self.cursor = None
        if not self.closed:
            self._open_clock()

    @property
    def frame(self):
        return self.board.frame

    @property
    def stored_energy(self):
        # Extra stored shots still need an eligible target. This signal reports stock only.
        snapshot = self.input_state.get("attack")
        return snapshot[2] + snapshot[3] if snapshot else 0

    @property
    def owner_alive(self):
        return not self.closed and self.actor.alive

    def valid(self, key, frame):
        target = self.board.targets_by_key[key]
        return target.alive and not target.cursor.hidden

    def flight_lost(self, key, frame):
        return not self.valid(key, frame)

    def candidates(self, frame, late):
        if self.board.stunned(self.actor):
            return []
        return [t.id for t in self.board.targets(self.actor, self.cells)]

    def emit(self, kind, **fields):
        if kind == "natural_sp":
            return
        if kind == "skill_mode_buff":
            self.changes[self.frame, "unity_fixed_resume"] = ("S3", "activated")
        if kind == "skill_natural_end":
            self.changes[self.frame, "unity_fixed_resume"] = ("Default", "natural_end")
        if kind == "skill_button":
            outcome = fields["outcome"]
            if outcome in ("activated", "stopped"):
                if outcome == "stopped" and not fields.get("no_mode_effect"):
                    self.changes[self.frame, "after_tick"] = ("Default", "stopped")
                self.unblock = self.gauge.expires_at or self.frame + 1
                if outcome == "activated":
                    self.board.skill_started(self.actor, self.frame)
                self.board.log("skill_pressed", skill=3, **fields)
            else:
                fields.setdefault("reason", outcome)
                self.board.log("skill_rejected", **fields)
            return
        self.board.log(kind, **fields)

    def _step(self):
        _, log, _ = self.cursor
        try:
            self.cursor = next(self.clock)
        except StopIteration as end:
            self.cursor = None
            if end.value and end.value["stop"] != "horizon":
                raise ValueError(f"黑键攻击中断 {end.value['stop']}")
        for event in log:
            if event["kind"] == "mode_changed":
                self.mode = event["mode"]
            self.events.append(dict(event, operator_id=EBENHOLZ))
        log.clear()

    def objects(self):
        f = self.frame
        if self.closed:
            self.positions = self.wave.positions[f]
            self.move_shots(f)
            return
        if self.cursor and self.cursor[0] < f:
            self._step()
        self.gauge.tick(self)
        self.gauge.after_input(self)
        self.gauge.after_fixed(self)
        # Pre-existing projectiles sample the source before this frame's switch.
        self.positions = self.wave.positions[f]
        self.move_shots(f)
        while self.cursor and self.cursor[0] == f and self.cursor[2] != "after_tick":
            self._step()

    def press(self):
        self.gauge.press(self.tables, self, phase="after_tick")
        if (self.frame, "after_tick") in self.changes and self.cursor and self.cursor[0] == self.frame:
            self._step()

    def coroutines(self):
        pass

    def close(self):
        self.closed = True
        self.mode = "Default"
        if self.clock:
            self.clock.close()

    def arts(self, key, frame, attack, scale, source):
        if scale and self.valid(key, frame):
            power = self.board.attack(self.actor, self.attack_bonus if self.mode == "S3" else 0)
            self.board.arts(
                self.actor,
                self.board.targets_by_key[key],
                power,
                scale_raw=_raw_f32(scale),
                kind="ebenholz_hit",
                packet=source,
            )

    def impact(self, shot, frame):
        key = shot["target"]
        self.positions = {
            k: p for k, p in self.wave.positions[frame].items() if self.board.targets_by_key[k].alive
        }
        if not self.delta:
            return super().impact(shot, frame)
        target = self.board.targets_by_key[key]
        self.board.log(
            "projectile_impact",
            operator_id=EBENHOLZ,
            target=key,
            packet=shot["packet"],
            launch_frame=shot["born"],
            launch_mode=shot["mode"],
            source_mode=self.mode,
        )
        if self.board.b.invincible(key, frame):
            return
        spec = self.damage[self.mode]
        hit = dict(
            projectile=shot["packet"],
            target_center=self.positions[key],
            other_living_centers=[
                p for k, p in self.positions.items() if k != key and self.wave.births[k]["frame"] < frame
            ],
        )

        def deal(scale, source):
            self.arts(key, frame, None, scale, source)

        def extra(scale):
            from .fixed import mul

            power = self.board.attack(self.actor, self.attack_bonus if self.mode == "S3" else 0)
            state = self.board.receiver(target)
            state.apply_elemental_hp(
                frame, mul(power, _raw_f32(scale)), source="ebnhlz_e_004[t_2_ele]", source_card=self.card
            )
            self.board._settle(target, state)

        resolve_delta_packets(self.receivers[key], spec, self.damage[shot["mode"]], hit, deal, extra)
