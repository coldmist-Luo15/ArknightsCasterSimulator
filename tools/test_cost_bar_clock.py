import json
from pathlib import Path
import sys
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from read_cost_bar_clock import bar_width, measure, phase_bands, read_phase


class CostBarClockTests(unittest.TestCase):
    def test_occlusion_or_absent_hud_is_not_phase_zero(self):
        image = Image.new("L", (32, 8), 30)
        roi = dict(bar=(0, 0, 20, 4), icon=(20, 0, 32, 4), background=(0, 6, 20, 7))
        self.assertIsNone(bar_width(image, roi))
        image.paste(220, roi["icon"])
        self.assertEqual(bar_width(image, roi), 0)
        image.paste(220, (0, 0, 12, 4))
        image.paste(30, (3, 0, 6, 4))
        self.assertIsNone(bar_width(image, roi))
        with self.assertRaises(ValueError):
            phase_bands([0, 3, 11], 4)
        self.assertIsNone(read_phase(5, [(0, 0), (3, 3), (7, 7)]))

    def test_measured_recording_and_pause(self):
        run = ROOT / "runs/2026-11-19-route-timing"
        measured = measure(run / "cost-bar-case.json")
        archived = json.loads((ROOT / "runs/2026-11-19-first-affordable/recording-balances.json").read_bytes())
        self.assertEqual(json.loads(json.dumps(measured)), archived)
        frames = {item["pts"]: item["cost_clock_frame"] for item in measured["observations"]}
        self.assertEqual([frames[p] for p in (156960, 294160, 294688)], [0, 390, 390])
        self.assertEqual((measured["pause"]["phases"], measured["pause"]["unreadable"]), ([0], 0))
