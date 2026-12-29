"""分路、首发避险与重复阵容的可复现实例。"""

import unittest
from types import SimpleNamespace

from arkengine.caster_catalog import HAZE, IRIS, MORPHEUS
from arkengine.eyja_aura import EYJA
from tools.axis_draft import draft
from tools.axis_motion import refine
from tools.axis_native import combat_version
from tools.axis_openers import first_exposure
from tools.axis_routes import threats
from tools.axis_search_log import preflight
from tools.placement_prior import BattleMap, load_tables


class OpeningTests(unittest.TestCase):
    def test_overlap_counts_each_shooter_and_never_the_deploy_frame(self):
        s = SimpleNamespace(incoming=(("a", 1, 11), ("b", 8, 16), ("c", 18, 20)))
        frames, first = first_exposure(s, 6, 14)
        self.assertEqual(frames, 4 + 6)
        self.assertEqual(first, dict(source="a", start=7, until=11))
        self.assertEqual(first_exposure(s, 15, 18), (0, None))

    def test_mixed_shooter_gets_risk_and_safe_starts_a_trial(self):
        d = draft("act28side_ex05")
        shots = [t for t in d["tasks"] if t["enemy"] == "enemy_1359_ekulsr_2"]
        self.assertTrue(shots and all(t["ranged"] for t in shots))
        self.assertFalse(any(t["ranged"] for t in d["tasks"] if "mrfly" in t["enemy"]))
        old = [p for p in d["plans"] if combat_version(p["request"]) == "V079"]
        self.assertEqual(len(old), 5)
        first = old[0]["people"][0]
        self.assertEqual(first["operator_id"], IRIS)
        self.assertEqual(first["tile"], "B4")
        self.assertEqual(first["first_threat_est"]["start"], first["frame_est"] + 1)
        self.assertIn(first["first_threat_est"]["source"], {x["instance"] for x in shots})
        self.assertTrue(
            any(not p["people"][0]["early_exposure_est"] and p["people"][0]["operator_id"] != IRIS for p in old)
        )
        log = preflight(d, list(range(len(d["plans"]))))
        self.assertIn("已成功部署过", log)
        self.assertIn(first["first_threat_est"]["source"] + " 射程", log)

    def test_two_lives_add_pressure_but_not_kill_count(self):
        board = BattleMap("act28side_ex08")
        refine(board, load_tables("V079"))
        (boss,) = [t for t in threats(board) if t.enemy == "enemy_1546_cliff"]
        self.assertEqual((boss.hp, boss.total_hp, boss.pools), (65000, 130000, 2))
        self.assertEqual(board.global_features[3], 130000)
        self.assertEqual(boss.description()["total_hp"], boss.total_hp)

    def test_repeat_of_the_same_early_card_does_not_crowd_every_team(self):
        plans = draft("main_04-02")["plans"]
        (alt,) = [f for f in plans if f["strategy"] == "alternate"]
        self.assertEqual(combat_version(alt["request"]), "V079")
        self.assertNotIn(EYJA, {p["operator_id"] for p in alt["people"]})
        # A forced card never becomes a candidate for exclusion.
        for p in draft("main_04-02", required=[EYJA], excluded=[MORPHEUS])["plans"]:
            self.assertIn(EYJA, {u["operator_id"] for u in p["people"]})

    def test_two_gates_share_one_shooting_clock_and_use_deck_bonus(self):
        d = draft("main_05-09", required=[MORPHEUS])
        (split,) = [p for p in d["plans"] if p["strategy"] == "gates"]
        a, b = split["gate_estimates"]
        self.assertEqual((a["actor"], b["actor"]), (HAZE, HAZE))
        self.assertEqual(a["goal"], b["goal"])
        self.assertLess(max(a["attacks_est"]), min(b["attacks_est"]))
        self.assertEqual({p["operator_id"] for p in split["people"]}, {MORPHEUS, HAZE, EYJA})
        self.assertLess(a["damage_est"], a["hp"])
        self.assertGreaterEqual(a["with_bonus_est"], a["hp"])
        self.assertAlmostEqual(a["deck_bonus"], 0.24)
        self.assertEqual(
            [a["when"]["all"][-1]["type"] for a in split["request"]["actions"] if a["kind"] == "deploy"],
            ["deployable", "deployed_once", "deployed_once"],
        )
