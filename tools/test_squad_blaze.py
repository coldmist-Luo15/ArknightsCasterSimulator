"""通过正式入口验证火圈归属、撤退和重燃复起后的真实走位。"""

import unittest

from arkengine.caster_stage import run_caster_stage
from arkengine.elemental_casters import BLAZE
from arkengine.opening_scene import PinnedTables

from .axis_probe import stage_request
from .test_blaze_continuous import events, scenario


def ring_case(leave=None, frame=1350, end=1510, phase="after_tick"):
    q = stage_request(
        [
            ("lin", 2, True, (7, 11, "DOWN"), None),
            ("blaze2", 1, False, (6, 9, "RIGHT"), "uniequip_002_blaze2"),
        ],
        end,
    )
    if leave is not None:
        q["actions"].append(
            dict(kind="withdraw", frame=frame, operator_id=q["squad"][leave]["operator_id"], phase=phase)
        )
    return run_caster_stage(PinnedTables(), q)


class BlazeTeamTest(unittest.TestCase):
    def test_ring_stays_on_operator_but_not_on_the_tile(self):
        for leaving, phase in [(1, "after_tick"), (1, "before_coroutines"), (0, "after_tick")]:
            with self.subTest(leaving=leaving, phase=phase):
                report = ring_case(leaving, phase=phase)
                (attached,) = events(report, "ring_attached")
                self.assertEqual((attached["frame"], attached["host"]), (1187, "char_4080_lin"))
                hits = events(report, "ring_hit")
                self.assertTrue(all(e["source"] is None and e["host"] == attached["host"] for e in hits))
                self.assertEqual(
                    [e["frame"] for e in hits], [1217, 1337] + ([1367, 1397, 1427, 1457] if leaving else [])
                )
                self.assertTrue(all(e["damage_q32"] > 0 for e in hits))

    def test_target_is_selected_before_application(self):
        report = ring_case(0, frame=1180, end=1720)
        self.assertEqual([e["frame"] for e in events(report, "ring_target_gone")], [1187])
        self.assertEqual([(e["frame"], e["host"]) for e in events(report, "ring_attached")], [(1707, BLAZE)])

    def test_refresh_does_not_start_a_second_clock(self):
        report = ring_case(end=2160)
        self.assertEqual([e["frame"] for e in events(report, "ring_attached")], [1187, 1707])
        self.assertEqual(
            sorted({e["frame"] for e in events(report, "ring_hit") if e["frame"] > 1707}),
            [2058, 2088, 2118, 2148],
        )

    def test_recovered_enemy_advances_after_stun(self):
        q = scenario(3, "Y")
        q["actions"][1]["when"] = dict(start=1600, delay=0, all=[dict(type="sp_ready", actor=BLAZE)])
        result = run_caster_stage(PinnedTables(), q)
        self.assertTrue(result["axis_decisions"])
        self.assertEqual(
            [(e["frame"], e["target"]) for e in events(result, "reborn_stun")], [(5162, "w0-f1-a12-n0")]
        )
        hits = [e for e in events(result, "skill_projectile_hit") if e["target"] == "w0-f1-a12-n0"]
        self.assertEqual((hits[-1]["frame"], hits[-1]["hp_after_q32"]), (5424, 0))
        self.assertEqual((result["through_frame"], result["remaining_life"]), (5818, 4))
