"""改变准备范围和阻挡检查开销，原战斗阶段、出手顺序与终点不变。"""

import unittest
from types import SimpleNamespace

from arkengine.blocking import StationaryBlockSearch
from arkengine.fixed import ONE
from arkengine.morphs_stage import MorpheusBattle
from arkengine.opening_scene import PinnedTables
from arkengine.phalanx_wave import run_with_phalanx_waves
from arkengine.ranged_operator_battle import RangedOperatorBattle


class BattleWindows(unittest.TestCase):
    def test_complete_run_and_manual_slice_keep_their_endpoints(self):
        q = dict(actions=[dict(frame=3900)], clock=dict(fragment_start_frame=0))
        calls = []

        def battle(tables, request, releases):
            end = request["end_frame"]
            calls.append((end, dict(releases)))
            if not releases:
                return dict(
                    through_frame=1234,
                    stop="horizon",
                    scheduler_release_frames={"boss": 1400},
                    phase_release_frames={"boss": 1234},
                    wave_schedule_pending=dict(reason="wave_enemy_release_frames_unknown", instances=["boss"]),
                )
            return dict(
                through_frame=min(8700, end), stop="horizon" if end < 8700 else "stage_victory_projected"
            )

        result = run_with_phalanx_waves(battle, None, q, first_window_frames=7200)
        self.assertEqual(result["through_frame"], 8700)
        self.assertEqual(calls, [(7800, {}), (7800, {"boss": 1234}), (15600, {"boss": 1234})])
        calls.clear()
        result = run_with_phalanx_waves(battle, None, dict(q, end_frame=4500), first_window_frames=7200)
        self.assertEqual(result["through_frame"], 4500)
        self.assertEqual(calls, [(4500, {}), (4500, {"boss": 1234})])
        self.assertNotIn("end_frame", q)

    def test_held_enemy_released_on_non_search_tick_and_caught_by_next_blocker(self):
        tables = PinnedTables()
        target = dict(id="a", prefab="enemy_1006_shield", row=0, col=0, motion_mode="WALK", instance_uid=5)
        b = RangedOperatorBattle.__new__(RangedOperatorBattle)
        b.world = SimpleNamespace(
            wave=SimpleNamespace(flags=None),
            incoming=None,
            positions={f: {"a": (0.3, 0)} for f in range(6)},
            stats={"a": dict(blocked=False)},
        )
        b.states = {"a": SimpleNamespace(hp=ONE)}
        b.walks, b.melee_clocks, b.units, b.events = {}, {}, {"left": {}, "right": {}}, []
        b.blacksteel = None
        b.control = lambda *args: None
        b.blocked_attack = lambda *args: None
        b.blockers = {
            uid: StationaryBlockSearch(
                tables,
                dict(holder=uid, position=(0, 0), capacity=1, mode="WALK", first_search_frame=first),
                [target],
            )
            for first, uid in enumerate(b.units)
        }
        b.update_walks(0)
        self.assertEqual(list(b.blockers["left"].manager.blocked), ["a"])
        b.units["left"]["stun_until"] = 2
        b.update_walks(1)
        self.assertFalse(b.blockers["left"].manager.blocked)
        self.assertEqual(list(b.blockers["right"].manager.blocked), ["a"])
        for f in (2, 3, 4):
            b.update_walks(f)
        self.assertTrue(b.world.stats["a"]["blocked"])
        self.assertEqual(
            [(e["kind"], e["holder"], e["frame"]) for e in b.events],
            [("register_block", "left", 0), ("release_block", "left", 1), ("register_block", "right", 1)],
        )
        b.states["a"].hp = 0
        b.update_walks(5)
        self.assertFalse(b.world.stats["a"]["blocked"])
        self.assertEqual(b.events[-1]["frame"], 5)

    def test_targeting_keeps_previous_tick_and_levitation_samples(self):
        b = MorpheusBattle.__new__(MorpheusBattle)
        b.states = dict.fromkeys(("lift", "gone", "prev", "new"))
        b.dreams = SimpleNamespace(sleeping=set())
        b.alive = lambda key: True
        b.generation = 2
        looked_up = []

        def receiver(key, frame):
            looked_up.append(key)
            return dict(row=0, col=0)

        b.world = SimpleNamespace(
            active={10: {"new"}, 9: {"prev"}},
            levitations={"lift": {}},
            selectable=lambda key, frame: True,
            by_id=receiver,
            receiver_at=receiver,
            wave=SimpleNamespace(attack_order=lambda found, *args, **kw: found),
        )
        self.assertEqual(b.targets(10, [], held=b.states), ["lift", "prev", "new"])
        self.assertNotIn("gone", looked_up)
        self.assertEqual(b.targets(10, [], held=b.states, after=True), ["lift", "new"])
