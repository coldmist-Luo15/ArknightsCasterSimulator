"""匪帮天赋与光环。周期转移先读上一物理步，受击与移动后刷新光环。"""

from math import hypot

from .blacksteel_threats import BOMBER, _energy_rules, _within_steal_radius
from .enemy_aura import DRONE, resistance_aura
from .fixed import ONE
from .skill_recovery import RecoveryTimer
from .volley_damage import _raw_f32

AXE = "enemy_1357_erob_2"
SHIELD = "enemy_1358_esheld_2"


class BlacksteelField:
    def __init__(self, battle, energy):
        self.b = battle
        self.energy = energy
        w = battle.world
        self.sources = tuple(k for k, r in w.stats.items() if r["prefab"] == DRONE)
        self.axes = {k for k, r in w.stats.items() if r["prefab"] == AXE}
        self.boards = {}
        self.timers = {}
        self.base_res = {}
        self.bonus = {}
        if self.sources:
            spawned = {
                key: dict(
                    enemy=r["enemy_key"], spawn_frame=w.births[key]["frame"], scheduler_regular_enemy=True
                )
                for key, r in w.stats.items()
            }
            self.profile = resistance_aura(battle.tables, w.scene, spawned, {})
            self.base_res = {k: r["res"] for k, r in w.stats.items()}
            for key in self.sources:
                w.note_mount(key, w.births[key]["frame"], "drone_aura_after_walk_and_before_vent")
        if self.axes and not _energy_rules(battle.tables, AXE):
            raise ValueError("匪帮斧手夺取能量的模板与 V079 不符")
        for key, r in w.stats.items():
            if r["prefab"] not in (AXE, SHIELD, BOMBER):
                continue
            enemy = w.scene.enemies[r["enemy_key"]]
            board = {v["key"]: v["value"] for v in enemy["talentBlackboard"]}
            self.boards[key] = board
            kind = "steal_energy" if key in self.axes else "dec_energy"
            self.timers[key] = RecoveryTimer(_raw_f32(board[kind + ".interval"]))
            w.note_mount(key, w.births[key]["frame"], "blacksteel_periodic_in_spawn_order_previous_positions")

    def periodic(self, frame):
        if not self.timers:
            return
        w = self.b.world
        prior = w.positions.get(frame - 1, {})
        active = w.active.get(frame - 1, ())
        for key, timer in self.timers.items():
            if not self.b.alive(key) or frame <= w.births[key]["frame"]:
                continue
            if not timer.advance(self.b.step) or self.energy.cells[key].active:
                continue
            board = self.boards[key]
            if key not in self.axes:
                self.energy.change(frame, key, board["dec_energy.dec_count"], key)
                continue
            if key not in active or key not in prior:
                continue
            for donor, cell in self.energy.cells.items():
                if (
                    donor in self.axes
                    or donor not in active
                    or donor not in prior
                    or not self.b.alive(donor)
                    or not cell.count
                    or cell.active
                ):
                    continue
                if _within_steal_radius(prior[key], prior[donor], board["steal_energy.range_radius"]):
                    delta = min(cell.count, int(board["steal_energy.steal_count"]))
                    self.energy.change(frame, donor, -delta, key)
                    self.energy.change(frame, key, delta, donor)
                    self.b.log(
                        "blacksteel_steal",
                        frame,
                        source=key,
                        target=donor,
                        amount=delta,
                        count=self.energy.cells[key].count,
                        remaining=cell.count,
                    )

    def aura(self, frame):
        if not self.sources:
            return
        b, w = self.b, self.b.world
        pos = w.positions[frame]
        active = w.active[frame]
        sources = [
            (key, pos[key])
            for key in self.sources
            if key in active
            and key in pos
            and b.alive(key)
            and not (w.wave.flags and "SILENCED" in w.wave.flags.at(key, frame))
        ]
        if not sources and not self.bonus:
            return
        for key in w.stats:
            covered = []
            if key in active and key in pos and b.alive(key):
                x, y = pos[key]
                for source, (a, c) in sources:
                    if source == key:
                        continue
                    dist = hypot(x - a, y - c)
                    reach = self.profile.radius + b.radii[key]
                    if abs(dist - reach) < 1e-5:
                        w.note_mount(key, frame, "drone_aura_tangent_inclusive")
                    if dist <= reach:
                        covered.append(source)
            previous = self.bonus.get(key, 0)
            bonus = self.profile.bonus if covered else 0
            if bonus == previous:
                continue
            if covered:
                self.bonus[key] = bonus
            else:
                self.bonus.pop(key, None)
            if key in self.energy.cells:
                self.energy.cells[key].aura = int(bonus * ONE)
                self.energy.refresh(key)
            else:
                w.stats[key]["res"] = self.base_res[key] + bonus
            b.log(
                "drone_resistance",
                frame,
                target=key,
                sources=covered,
                before=previous,
                after=bonus,
                resistance=w.stats[key]["res"],
            )
