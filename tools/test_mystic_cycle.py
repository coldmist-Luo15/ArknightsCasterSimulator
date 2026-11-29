import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.mystic_cycle import baked_key_sample, first_volley
from arkengine.opening_replay import run_opening
from arkengine.opening_scene import PinnedTables
from tools.verify_mystic_cycle import verify


class MysticCycleTest(unittest.TestCase):
    def test_native_clock_and_strict_binary32_crossing(self):
        evidence = verify()
        self.assertEqual(evidence["timer_one_second_after_30_ticks_q32"], 4096)
        self.assertEqual([s["bake_updates"] for s in evidence["baked_samples"]], [21, 16, 13, 10])
        self.assertEqual(baked_key_sample(0.5, 1, 0.25), (3, 0.75))

    def test_first_speed_transition_and_first_target(self):
        directory = ROOT / "runs/2026-11-19-mystic-cycle"
        request = json.loads((directory / "request.json").read_bytes())
        request["clock"]["cost_model"] = "uniform_frames"  # Archived P146 input clock.
        report = run_opening(request, tables=PinnedTables())
        cycle = report["ordinary_attack"]
        self.assertEqual(cycle["born_timer_due_frame"], 421)
        for scenario in cycle["scenarios"]:
            casts = scenario["casts"]
            self.assertEqual([c["start_frame"] for c in casts], [422, 512, 581, 650])
            self.assertEqual([c["ordinary_stored_at_start"] for c in casts], [0, 1, 2, 3])
            self.assertEqual([c["baked_event_frame"] for c in casts], [442, 527, 596, 659])
            self.assertEqual([c["on_attack_frame"] for c in casts], [443, 528, 597, 660])
            self.assertEqual(casts[-1]["target"], "w0-f0-a0-n0")
        placement = report["final"]["first_deployment"]
        early = first_volley(cycle["profile"], report["mystic_attack"], placement, [], {}, 423)
        self.assertIsNone(early["scenarios"][0]["casts"][0]["on_attack_frame"])
        missing = first_volley(cycle["profile"], report["mystic_attack"], placement, [], {"enemy": 390}, 423)
        self.assertEqual(missing["scenarios"][0]["stop"], "incomplete_target_positions")
