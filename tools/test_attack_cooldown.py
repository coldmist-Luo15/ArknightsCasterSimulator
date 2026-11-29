"""The post-delay and cooldown are separate gates on a Mystic Caster's next attack."""
import unittest
import json
from pathlib import Path

from arkengine.fixed import ONE
from arkengine.mode_replay import _AttackCooldown
from arkengine.opening_replay import run_opening
from arkengine.skill_recovery import READY_EPSILON
from tools.v079_instructions import check_sites
from tools.verify_mystic_rounding import LIB


class AttackCooldownTests(unittest.TestCase):
    def test_next_shot_reaches_the_adjacent_lane_after_speed_loss(self):
        root = Path(__file__).resolve().parents[1]
        request = json.loads((root/"runs/2026-11-20-mode-replay/two-shot-request.json").read_bytes())
        request["clock"]["cost_model"] = "uniform_frames"  # Archived P146 input clock.
        request["end_frame"] = 5730
        request["actions"] = [a for a in request["actions"] if a["frame"] <= 5730]
        report = run_opening(request)
        branch, = report["mode_replay"]["scenarios"]
        events = branch["replay"]["events"]
        gains = [e["frame"] for e in events if e["kind"] == "charge_gained" and 5500 <= e["frame"]]
        volleys = [(e["frame"], e["target"]) for e in events
                   if e["kind"] == "volley_released" and 5500 <= e["frame"]]
        self.assertEqual(gains, [5546])
        self.assertEqual(volleys, [(5625, "w0-f5-a9-n0"), (5716, "w0-f5-a1-n0")])

    def test_losing_stored_speed_during_recovery(self):
        step = round(ONE / 30)
        cooldown = _AttackCooldown(5439, round(3 * ONE * 100 / 130))
        cooldown.change_period(5457, step, 3 * ONE)
        self.assertGreater(cooldown.remaining_at(5508, step), READY_EPSILON)
        self.assertGreater(cooldown.remaining_at(5523, step), READY_EPSILON)
        self.assertLess(cooldown.remaining_at(5524, step), READY_EPSILON)
        cooldown.change_period(5526, step, round(3 * ONE * 100 / 130))
        self.assertEqual(cooldown.remaining_at(5526, step), 0)

    def test_v079_cooldown_and_reset(self):
        check_sites(LIB.read_bytes(), {"cooldown": {
            0x275cf3c:"bl #0x45f975c", 0x275cf54:"bl #0x26f3b70",
            0x275d030:"bl #0x26298f0", 0x275d034:"tbnz w0, #0, #0x275d060",
            0x275d054:"ldr x9, [x8, #0x4e0]", 0x275d05c:"blr x9",
            0x2629970:"bl #0x266d684", 0x262997c:"cmp w0, w8",
            0x275d508:"bl #0x274ca04", 0x275d530:"ldr x9, [x8, #0x500]",
            0x2fbebe0:"bl #0x2ff36c0", 0x2af68b8:"b #0x2af6a08", 0x2af7100:"b #0x2af6a08",
            0x2627b40:"bl #0x2627b90", 0x2627b44:"tbz w0, #0, #0x2627b7c",
            0x2ff3780:"bl #0x3e38724", 0x3e38734:"bl #0x3e38348",
            0x3e38738:"str x19, [x20, #0x10]", 0x3e3874c:"b #0x3e38750",
            0x3e387e8:"bl #0x98a6ee4", 0x3e387f8:"bl #0x98a6e30",
            0x3e387fc:"str x0, [x19, #0x18]", 0x2ff6cac:"tbz w0, #0, #0x2ff6d08",
            0x2ff6cd4:"bl #0x2627868", 0x2ff6d04:"b #0x98a3334",
            0x2ff44ac:"tbz w0, #0, #0x2ff44d0", 0x2ff44cc:"b #0x3e3852c",
        }}, {0x2628000:-0x30000, 0x3e38000:0x10000})
