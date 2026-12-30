"""Shared movement and elemental receivers in ordinary conditional runs."""

import unittest
from collections import Counter

from arkengine.caster_stage import run_caster_stage
from tools.placement_prior import load_tables
from tools.test_axis_coverage import run_one, stage_request


class SquadFearTests(unittest.TestCase):
    def test_nymph_s2_restores_the_walk_once(self):
        q = stage_request([("nymph", 2, True, (7, 11, "DOWN"), None)], 1650)
        # Lower skill and ATK to keep the target alive through the control.
        q["squad"][0].update(module=None, skill_level=1, level=1)
        q["actions"][1]["when"]["start"] = 1292
        events = run_caster_stage(load_tables("V079"), q)["events"]
        (primary,) = [e for e in events if e["kind"] == "nymph_s2_primary"]
        related = [(e["kind"], e["frame"]) for e in events if e.get("target") == primary["target"]]
        self.assertEqual(
            [
                (k, f)
                for k, f in related
                if k in ("nymph_s2_primary", "nymph_s2_splash", "fear_removed", "fear_return_to_route")
            ],
            [
                ("nymph_s2_primary", 1306),
                ("nymph_s2_splash", 1315),
                ("fear_removed", 1397),
                ("fear_return_to_route", 1397),
            ],
        )
        self.assertTrue(any(f > 1397 and k == "nymph_ordinary_hit" for k, f in related))

    def test_nymph_resolves_elemental_hits_once(self):
        q = stage_request(
            [
                ("logos", 3, True, (7, 11, "DOWN"), "uniequip_002_logos"),
                ("nymph", 2, True, (6, 7, "RIGHT"), None),
            ],
            1320,
        )
        q["actions"][-1]["when"]["start"] = 1124
        events = run_caster_stage(load_tables("V079"), q)["events"]
        main = [e for e in events if e.get("target") == "w0-f0-a2-n0"]
        self.assertEqual(
            [(e["kind"], e["frame"]) for e in main if e["kind"] in ("burst_start", "nymph_dark_stack")],
            [("burst_start", 1146), ("nymph_dark_stack", 1146)],
        )
        self.assertEqual(
            Counter(e["source"] for e in main if e["kind"] == "elemental_hp"), {"DARK": 6, "nymph_soul": 6}
        )
        self.assertFalse(any(e["kind"] == "ordinary_hit" for e in main))
        self.assertTrue(any(e["kind"] == "logos_ordinary_hit" for e in events))

    def test_all_nymph_attacks(self):
        for n, kind in enumerate(("nymph_s1_hit", "nymph_s2_primary", "nymph_s3_hit"), 1):
            with self.subTest(skill=n):
                events = run_one("nymph", n)
                self.assertTrue(any(e["kind"] == kind and e["damage_q32"] > 0 for e in events))
                self.assertFalse(any(e["kind"].endswith("_rejected") for e in events))

    def test_lappland_toggle_cost_and_remote_fear(self):
        for n in (1, 2, 3):
            with self.subTest(skill=n):
                events = run_one("whitw2", n, end=2450)
                kinds = Counter(e["kind"] for e in events)
                self.assertEqual(kinds["skill_pressed"], 1)
                self.assertEqual(kinds["skill_rejected"], 0)
                if n == 1:
                    self.assertEqual([e["frame"] for e in events if e["kind"] == "skill_pressed"], [301])
                    self.assertGreater(kinds["remote_funnel_hit"], 0)
                elif n == 2:
                    for k in ("remote_funnel_hit", "fear_return_to_route", "restore_default_mode"):
                        self.assertGreater(kinds[k], 0)
                else:
                    for k in (
                        "release_cruise_wolves",
                        "wolf_attached_hit",
                        "wolf_aura_hit",
                        "fear_checkpoint",
                        "wolves_returned",
                    ):
                        self.assertGreater(kinds[k], 0)
