"""Ordinary teams must read the live field and complete both boss phases."""

import unittest
from collections import Counter
from copy import deepcopy

from arkengine.area_caster_skills import APHRIS
from arkengine.caster_catalog import MORPHEUS
from arkengine.caster_stage import run_caster_stage
from tools.axis_compare import clean, settled
from tools.axis_document import load_document
from tools.axis_draft import default_pool, draft
from tools.axis_native import NativeMap
from tools.axis_returns import return_options
from tools.axis_review import ReplayRunner
from tools.axis_solve import audit_options
from tools.placement_prior import load_tables

STAGE = "act28side_ex08"


class OrdinaryRelayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.context = {}
        plans = draft(STAGE, max_operators=2, limit=3, context=cls.context)["plans"]
        cls.q = next(p["request"] for p in plans if p["strategy"] == "intercept" and len(p["people"]) == 2)
        cls.solo = next(p["request"] for p in plans if p["strategy"] == "relay")

    def test_actual_death_proposes_an_armed_second_deployment(self):
        q = audit_options(self.q)
        self.assertEqual([p["operator_id"] for p in q["squad"]], [MORPHEUS, APHRIS])
        self.assertNotIn("end_frame", q)
        seeds = (858496929, 1995705883)
        runner = ReplayRunner(q, [], digest=True)
        before = runner.run(0, seeds)
        self.assertTrue(settled(before))
        self.assertFalse(clean(before))
        self.assertEqual(before["field"]["departures"][-1]["actor"], MORPHEUS)
        original = deepcopy(q)
        options = return_options({"request": q, "runs": [before]}, self.context)
        self.assertEqual(q, original)
        second = next(req for name, req, _ in options if name == "return_relay_protect")
        self.assertFalse(return_options({"request": second, "runs": [before]}, self.context))
        runner = ReplayRunner(audit_options(second), [], digest=True)
        result = runner.run(0, seeds)
        self.assertTrue(settled(result) and clean(result))
        self.assertFalse(result["support_only"] or result["unconfirmed"] or result["rejected"])
        self.assertEqual(len(result["killed_at"]), len(self.context["tasks"]))
        self.assertEqual(set(result["receipt_counts"]), {"已执行"})
        events = runner.report["events"]
        counts = Counter(e["kind"] for e in events)
        self.assertGreater(counts["relay_extra_impact"], 0)
        self.assertGreater(counts["kalton_spawn"], 0)
        relays = [e["relay"] for e in runner.report["events"] if e["kind"] == "relay_deploy"]
        self.assertEqual(relays[:3], ["beam1_1", "beam1_2", "beam1_3"])
        self.assertEqual(relays[-3:], ["return_1", "return_2", "return_3"])
        self.assertEqual(len(set(relays)), len(relays))
        self.assertEqual(counts["cliff_first_down"], 1)
        first = next(e for e in events if e["kind"] == "cliff_first_down")
        self.assertGreater(result["killed_at"]["w0-f1-a7-n0"], first["frame"])
        self.assertLess(result["killed_at"]["w1-f0-a1-n0"], before["field"]["departures"][-1]["frame"])

    def test_catch_a_late_escape_only_after_two_confirmed_rounds(self):
        from pathlib import Path

        from tools.axis_compare import read_report

        archive = Path(__file__).resolve().parents[1] / "runs/2026-12-30-wave-planning"
        study = read_report(archive / "tail-development.json.gz")
        baseline = study["batches"]["baseline"]
        (case,) = [r for r in baseline["runs"] if r["first_leak"]]
        paths = case["field"]["escape_path"]
        self.assertEqual(paths["target"], case["first_leak"]["instance"])
        self.assertIn([[1, 8], 15843, 17239], paths["spans"])
        q = baseline["request"]
        options = return_options(dict(request=q, runs=[case]), self.context)
        third = next(v for name, v, _ in options if name == "return_relay_cover")
        self.assertEqual(third["actions"][: len(q["actions"])], q["actions"])
        deploy, press, relay = third["actions"][len(q["actions"]) :]
        self.assertIn(dict(type="enemy_hp", target=paths["target"], value=100), deploy["when"]["all"])
        for a, n in ((deploy, 2), (press, 3), (relay, 3)):
            self.assertIn(dict(type="deployment_is", actor=APHRIS, value=n), a["when"]["all"])
        self.assertEqual((deploy["row"], deploy["col"], relay["relay"]), (1, 1, "return3_1"))
        self.assertEqual(audit_options(third), study["batches"]["tail"]["request"])
        # A plan for a second deployment is not evidence it happened.
        incomplete = deepcopy(case)
        incomplete["field"]["orders"] = [o for o in incomplete["field"]["orders"] if o["frame"] < 7504]
        self.assertFalse(return_options(dict(request=q, runs=[incomplete]), self.context))
        manual = deepcopy(q)
        manual["actions"][19].pop("when")
        self.assertFalse(return_options(dict(request=manual, runs=[case]), self.context))

    def test_resume_a_caster_in_a_relay_team_after_an_early_loss(self):
        from pathlib import Path

        from tools.axis_aphris import _fixed_peers
        from tools.axis_compare import read_report

        archive = Path(__file__).resolve().parents[1] / "runs/2026-12-30-wave-planning"
        batches = read_report(archive / "resume-development.json.gz")["batches"]
        base = batches["baseline"]
        (case,) = [r for r in base["runs"] if r["first_leak"]]
        q = base["request"]
        (option,) = return_options(base, self.context)
        name, changed, _ = option
        self.assertEqual(name, "return_resume_" + MORPHEUS)
        self.assertEqual(changed, batches["resume"]["request"])
        (deploy,) = [a for a in changed["actions"] if a not in q["actions"]]
        self.assertEqual((deploy["frame"], deploy["row"], deploy["col"]), (3922, 3, 2))
        self.assertEqual(deploy["when"]["end"], case["first_leak"]["frame"] - 212)
        self.assertIn(dict(type="deployment_is", actor=MORPHEUS, value=1), deploy["when"]["all"])
        deps = [a for a in changed["actions"] if a["kind"] == "deploy"]
        self.assertTrue(_fixed_peers(deps, q["squad"]))
        deploy["direction"] = "LEFT"
        self.assertFalse(_fixed_peers(deps, q["squad"]))
        for manual in (True, False):
            bad = deepcopy(dict(request=q, runs=[case]))
            if manual:
                bad["request"]["actions"][1].pop("when")
            else:
                bad["runs"][0]["field"]["orders"][0]["receipt"] = "待核"
            self.assertFalse(return_options(bad, self.context))

    def test_wait_for_the_normal_kill_then_check_life_again_before_casting(self):
        from pathlib import Path

        from tools.axis_compare import read_report

        archive = Path(__file__).resolve().parents[1] / "runs/2026-12-30-wave-planning"
        batches = read_report(archive / "guard-development.json.gz")["batches"]
        base, guard = batches["baseline"], batches["guard"]
        options = return_options(base, self.context)
        name, plan, _ = options[0]
        self.assertEqual(name, "return_relay_pending")
        self.assertEqual(plan, guard["request"])
        follow = [a for a in plan["actions"] if a not in base["request"]["actions"]]
        deploy, skill, relay = follow
        (case,) = [r for r in base["runs"] if r["first_leak"]]
        key = case["first_leak"]["instance"]
        last = max(r["killed_at"].get(key, 0) for r in base["runs"])
        self.assertEqual(deploy["when"]["start"], last + 1)
        for order in (deploy, skill, relay):
            self.assertIn(dict(type="enemy_hp", target=key, value=100), order["when"]["all"])
        for before, after in zip(base["runs"], guard["runs"], strict=True):
            self.assertTrue(clean(after) and settled(after))
            if before["first_leak"]:
                self.assertEqual(after["receipt_counts"]["已执行"], before["receipt_counts"]["已执行"] + 1)
                self.assertLess(after["killed_at"][key], skill["frame"])
            else:
                self.assertEqual(before["killed_at"], after["killed_at"])
                self.assertEqual(before["receipt_counts"], after["receipt_counts"])

    def test_live_board_and_input_receipts_use_the_relay_identity(self):
        q = deepcopy(self.solo)
        q["actions"] = q["actions"][:5]
        board = NativeMap(q)
        first = next(a for a in q["actions"] if a["kind"] == "relay_deploy")
        view = board.view(first["frame"] + 100, (first["row"], first["col"]))
        keys = {p.key for p in view.pieces if p.owner == APHRIS}
        self.assertIn(first["relay"], keys)
        self.assertTrue(
            any(c.kind == "relay_withdraw" and c.extra["relay"] == first["relay"] for c in view.choices)
        )
        a = dict(first, frame=1)
        b = dict(a, relay="next")
        events = [
            dict(kind="relay_deploy", relay="next", frame=1, operator_id=APHRIS),
            dict(
                kind="relay_deploy_rejected",
                relay=a["relay"],
                frame=1,
                reason="tile_occupied",
                operator_id=APHRIS,
            ),
        ]
        got = board._receipts([(0, a), (1, b)], events, 1)
        self.assertIn("拒绝", got[0])
        self.assertEqual(got[1], "已执行")

    def test_channel_from_ready_uses_ordinary_scene(self):
        pool = [p for p in default_pool(STAGE) if p["operator_id"] == APHRIS and p["skill"] == 2]
        q = next(
            p["request"]
            for p in draft(STAGE, pool=pool, max_operators=1, limit=3)["plans"]
            if p["strategy"] == "relay"
        )
        load_document(q)
        report = run_caster_stage(load_tables("V079"), dict(q, end_frame=1800))
        counts = Counter(e["kind"] for e in report["events"])
        self.assertGreater(counts["channel_hit"], 0)
        self.assertGreater(counts["relay_deploy"], 0)
        self.assertGreater(counts["heat_vent_pulse"], 0)


if __name__ == "__main__":
    unittest.main()
