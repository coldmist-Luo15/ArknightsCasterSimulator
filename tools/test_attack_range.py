import json
from fractions import Fraction
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.attack_range import circle_in_range, range_cells
from arkengine.opening_replay import run_opening
from arkengine.opening_scene import PinnedTables
from arkengine.mystic_timing import ebenholz_timing, fixed_wait_frames
from tools.verify_mystic_rounding import verify


class OpeningRangeTest(unittest.TestCase):
    def test_rounding_and_y_module_levels(self):
        self.assertEqual([r["rounded_frames"] for r in verify()["samples"]], [90, 69, 68, 70])
        self.assertEqual([fixed_wait_frames(Fraction(x)) for x in ("900/13", "68.5", "69.5")], [69, 68, 70])
        card = dict(operator_id="char_4046_ebnhlz", elite=2, module="MSC-Y", module_ids=["uniequip_003_ebnhlz"])
        tables = PinnedTables()
        for level in (1, 2, 3, None):
            value = ebenholz_timing(tables, dict(card, module_level=level))
            self.assertEqual((value["empty"]["steady_cooldown_frames"], value["stored"]["steady_cooldown_frames"]),
                             (90, 69))
        value = ebenholz_timing(tables, dict(card, module=None, module_level=None))
        self.assertEqual(value["stored"]["steady_cooldown_frames"], 90)
    def test_rotations_map_edge_and_round_corner(self):
        shape = {"direction": 1, "grids": [dict(row=0, col=1)]}
        for direction, expected in [("RIGHT", [(0, 1)]), ("UP", [(1, 0)]),
                                    ("LEFT", []), ("DOWN", [])]:
            self.assertEqual(range_cells(shape, dict(row=0, col=0, direction=direction), 3, 3), expected)
        self.assertTrue(circle_in_range(0.5625, 0, 0.0625, [(0, 0)]))
        self.assertFalse(circle_in_range(0.5625, 0.5625, 0.0625, [(0, 0)]))

    def test_v079_box_query_margin(self):
        for row, col, expected in [(0.605, 0, True), (0.610005, 0, False),
                                   (0.575, 0.575, True), (0.58, 0.58, False)]:
            with self.subTest(row=row, col=col):
                self.assertEqual(circle_in_range(row, col, 0.1, [(0, 0)], box_query=True), expected)
        self.assertFalse(circle_in_range(0.605, 0, 0.1, [(0, 0)]))

    def test_first_encounter_and_cross_stage(self):
        directory = ROOT / "runs/2026-11-19-first-contact"
        tables = PinnedTables()
        for name, expected in [("request", [(619, "attack_range_enter")]),
                               ("cross-stage-request", [(390, "attack_range_enter"), (455, "attack_range_exit"),
                                                       (459, "attack_range_enter"), (635, "attack_range_exit")])]:
            req = json.loads((directory / (name + ".json")).read_bytes())
            req["clock"]["cost_model"] = "uniform_frames"  # Match the archived deployment and range-entry frames.
            report = run_opening(req, tables=tables)
            self.assertEqual([(e["frame"], e["kind"]) for e in report["events"]
                              if e["kind"].startswith("attack_range_")], expected)
            contact = report["attack_range"]["first_contact"]
            self.assertEqual((contact["instance_id"], contact["earlier_tracks_complete"]), ("w0-f0-a0-n0", True))
            self.assertIn("zh_CN/gamedata/excel/range_table.json", report["source"]["files"])
            self.assertEqual(report["mystic_attack"]["stored_speed_bonus"], 30)
            self.assertIsNone(report["mystic_attack"]["first_targeted_cast_frame"])
