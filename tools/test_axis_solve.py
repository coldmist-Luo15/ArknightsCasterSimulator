"""针对完整操作而非单局最优动作的选择与冻结验证。"""

import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from arkengine.caster_catalog import MORPHEUS
from tools.axis_compare import compare, read_report
from tools.axis_experiment import BASE, load_study, run_study
from tools.axis_plan import select_batch
from tools.axis_search import (
    acceptance,
    better,
    frontier,
    margins,
    repair_targets,
    simplify,
    unique_options,
    verified,
)
from tools.axis_solve import solve
from tools.axis_tactics import _move, exchange
from tools.eval_seeds import fingerprint
from tools.test_axis_simulation import normal


def batch(*scores):
    rows = []
    for i, hp in enumerate(scores):
        e = dict(instance="a", enemy="b", max_hp=100, hp=hp)
        rows.append(
            dict(
                outcome="win",
                scope_status="observed",
                battle_random_seed=i,
                map_random_seed=i + 100,
                first_leak=e if hp else None,
                leaks=[e] if hp else [],
                rejected=[],
            )
        )
    return dict(stage_id="map", runs=rows, pairs=[[i, i + 100] for i in range(len(rows))], request=normal())


class SearchTest(unittest.TestCase):
    def test_comparable_hp_and_preservation(self):
        a = batch(0, 90, 65)
        self.assertTrue(better(a, batch(0, 75, 65)))
        self.assertFalse(better(a, batch(1, 0, 1)))
        self.assertTrue(better(a, batch(1, 0, 0)))
        b = batch(0, 10, 50)
        self.assertEqual(margins(a, b), 2)
        b["runs"][1]["first_leak"]["instance"] = "another"
        b["runs"][2]["first_leak"]["max_hp"] = 80
        self.assertEqual(margins(a, b), 0)
        self.assertFalse(better(a, b))
        b["runs"][1]["pruned"] = True
        self.assertFalse(verified(b))
        self.assertFalse(better(a, b))
        self.assertIsNone(frontier({"a": a, "b": b}, {"a"}, generated=True))

    def test_faster_clear_must_not_cost_more_or_slow_another_pair(self):
        def group(x, y):
            b = batch(0, 0)
            for r, t in zip(b["runs"], (x, y)):
                r["through_frame"] = t
            return b

        original = group(100, 200)
        self.assertTrue(better(original, group(99, 200)))
        self.assertFalse(better(original, group(101, 150)))
        self.assertFalse(better(original, group(100, None)))
        self.assertFalse(better(original, group(100, 200)))
        early = group(80, 90)
        early["request"]["actions"].append(dict(frame=1))
        self.assertFalse(better(original, early))

    def test_do_not_trade_a_pass_for_an_extra_clean_run(self):
        a, b = batch(90, 90), batch(0, 20)
        b["runs"][1]["outcome"] = "loss"
        self.assertFalse(better(a, b))

    def test_exhausted_life_does_not_favor_leaking_one_boss_instead_of_a_wave(self):
        a, b = batch(80), batch(80)
        a["runs"][0].update(outcome="loss", remaining_life=0, killed_at={"m": 1})
        b["runs"][0].update(outcome="loss", remaining_life=0, killed_at={"m": 1, "n": 6})
        b["runs"][0]["leaks"].append({"instance": "r", "hp": 10})
        self.assertTrue(better(a, b))
        a["runs"][0]["outcome"] = "win"
        self.assertFalse(better(a, b))

    def test_explore_a_partial_rescue_without_adopting_it(self):
        original = batch(0, 10, 30, 40)
        trial = batch(0, 80, 0, 0)
        trial["runs"][1]["outcome"] = "loss"
        pool = {"current": original, "other": trial}
        self.assertIs(frontier(pool, set(), generated=True), trial)
        self.assertFalse(better(original, trial))
        self.assertEqual(repair_targets(original, trial), {(1, 101)})
        self.assertIs(frontier(pool, {"other"}, generated=True), original)
        trial["runs"][1]["unconfirmed"] = ["late"]
        self.assertIs(frontier(pool, set(), generated=True), original)
        self.assertEqual(repair_targets(original, trial), set())

    def test_prioritize_a_lost_pass_before_a_downgraded_clean(self):
        original, trial = batch(0, 0, 35), batch(0, 40, 75)
        trial["runs"][2]["outcome"] = "loss"
        self.assertEqual(repair_targets(original, trial), {(2, 102)})
        trial["runs"][2]["outcome"] = "win"
        self.assertEqual(repair_targets(original, trial), {(1, 101)})
        trial["map_sha256"] = "stale"
        with self.assertRaises(ValueError):
            repair_targets(original, trial)

    def test_never_choose_incomplete_or_mixed_evidence(self):
        a = batch(50)
        for mark in (
            dict(outcome="error"),
            dict(scope_status="conditional"),
            dict(support_only=["x"]),
            dict(unconfirmed=[2]),
            dict(combat_unresolved=True),
            dict(prefix_issue="failed"),
        ):
            b = batch(0)
            b["runs"][0].update(mark)
            self.assertFalse(better(a, b))
        b = batch(0)
        b["runs"][0]["model_version"] = "other"
        with self.assertRaises(ValueError):
            better(a, b)
        q = normal()
        with self.assertRaisesRegex(ValueError, "版本"):
            run_study({}, {BASE: q, "mix": dict(q, squad=[dict(operator_id=MORPHEUS)])}, [(1, 2)])

    def test_new_deployment_chain_keeps_its_history_condition_when_shortened(self):
        q = dict(squad=[dict(operator_id=u) for u in "abc"], actions=[])
        for i, u in enumerate("abc"):
            tests = [dict(type="deployable", actor=u, row=i, col=0)]
            if i:
                tests.append(dict(type="deployed_once", actor="abc"[i - 1]))
            q["actions"].append(dict(kind="deploy", operator_id=u, frame=i, row=i, col=0, when=dict(all=tests)))
        _, result, _ = next(iter(simplify(q, 2, ["a", "c"])))
        self.assertEqual(result["actions"][-1]["when"]["all"][1], dict(type="deployed_once", actor="a"))

    def test_deduplicate_and_respect_member_constraints(self):
        q = dict(squad=[dict(operator_id=u) for u in "abc"], actions=[])
        for i, u in enumerate("abc"):
            tests = [dict(type="deployable", actor=u, row=i, col=0)]
            if i:
                tests.append(dict(type="deployed", actor="abc"[i - 1]))
            q["actions"].append(dict(kind="deploy", operator_id=u, frame=i, row=i, col=0, when=dict(all=tests)))
        old = deepcopy(q)
        choices = list(simplify(q, 2, ["b"]))
        self.assertEqual(len(choices), 2)
        x = choices[-1][1]
        self.assertEqual([u["operator_id"] for u in x["squad"]], ["b", "c"])
        self.assertEqual(len(x["actions"][0]["when"]["all"]), 1)
        self.assertEqual(len(unique_options(choices * 2, {}, 5)), 2)
        self.assertEqual(len(unique_options(choices, {fingerprint(x)}, 5)), 1)
        self.assertEqual(len(unique_options(choices, {}, 0)), 0)
        self.assertEqual(q, old)
        a = _move(q["actions"][1], (7, 8), "LEFT")
        self.assertEqual((a["row"], a["col"]), (7, 8))
        self.assertEqual(a["when"]["all"][0], dict(type="deployable", actor="b", row=7, col=8))
        self.assertEqual(q, old)

    def test_projectile_record_keeps_distinct_stages(self):
        events = [
            dict(frame=1, kind="attack_start", source="X", target="a"),
            dict(frame=2, kind="projectile_release", source="X", target="a"),
            dict(frame=3, kind="projectile_hit", target="a", damage_q32=2 << 32, hp_after_q32=0),
            dict(frame=4, kind="cocktail_start", holder="X", source="b"),
        ]
        log = exchange(events, dict(target="a"))
        self.assertEqual([e["frame"] for e in log["shots"]], [1, 2, 3])
        self.assertEqual(log["shots"][-1]["damage"], 2)
        self.assertEqual(log["incoming"][0]["target"], "X")

    def test_full_counterexample_to_confirmation(self):
        q = normal()
        q["actions"][0]["direction"] = "LEFT"
        before = deepcopy(q)
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "run"
            data = solve(folder, request=q, trials=1, base=14, budget=2, rounds=1, confirm=1, confirm_base=16)
            result = data["versions"]["V079"]
            self.assertEqual(result["status"], "clean")
            self.assertEqual(result["confirmation"]["clean"], 1)
            self.assertEqual(result["new_pairs"]["rescued"], 1)
            self.assertEqual(result["unique"], 2)
            spec, requests, _ = load_study(folder / "V079/step-01/study.json")
            self.assertEqual(len(requests), 2)
            self.assertTrue(spec["milestones"])
            freeze = read_report(folder / "V079/confirmation.json")
            self.assertNotEqual(freeze["pairs"], data["pairs"])
            self.assertFalse(freeze["reuse"])
            self.assertEqual(result["acceptance"]["status"], "clean")
            self.assertEqual(
                read_report(folder / "V079/accepted.json"), read_report(folder / "V079/retained.json")
            )
            # 旧轴带漏通关，新轴失守。保留原先的 comparisons，防止直接采信过期汇总。
            x = deepcopy(freeze)
            baseline, retained = (x["batches"][key] for key in (BASE, "retained"))
            baseline["runs"][0].update(outcome="win", leaks=[{}])
            retained["runs"][0].update(outcome="loss", leaks=[{}])
            judged = acceptance(x, "retained", development_clean=True)
            self.assertEqual(judged["status"], "regression")
            self.assertTrue(judged["regressions"][0]["stage"])
            self.assertFalse(judged["regressions"][0]["clean"])
            self.assertIn("lost_pass", [c["case"] for c in compare(baseline, retained)["review_cases"]])
            retained["runs"][0].pop("replay_sha256")
            self.assertEqual(acceptance(x, "retained", development_clean=True)["status"], "unverified")
            self.assertTrue(freeze["batches"][BASE]["runs"][0]["replay_sha256"])
            with self.assertRaises(ValueError):
                select_batch(freeze)
            self.assertEqual(q, before)
            with self.assertRaises(ValueError):
                solve(folder, request=q)

    def test_single_frozen_against_unseen_streams(self):
        q = normal()
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "audit"
            solve(folder, request=q, trials=1, base=1, rounds=0, confirm=1, confirm_base=2)
            study = read_report(folder / "V079/confirmation.json")
            self.assertEqual(study["purpose"], "validation")
            self.assertEqual(acceptance(study, BASE, development_clean=True)["status"], "clean")
            self.assertEqual(acceptance(study, BASE, development_clean=False)["status"], "partial")
            with self.assertRaises(ValueError):
                acceptance(dict(study, purpose="development"), BASE, development_clean=True)
            self.assertEqual(len(study["batches"]), 1)
            with self.assertRaises(ValueError):
                select_batch(study)
            with self.assertRaises(ValueError):
                solve(
                    Path(tmp) / "bad",
                    request=q,
                    trials=1,
                    base=1,
                    rounds=0,
                    confirm=1,
                    confirm_base=2,
                    exclude=[study],
                )

    def test_reject_injections_and_truncation(self):
        with TemporaryDirectory() as tmp:
            for opt in (dict(end_frame=20), dict(ally_heals=[1]), dict(enemy_target_flags=[1])):
                with self.assertRaises(ValueError):
                    solve(Path(tmp) / "bad", request=dict(normal(), **opt))
            self.assertFalse((Path(tmp) / "bad").exists())
