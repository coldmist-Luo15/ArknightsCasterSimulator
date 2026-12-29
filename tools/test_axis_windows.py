import unittest
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

from tools.axis_capabilities import RECAL
from tools.axis_document import load_document
from tools.axis_draft import MODEL, default_pool, draft, potential_windows, stations
from tools.axis_motion import refine
from tools.axis_openers import first_cluster
from tools.axis_routes import threats
from tools.axis_windows import first_charge, select_windows, skill_windows
from tools.eval_seeds import read_json
from tools.placement_prior import BattleMap, load_tables

DATA = Path(__file__).parent / "fixtures/recal/seed-replay.json"


class Timing(unittest.TestCase):
    def test_first_deployment_bonus_is_not_applied_to_later_cycles(self):
        from arkengine.caster_catalog import PURGATORY
        from arkengine.eyja_aura import EYJA
        from tools.placement_prior import load_profile

        for uid, slot, delay in [(PURGATORY, 1, 0), (EYJA, 3, 450)]:
            pick = next(v for v in default_pool() if v["operator_id"] == uid and v["skill"] == slot)
            card = load_profile(load_tables("V079"), pick)
            site = SimpleNamespace(card=card, base={(1, 1)}, active={(1, 1)})
            station = SimpleNamespace(uid=uid, pick=pick, site=site)
            self.assertEqual(first_charge(station), delay)
            self.assertEqual(first_charge(station, returning=True), 1200 if uid == PURGATORY else delay)
            tasks = [
                SimpleNamespace(weight=1, key=str(f), name="甲", due=f + 600, path=[((1, 1), f, f + 580)])
                for f in (100, 5000)
            ]
            first, second = skill_windows(station, 100, tasks, strategy="early")
            self.assertEqual(first["ready_est"], 100 + delay)
            data = card["skill_row"]
            self.assertEqual(
                second["ready_est"], first["at_est"] + int(30 * (data["duration"] + data["spData"]["spCost"]))
            )
            self.assertEqual(first["action"]["when"]["all"][0], dict(type="sp_ready", actor=uid))

    def test_multiwindow_reserve_and_deadline(self):
        def event(at, hp):
            return (at, SimpleNamespace(weight=hp), None)

        rows = [event(10, 1), event(100, 7), event(340, 1), event(520, 9)]
        self.assertEqual(select_windows(rows, 30, 300), [rows[1], rows[3]])
        self.assertEqual(select_windows(rows, 30, None), [rows[3]])
        self.assertEqual(select_windows(rows, 30, 300, force_first=True), [rows[0], rows[3]])
        self.assertEqual(select_windows([], 30, None), [])

    def test_contact_timeline_and_unchanged_model_inputs(self):
        for stage, n, first, nominal in (
            ("main_00-04", 24, 780, True),
            ("main_01-07", 41, 905, False),
            ("main_02-02", 51, 440, True),
            (RECAL, 64, 1331, False),
        ):
            setup = {"recal_rune_ids": read_json(DATA)["recal_rune_ids"]} if stage == RECAL else {}
            b = BattleMap(stage, setup)
            prior = deepcopy((b.global_features, b.occupancy, b.exposure))
            refine(b, load_tables("V079"))
            self.assertEqual((b.global_features, b.occupancy, b.exposure), prior)
            self.assertEqual(len(b.projected), n)
            self.assertIs(bool(b.nominal), nominal)
            self.assertEqual(min(v[-1][2] for v in b.trajectories.values()), first)
            for path in b.trajectories.values():
                self.assertTrue(all(left[2] <= right[1] for left, right in zip(path, path[1:])))
            tasks = threats(b)
            self.assertEqual(tasks[first_cluster(tasks)[0]].due, first)

    def test_phalanx_windows_have_no_idle_contact(self):
        b = BattleMap("main_01-07")
        refine(b, load_tables("V079"))
        t = threats(b)
        pick = next(p for p in default_pool() if p["operator_id"] == "char_426_billro" and p["skill"] == 3)
        p = stations(b, t, pick, read_json(MODEL)["placement"])[0]
        self.assertTrue(any(p.spans))
        self.assertFalse(any(potential_windows(p, 999999, t)))
        windows = potential_windows(p, 0, t)
        self.assertTrue(any(windows))
        self.assertLess(
            sum(end - lo for row in windows for _, lo, end in row),
            sum(end - lo for row in p.spans for _, lo, end in row),
        )

    def test_recal_explicit_rules_only_and_legal_profiles(self):
        with self.assertRaisesRegex(ValueError, "recal_rune_ids"):
            draft(RECAL)
        rules = read_json(DATA)["recal_rune_ids"]
        pool = [p for p in default_pool(RECAL) if p["operator_id"] in ("char_4133_logos", "char_180_amgoat")]
        built = draft(RECAL, pool=pool, recal_rune_ids=rules, max_operators=2, min_operators=2, limit=2)
        self.assertEqual(len(built["tasks"]), 64)
        self.assertEqual(built["slots"], 9)
        for plan in built["plans"]:
            q = plan["request"]
            self.assertEqual(q["recal_rune_ids"], rules)
            self.assertEqual(len(q["squad"]), 2)
            load_document(q)
            actors = {x["operator_id"] for x in q["squad"]}
            self.assertEqual(actors, {"char_4133_logos", "char_180_amgoat"})
            for actor in actors:
                casts = [a for a in q["actions"] if a["operator_id"] == actor and a["kind"] == "skill"]
                self.assertGreater(len(casts), 1)
                self.assertTrue(all(a["when"]["all"][0]["type"] == "sp_ready" for a in casts))
