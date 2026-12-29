"""克里夫两形态共用在场对象。倒地放波和最终击杀分别记录。"""

from dataclasses import dataclass
from math import hypot

from .baked_mount import baked_position
from .caster_prefabs import _prefab
from .damage import HP_EPSILON
from .lin_incoming import CLIFF, _ranged_attack
from .mystic_cycle import baked_key_sample
from .volley_damage import _raw_f32


def _ability(tables, scene, phase):
    enemy = scene.enemies[CLIFF]
    parts = _prefab(tables, "enemies", CLIFF)["components"]
    mode = "Default" if phase == 1 else "S1"
    path = f"Modes/{mode}/Body"
    profile = _ranged_attack(tables, enemy, CLIFF, attack_path=path + "/Attack")
    profile.update(shared_block_attack=True, event_kind="cliff")
    name = f"MarkStunAttack_S{phase}"
    (skill,) = (s for s in enemy["skills"] if s["prefabKey"] == name)
    path += "/Skills/" + name
    (main,) = (c["fields"] for c in parts if c["script"] == "EnemySkill" and c["path"] == path)
    (stun,) = (c["fields"] for c in parts if c["script"] == "RangedAttack" and c["path"] == path + "/stun")
    (shot,) = (
        c["fields"] for c in parts if c["script"] == "MultiRangedAttack" and c["path"] == path + "/shoot"
    )
    stunner = _prefab(tables, "[uc]projectiles", stun["_projectileKey"])
    configs = {c["script"]: c["fields"] for c in stunner["components"]}
    missile = _prefab(tables, "[uc]projectiles", shot["_projectileKey"])
    (flight,) = (c["fields"] for c in missile["components"] if c["script"] == "AdvancedMovement")
    shape = tables.read("excel/range_table.json")[configs["ConstBoxRange"]["_rangeId"]]
    if (
        not main["_resetMainAbilityCdWhenCastEnd"]
        or not stun["_waitForAttackEvent"]
        or stun["_atkScale"]
        or not configs["HitBehaviour"]["_onlyCheckHitWhenStop"]
        or not configs["AttachToTarget"]["_immediatelyReach"]
        or stun["_activeBuffs"][0]["buffKey"] != "stun"
        or not shot["_waitAttackEventForAllAttacks"]
        or shot["_activeBuffs"][0]["buffKey"] != "enemy_cliff_def"
        or shot["_damageType"] != 1
        or shot["_atkScale"] != 1
        or shot["_additionalProjectile"] != shot["_projectileKey"]
    ):
        raise ValueError("克里夫的两段标记、眩晕或连射定义不符")
    dt = tables.fixed_timestep()
    bake = tables.read(f"bakemuzzledata/enemy/{CLIFF}.json")["bakedAnimDatas"]["Default"]

    def clip(ability):
        key = ability["_animKey"]
        tracks = bake["bakedMPDatas"][key]
        event = bake["bakedEvents"][key]
        if not all(v == "OnAttack" for v in event["events"]):
            raise ValueError("克里夫烘焙事件与连射不符")
        duration = max((v["frameCount"] - 1) / v["bakedStepInterval"] for v in tracks.values())
        return (
            round(duration),
            [baked_key_sample(t, 1.0, dt) for t in event["eventTime"]],
            tracks[str(ability["_mountPointType"])],
        )

    begin, [(mark, _)], _ = clip(stun)
    length, events, track = clip(shot)
    if len(events) != shot["_additionalTimes"] + 1:
        raise ValueError("克里夫连射次数与烘焙事件不符")
    delay = round(configs["AttachToTarget"]["_delayTime"] / dt)
    shots = {
        begin + tick: dict(
            profile, local=baked_position(track, seconds, dt), speed=flight["_speed"], event_kind="cliff_skill"
        )
        for tick, seconds in events
    }
    return dict(
        normal=profile,
        board={v["key"]: v["value"] for v in skill["blackboard"]},
        initial=round(skill["initCooldown"] / dt),
        cooldown=round(skill["cooldown"] / dt),
        mark=mark,
        stun=mark + delay,
        shape=tuple((g["row"], g["col"]) for g in shape["grids"]),
        shots=shots,
        length=begin + length,
    )


@dataclass
class Sequence:
    start: int
    target: str
    generation: int
    row: int
    col: int
    missing: bool = False


class Cliff:
    def __init__(self, battle, key):
        self.b, self.key = battle, key
        w = battle.world
        self.enemy = w.scene.enemies[CLIFF]
        self.board = {v["key"]: v["value"] for v in self.enemy["talentBlackboard"]}
        self.skills = {i: _ability(battle.tables, w.scene, i) for i in (1, 2)}
        self.phase = 1
        self.first_down = self.revive = self.reset_at = None
        self.weakened_until = 0
        self.skill_ready = w.births[key]["frame"] + self.skills[1]["initial"]
        self.sequence = None
        self.base_def = w.stats[key]["defense"]
        self.maximum = battle.states[key].hp
        self.attack = w.incoming.enemies[key]
        self.phase_two_period = round(
            self.attack["profile"]["period"] * 100 / (100 + self.board["reborn.attack_speed"])
        )
        self.reset_tick = self._reset_tick()
        battle.states[key].on_lethal = self.on_lethal
        w.note_mount(key, w.births[key]["frame"], "cliff_distinct_down_release_and_final_death")

    def _reset_tick(self):
        t = self.b.tables
        parts = _prefab(t, "enemies", CLIFF)["components"]
        (revive,) = (c["fields"] for c in parts if c["script"] == "RebornTalent")
        (cast,) = (
            c["fields"]
            for c in parts
            if c["script"] == "AnimatedActionToTargetAbility" and c["path"] == "Talents/reborn/Reset_sp"
        )
        (phase,) = (v for v in revive["_buffs"] if v["buffKey"] == "cliff_s2")
        modifiers = {
            (m["attributeType"], m["formulaItem"])
            for m in phase["attributes"]["attributeModifiers"]
            if m["loadFromBlackboard"] and not m["fetchBaseValueFromSourceEntity"]
        }
        if (
            modifiers != {(1, 1), (2, 0), (7, 0)}
            or revive["_maxRespawnCnt"] != 1
            or revive["_modeIndex"] != 1
            or revive["_hpRechargeRatio"] != 1
            or cast["_activeBuffs"][0]["templateKey"] != "enemy_cliff_reset_eradio_sp"
        ):
            raise ValueError("克里夫复生次数、形态或清技力配置不符")
        data = t.read(f"bakemuzzledata/enemy/{CLIFF}.json")["bakedAnimDatas"]["Default"]
        (at,) = data["bakedEvents"][cast["_animKey"]]["eventTime"]
        return self.b.ticks(self.board["reborn.rest_duration"]) + baked_key_sample(at, 1.0, self.b.dt)[0]

    def on_lethal(self, frame):
        if self.first_down is not None:
            return
        b, w, key = self.b, self.b.world, self.key
        self.first_down = frame
        self.revive = frame + b.ticks(self.board["reborn.duration"])
        self.reset_at = frame + self.reset_tick
        until = self.revive + b.ticks(self.board["reborn.invincible_time"])
        self.sequence = None
        self.attack.update(
            shot=None, hold_until=self.revive, ready=self.revive + b.ticks(self.board["reborn.ban_attack_time"])
        )
        # Keep this receiver alive and unselectable. The restored pool belongs to the next form.
        state = b.states[key]
        state.hp = self.maximum
        state.protected_until = w.protected_until[key] = until
        wave = w.births[key]["wave_index"]
        for other, birth in w.births.items():
            if birth["wave_index"] == wave and birth["frame"] <= frame and b.alive(other):
                w.phase_release_frames.setdefault(other, frame)
        b.log(
            "cliff_first_down",
            frame,
            target=key,
            phase=1,
            release_wave=wave,
            revive=self.revive,
            reset_at=self.reset_at,
            protected_until=until,
        )
        w.note_mount(key, frame, "cliff_rest_then_reset_on_revive_end_event")

    def resting(self, frame):
        return self.first_down is not None and frame < self.revive

    def attack_ratio(self, frame):
        return _raw_f32(
            (self.board["reborn.atk"] if self.phase == 2 else 0)
            + (self.board["trap_debuff.atk"] if frame < self.weakened_until else 0)
        )

    def defense(self, frame):
        extra = self.board["reborn.def"] if self.phase == 2 else 0
        ratio = self.board["trap_debuff.def"] if frame < self.weakened_until else 0
        # 二形态 DEF 为直接加算，先于废热喷口的直接乘算。ATK 两项则同属直接乘算。
        self.b.world.stats[self.key]["defense"] = max(0, (self.base_def + extra) * (1 + ratio))

    def vent(self, frame):
        if self.resting(frame):
            return
        self.weakened_until = frame + self.b.ticks(self.board["trap_debuff.debuff_time"]) + 1
        self.defense(frame)
        self.b.log(
            "cliff_vent_debuff",
            frame,
            target=self.key,
            until=self.weakened_until,
            defense=self.b.world.stats[self.key]["defense"],
            attack_ratio_q32=self.attack_ratio(frame),
        )

    def objects(self, frame, vents):
        b, key = self.b, self.key
        if not b.alive(key):
            return
        if frame == self.weakened_until:
            self.defense(frame)
            b.log("cliff_vent_expire", frame, target=key, defense=b.world.stats[key]["defense"])
        if frame == self.reset_at:
            for alias, clock in vents.items():
                points = clock.gauge.points
                clock.gauge.points = 0
                b.log("cliff_clear_vent", frame, source=key, holder=alias, before=points, after=0)
        if frame == self.revive:
            self.phase = 2
            self.defense(frame)
            self.skill_ready = frame + self.skills[2]["initial"]
            self.attack["profile"] = dict(self.skills[2]["normal"], period=self.phase_two_period)
            b.log(
                "cliff_rebirth",
                frame,
                target=key,
                phase=2,
                hp_after_q32=b.states[key].hp,
                protected_until=b.world.protected_until[key],
                period=self.phase_two_period,
            )
        if self.sequence:
            self.advance_skill(frame)

    def try_skill(self, frame, target):
        if frame < self.skill_ready or self.sequence:
            return False
        skill = self.skills[self.phase]
        p = self.b.world.incoming.units[target]["placement"]
        self.sequence = Sequence(frame, target, p["frame"], p["row"], p["col"])
        end = frame + skill["length"]
        self.skill_ready = end + skill["cooldown"]
        self.attack.update(shot=None, hold_until=end, ready=end + self.attack["profile"]["period"])
        self.b.log(
            "cliff_skill_start",
            frame,
            source=self.key,
            holder=target,
            phase=self.phase,
            stun_frame=frame + skill["stun"],
            shots=[frame + t for t in skill["shots"]],
            until=end,
        )
        return True

    def advance_skill(self, frame):
        s = self.sequence
        b, w = self.b, self.b.world
        skill = self.skills[self.phase]
        age = frame - s.start
        unit = w.incoming.units.get(s.target)
        if not unit or unit["hp"] <= HP_EPSILON or unit["placement"]["frame"] != s.generation:
            s.missing = True
        else:
            s.row, s.col = unit["placement"]["row"], unit["placement"]["col"]
        if age == skill["mark"]:
            b.log("cliff_mark", frame, source=self.key, holder=s.target, position=(s.row, s.col))
        if age == skill["stun"]:
            cells = {(s.row + dr, s.col + dc) for dr, dc in skill["shape"]}
            holders = []
            for uid, body in tuple(b.units.items()):
                p = body["placement"]
                if body["hp"] > HP_EPSILON and (p["row"], p["col"]) in cells and p["frame"] < frame:
                    b.blacksteel.stun(uid, frame, self.key, b.ticks(skill["board"]["stun"]))
                    holders.append(uid)
            b.log("cliff_cross_stun", frame, source=self.key, holder=s.target, holders=holders)
        if age in skill["shots"] and not s.missing:
            pos = w.positions.get(frame - 1, {}).get(self.key)
            if pos is not None:
                w.incoming._launch(frame, self.key, self.attack, pos, s.target, profile=skill["shots"][age])
        if age >= skill["length"]:
            if s.missing and self.phase == 2:
                self.blink(frame, skill["board"]["dist"])
                self.skill_ready = frame
                self.attack["ready"] = frame
            b.log(
                "cliff_skill_end",
                frame,
                source=self.key,
                holder=s.target,
                lost=s.missing,
                ready=self.skill_ready,
            )
            self.sequence = None

    def blink(self, frame, distance):
        b, key = self.b, self.key
        w = b.world
        position = w.positions.get(frame - 1, {}).get(key)
        if position is None:
            return
        b.control(key, frame - 1)
        walk = b.walks[key]
        cursor = getattr(walk, "cursor", walk)
        cmd = next(
            (
                m
                for m in walk.route["commands"][cursor.index :]
                if m["kind"] in ("MOVE", "END") and (m["target"]["row"], m["target"]["col"]) != position
            ),
            None,
        )
        if cmd:
            dr = cmd["target"]["row"] - position[0]
            dc = cmd["target"]["col"] - position[1]
        else:
            dr, dc = cursor.velocity
        length = hypot(dr, dc)
        if not length:
            return
        dest = (position[0] + distance * dr / length, position[1] + distance * dc / length)
        walk.position = dest
        cursor.velocity = (0.0, 0.0)
        w.note_mount(key, frame, "cliff_blink_toward_next_move_checkpoint")
        b.log("cliff_blink", frame, target=key, before=position, after=dest, distance=distance)
