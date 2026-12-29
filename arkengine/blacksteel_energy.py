"""V079 不义之财。每只敌人有独立能量黑板、属性增量和过载时钟。"""

from dataclasses import dataclass

from .caster_prefabs import _prefab
from .energy_receive import TriggerLookup, receive_energy
from .fixed import ONE, mul
from .skill_recovery import READY_EPSILON
from .vent_motion import _overload
from .volley_damage import _raw_f32


@dataclass
class Cell:
    maximum: int
    count: int
    defense: int
    resistance: int
    speed: int
    interval: int
    overload: dict
    entered: int | None = None
    expires: int | None = None
    aura: int = 0

    @property
    def active(self):
        return self.expires is not None


def energy_profile(tables, prefab, board, step):
    components = _prefab(tables, "enemies", prefab)["components"]
    mark = any(
        b["buffKey"] == "blacksteel_energy[mark]"
        for c in components
        if c["script"] == "PassiveBuffAbility"
        for b in c["fields"]["_buffs"]
    )
    profile = _overload(tables, prefab, board, 0, step)
    if not mark or not profile or not board.get("blacksteel_energy.max_stack_cnt"):
        raise ValueError(f"{prefab} 的能量标记、触发器或过载清除配置发生变化")
    return profile


class Energy:
    def __init__(self, battle, keys):
        self.b = battle
        self.cells = {}
        self.transitions = {}
        self.templates = {}
        modifiers = battle.tables.read("buff_table.json")["act28side_energy_buff"]["attributes"][
            "attributeModifiers"
        ]
        values = {
            r["attributeType"]: _raw_f32(r["value"])
            for r in modifiers
            if r["formulaItem"] == "MULTIPLIER" and not r["loadFromBlackboard"]
        }
        if set(values) != {"ATK", "DEF"} or len(modifiers) != 2:
            raise ValueError("能量每层属性与 V079 不符")
        self.attack_step, self.defense_step = values["ATK"], values["DEF"]
        world = battle.world
        for key in keys:
            row = world.stats[key]
            enemy = world.scene.enemies[row["enemy_key"]]
            board = {v["key"]: v["value"] for v in enemy["talentBlackboard"]}
            prefab = row["prefab"]
            if prefab not in self.templates:
                self.templates[prefab] = energy_profile(battle.tables, prefab, board, battle.step)
            base = enemy["attributes"]
            self.cells[key] = Cell(
                int(board["blacksteel_energy.max_stack_cnt"]),
                int(board.get("blacksteel_energy.init_stack_cnt", 0)),
                _raw_f32(row["defense"]),
                _raw_f32(row["res"]),
                int(base["attackSpeed"]["m_value"]),
                _raw_f32(base["baseAttackTime"]["m_value"]),
                self.templates[prefab],
            )
            self.refresh(key)

    def refresh(self, key):
        cell = self.cells[key]
        row = self.b.world.stats[key]
        defense = mul(cell.defense, ONE + self.defense_step * cell.count)
        res = cell.resistance + cell.aura
        if cell.active:
            defense = mul(defense, _raw_f32(cell.overload["final_defense_multiplier"]))
            res += _raw_f32(cell.overload["resistance_bonus"])
        row.update(defense=defense / ONE, res=res / ONE)
        incoming = self.b.world.incoming
        if incoming:
            state = incoming.enemies[key]
            if state["profile"]:
                # Incoming keeps one shared base profile per prefab. Never write another spawn's period.
                state["profile"] = dict(state["profile"], period=self.period(key))

    def period(self, key):
        cell = self.cells[key]
        speed = cell.speed + (int(cell.overload["attack_speed_bonus"]) if cell.active else 0)
        delta = self.b.states[key].attack_speed_add // ONE
        interval = cell.interval * 100 // max(10, speed + delta)
        return max(1, (interval - READY_EPSILON + self.b.step - 1) // self.b.step)

    def attack_ratio(self, key):
        cell = self.cells.get(key)
        return self.b.states[key].atk_ratio + (cell.count * self.attack_step if cell else 0)

    def blocked(self, key, profile):
        if key not in self.cells:
            return profile
        delay, _, attack, magical = profile
        period = self.period(key)
        return min(delay, period - 1), period, mul(attack, ONE + self.attack_ratio(key)), magical

    def change(self, frame, key, delta, source, *, phase="OBJECTS"):
        cell = self.cells.get(key)
        if cell is None or not self.b.alive(key):
            return
        result = receive_energy(
            target_present=True,
            marked=True,
            overloaded=cell.active,
            add_ability_present=True,
            ability_board_present=True,
            existing_energy=cell.count,
            incoming_add=delta,
            trigger_lookup=TriggerLookup.ENERGY,
        )
        before = cell.count
        if result.update_called:
            cell.count = min(cell.maximum, max(0, int(result.stored_before_update)))
            if cell.count != before:
                self.refresh(key)
            if cell.count == cell.maximum and cell.entered is None:
                # The verified upper boundary is the following coroutine tick, also for object triggers.
                cell.entered = frame + cell.overload["buff_frame"]
                self.transitions.setdefault(cell.entered, []).append(key)
                self.b.world.note_mount(key, frame, "energy_cap_overload_on_next_coroutine")
        self.b.log(
            "blacksteel_energy",
            frame,
            target=key,
            source=source,
            phase=phase,
            before=before,
            after=cell.count,
            requested=delta,
            maximum=cell.maximum,
            reason=result.reason,
        )

    def start_frame(self, frame):
        # Expiries belong to OBJECTS. Start transitions are processed in the coroutine step.
        for key in self.transitions.get(frame, ()):
            cell = self.cells[key]
            if cell.expires == frame:
                if self.b.alive(key):
                    self.b.log("blacksteel_overload_end", frame, target=key, before=cell.count, after=0)
                cell.expires = cell.entered = None
                cell.count = 0
                self.refresh(key)

    def coroutines(self, frame):
        for key in self.transitions.pop(frame, ()):
            cell = self.cells[key]
            if cell.entered != frame or not self.b.alive(key):
                continue
            profile = cell.overload
            cell.expires = frame + profile["expiry_object_frames"][-1] - profile["buff_frame"]
            self.transitions.setdefault(cell.expires, []).append(key)
            self.refresh(key)
            row = self.b.world.stats[key]
            self.b.log(
                "blacksteel_overload",
                frame,
                target=key,
                count=cell.count,
                expires=cell.expires,
                defense=row["defense"],
                resistance=row["res"],
                period=self.period(key),
            )
