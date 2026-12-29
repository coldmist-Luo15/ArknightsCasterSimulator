"""普通图特战术师和组长的单次锁定、复数发射、退场与冷却。"""

import unittest
from collections import defaultdict
from unittest.mock import Mock

from arkengine.fixed import ONE
from arkengine.lin_incoming import HighlandCrossbows, _ordinary_profile, _targets
from tools.axis_compare import clean
from tools.axis_document import load_document
from tools.axis_review import ReplayRunner
from tools.threat_audit import attacks


def stage():
    uid = "char_4152_morphs"
    deploy = dict(
        kind="deploy",
        operator_id=uid,
        frame=271,
        row=5,
        col=4,
        direction="RIGHT",
        when=dict(start=0, delay=1, all=[dict(type="deployable", actor=uid, row=5, col=4)]),
    )
    buttons = [
        dict(
            kind="skill",
            operator_id=uid,
            frame=f,
            when=dict(
                start=0,
                delay=0,
                all=[dict(type="sp_ready", actor=uid), dict(type="enemy_at", target=k, row=r, col=6)],
            ),
        )
        for f, k, r in [(1429, "w0-f0-a4-n1", 6), (3660, "w0-f3-a2-n1", 6), (5923, "w0-f6-a0-n0", 4)]
    ]
    return dict(
        stage_id="sub_05-1-2",
        scene_model="caster_combat",
        clock=dict(cost_input_order="cost_before_input", spawn_schedule="native_wave", fragment_start_frame=90),
        movement=dict(first_born_tick_delay_frames=1),
        squad=[
            dict(
                operator_id=uid,
                elite=2,
                level=90,
                potential=6,
                skill=3,
                skill_level=10,
                module="uniequip_002_morphs",
                module_level=3,
            )
        ],
        actions=[deploy, *buttons],
    )


def unit(f, order, r=0):
    return dict(hp=ONE, placement=dict(frame=f, row=r, col=0), order=order, radius=0.2)


class CasterAttackTests(unittest.TestCase):
    def test_single_and_double_resolve_from_stage_data(self):
        board = load_document(stage())
        for suffix, limit, radius, attack in [("", 1, 2, 400), ("_2", 2, 2.4, 450)]:
            key = "enemy_1038_lunmag" + suffix
            p = _ordinary_profile(board.t, board.scene.enemies[key], key)
            self.assertTrue(p["shared_block_attack"])
            self.assertEqual((p["limit"], p["attack"], p["radius"]), (limit, attack * ONE, radius))
            self.assertEqual((p["wait"], p["period"], p["speed"]), (22, 120, 10))
            self.assertTrue(p["magical"])

    def test_blocker_then_taunt_orders(self):
        live = dict(A=unit(9, 2), B=unit(4, 1), C=unit(9, 3), D=unit(10, 5), E=unit(8, 4, 3))
        p = dict(radius=2, limit=2)
        self.assertEqual(_targets(live, 10, (0, 0), p, {}), ("C", "A"))
        self.assertEqual(_targets(live, 10, (0, 0), p, {"B": 1}), ("B", "C"))
        self.assertEqual(_targets(live, 10, (0, 0), p, {"B": 1}, "A"), ("A", "B"))
        live["B"]["hp"] = 0
        self.assertEqual(_targets(live, 10, (0, 0), p, {"B": 2}, "A"), ("A", "C"))
        self.assertEqual(_targets(live, 10, (0, 0), dict(p, limit=1), {}, "A"), ("A",))

    def test_withdraw_cancels_own_spell_only(self):
        inc = HighlandCrossbows.__new__(HighlandCrossbows)
        inc.enemies = {"e": dict(shot=("A", "B"))}
        inc.units = {"A": {}, "B": {}, "C": {}}
        inc.pending = defaultdict(list, {100: [("e", "A", 1), ("e", "B", 1)]})
        inc.tracking = [dict(target="A"), dict(target="B")]
        inc.arrows = [dict(target="A")]
        inc.withdraw("A")
        self.assertEqual(inc.enemies["e"]["shot"], ("B",))
        self.assertEqual(inc.pending[100], [("e", "B", 1)])
        self.assertEqual(inc.tracking, [dict(target="B")])
        self.assertFalse(inc.arrows)
        inc._launch = Mock()
        inc._fire(1, "e", inc.enemies["e"], (0, 0))
        inc._launch.assert_called_once_with(1, "e", inc.enemies["e"], (0, 0), "B")
        self.assertIsNone(inc.enemies["e"]["shot"])

    def test_s52_first_full_replay_blocked_shots_remain_ranged(self):
        replay = ReplayRunner(stage(), [], digest=True)
        r = replay.run(1, (1604693702, 1430417256))
        self.assertTrue(clean(r))
        self.assertEqual((len(r["killed_at"]), r["through_frame"]), (48, 6152))
        events = replay.report["events"]
        starts = [e for e in events if e["kind"] == "enemy_spell_start"]
        self.assertEqual(len(starts), 29)
        self.assertEqual(sum(len(e["targets"]) == 2 for e in starts), 13)
        by_source = defaultdict(list)
        for event in starts:
            by_source[event["source"]].append(event)
            if event["blocker"]:
                self.assertEqual(event["targets"][0], event["blocker"])
        self.assertFalse(any(e["kind"] == "blocked_enemy_hit" and e["source"] in by_source for e in events))
        self.assertTrue(any(e["blocker"] and len(e["targets"]) == 2 for e in starts))
        for choices in by_source.values():
            self.assertTrue(all(b["frame"] - a["frame"] >= 120 for a, b in zip(choices, choices[1:])))
        chain = next(x for x in attacks(events) if x["source"] == "w0-f6-a1-n0" and x["frame"] == 5839)
        self.assertEqual([a["frame"] for a in chain["releases"]], [5861, 5861])
        self.assertEqual([a["hit"]["frame"] for a in chain["releases"]], [5863, 5868])
        self.assertEqual([a["target"] for a in chain["releases"]], chain["targets"])


if __name__ == "__main__":
    unittest.main()
