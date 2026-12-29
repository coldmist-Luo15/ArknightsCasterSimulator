"""真实地图和合成逐局故障。反例只决定下一次开发池与候选，不借用旧结果。"""

import unittest
from copy import deepcopy

from arkengine.caster_catalog import IRIS, MORPHEUS
from tools.axis_draft import draft
from tools.axis_experiment import excluded_pairs
from tools.axis_history import cases, with_reference
from tools.axis_reinforce import reinforce
from tools.eval_seeds import fingerprint
from tools.test_axis_simulation import normal


def old_batch():
    q = normal()
    rows = []
    for i, (outcome, target) in enumerate((("win", "x"), ("win", "x"), ("loss", "y"), ("win", None)), 1):
        leak = dict(instance=target, frame=15) if target else None
        rows.append(
            dict(
                battle_random_seed=i,
                map_random_seed=i + 10,
                stage_id=q["stage_id"],
                outcome=outcome,
                through_frame=100,
                first_leak=leak,
                leaks=[leak] if leak else [],
                rejected=[],
                scope_status="observed",
            )
        )
    return dict(
        format="arkskill.batch.v1",
        stage_id=q["stage_id"],
        engine_revision="old",
        request=q,
        request_sha256=fingerprint(q),
        pairs=[[i, i + 10] for i in range(1, 5)],
        runs=rows,
    )


class TransferTest(unittest.TestCase):
    def setUp(self):
        self.b = old_batch()
        self.by_version = {"V079": [("baseline", normal(), "")]}

    def test_failures_first_and_all_history_excluded(self):
        trial = cases([self.b, self.b], self.by_version, None, [(-1, -11)], 8)
        self.assertEqual([x["index"] for x in trial["selected"]], [3, 2])
        self.assertEqual(len(trial["retired"]), 4)
        solve = dict(format="arkskill.solve.v1", pairs=[[1, 11]], history=trial)
        self.assertEqual(excluded_pairs(solve), excluded_pairs(self.b))
        self.assertEqual(len(cases([self.b], self.by_version, None, [], 1)["selected"]), 1)

    def test_prioritize_regression_in_current_start_and_then_other_failures(self):
        baseline = deepcopy(self.b)
        baseline["request"]["actions"][0]["frame"] += 6
        baseline["request_sha256"] = fingerprint(baseline["request"])
        baseline["runs"][1].update(leaks=[], first_leak=None)
        study = dict(
            format="arkskill.study.v1",
            engine_revision="old",
            completed=["baseline", "retained"],
            batches={"baseline": baseline, "retained": self.b},
            pairs=self.b["pairs"],
        )
        before = deepcopy(study)
        v = cases([study], self.by_version, None, [], 2)
        self.assertEqual([(r["index"], r["regression"]) for r in v["selected"]], [(2, True), (3, False)])
        self.assertEqual(study, before)
        v = cases([study], self.by_version, None, [(2, 12)], 2)
        self.assertEqual([r["index"] for r in v["selected"]], [3, 1])

    def test_protect_lost_clean_even_behind_earlier_leaky_wins(self):
        baseline = deepcopy(self.b)
        baseline["request"]["actions"][0]["frame"] += 1
        baseline["request_sha256"] = fingerprint(baseline["request"])
        baseline["runs"][1].update(leaks=[], first_leak=None)
        for row in self.b["runs"][:2]:
            row["outcome"] = "loss"
        trial = dict(
            format="arkskill.study.v1",
            engine_revision="old",
            completed=["baseline", "retained"],
            batches={"baseline": baseline, "retained": self.b},
            pairs=self.b["pairs"],
        )
        sample = cases([trial], self.by_version, None, [], 1)
        self.assertEqual([x["index"] for x in sample["selected"]], [2])
        self.assertEqual(len(sample["retired"]), 4)
        skipped = cases([trial], self.by_version, None, [(2, 12)], 1)
        self.assertEqual([x["index"] for x in skipped["selected"]], [1])

    def test_exclude_only_is_transitive_and_never_added_to_development(self):
        source = dict(
            format="arkskill.solve.v1",
            pairs=[[7, 13]],
            history={"retired": [[9, 19]]},
            versions={"V079": {"confirmation_pairs": [[21, 32]]}},
        )
        sample = cases([], self.by_version, None, [], 3, exclude=[source])
        self.assertEqual(sample["selected"], [])
        self.assertEqual(sample["excluded"][0]["streams"], 3)
        later = dict(format="arkskill.solve.v1", pairs=[[1, 2]], history=sample)
        self.assertTrue(excluded_pairs(later) > excluded_pairs(source))

    def test_do_not_import_unknown_conditions(self):
        for patch in (
            dict(map_sha256="other"),
            dict(early_stopped=True),
            dict(pruned_count=1),
            dict(engine_revision=None),
            dict(request_sha256="edited"),
        ):
            with self.assertRaises(ValueError):
                cases([dict(self.b, **patch)], self.by_version, None, [], 1)
        study = dict(
            format="arkskill.study.v1",
            completed=["baseline", "other"],
            batches={"baseline": self.b},
            pairs=self.b["pairs"],
        )
        with self.assertRaises(ValueError):
            cases([study], self.by_version, None, [], 1)
        self.b["runs"][1]["scope_status"] = "conditional"
        with self.assertRaises(ValueError):
            cases([self.b], self.by_version, None, [], 1)


class RescueTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = {}
        roster = [
            dict(operator_id=MORPHEUS, skill=3, module="uniequip_002_morphs"),
            dict(operator_id=IRIS, skill=2, module="uniequip_002_iris"),
        ]
        data = draft("sub_05-1-2", pool=roster, required=[MORPHEUS], limit=1, context=cls.ctx)
        base = data["plans"][0]["request"]
        cls.q = dict(
            base,
            squad=[next(bank[0].pick for bank in cls.ctx["banks"] if bank[0].uid == MORPHEUS)],
            actions=[dict(kind="deploy", operator_id=MORPHEUS, frame=271, row=5, col=4, direction="RIGHT")],
        )
        rows = []
        for i in (1, 2):
            leak = dict(
                instance=f"w0-f5-a{i}-n0", enemy="enemy_1039_breakr_2", hp=1500, max_hp=5000, frame=5700
            )
            rows.append(dict(first_leak=leak, leaks=[leak]))
        cls.batch = dict(request=cls.q, runs=rows)
        cls.starts = {"V080": [("lineup", base, "")]}

    def test_reference_replayed_first_and_constrained(self):
        starts = with_reference(self.q, self.starts, self.ctx, required=[MORPHEUS], minimum=1)
        self.assertEqual(starts["V080"][0][1], self.q)
        self.assertEqual(len(self.starts["V080"]), 1)
        for q, required, minimum in (
            (self.q, [IRIS], 1),
            (self.q, [], 2),
            (dict(self.q, stage_id="other"), [], 1),
            (dict(self.q, actions=[]), [], 1),
        ):
            with self.assertRaises(ValueError):
                with_reference(q, self.starts, self.ctx, required=required, minimum=minimum)

    def test_reference_allows_local_names_and_implicit_clocks_but_not_loadout_changes(self):
        from tools.axis_batch import Runner
        from tools.axis_history import _same_environment

        ref = normal()
        before = deepcopy(ref)
        ctx = {}
        doc = draft(ref["stage_id"], context=ctx, limit=1)
        starts = {"V079": [("choice", doc["plans"][0]["request"], "")]}
        result = with_reference(ref, starts, ctx, required=[IRIS], minimum=1)["V079"][0][1]
        self.assertEqual(ref, before)
        self.assertEqual(result["actions"], ref["actions"])
        self.assertEqual(result["squad"][0]["operator_id"], IRIS)
        self.assertTrue(_same_environment(ref, result, None))
        self.assertFalse(_same_environment(ref, result, "external"))
        self.assertFalse(_same_environment(dict(ref, clock={"fragment_start_frame": 721}), result, None))
        a, b = (Runner(q).run(1, (17, 51)) for q in (ref, result))
        self.assertEqual(a["outcome"], "win")
        self.assertEqual((a["through_frame"], a["leaks"]), (b["through_frame"], b["leaks"]))
        for addition in (dict(level=1), dict(extra="unexpected"), dict(operator_id=IRIS)):
            q = deepcopy(ref)
            q["squad"][0].update(addition)
            with self.assertRaises(ValueError):
                with_reference(q, starts, ctx, required=[], minimum=1)

    def test_cover_both_paths_without_mutating_prior_inputs(self):
        old = deepcopy(self.batch)
        options = reinforce(self.batch, self.ctx)
        self.assertEqual(self.batch, old)
        _, q, why = options[0]
        self.assertIn("w0-f5-a1-n0", why)
        self.assertIn("w0-f5-a2-n0", why)
        self.assertEqual(q["actions"][0], self.q["actions"][0])
        a = q["actions"][1]
        self.assertEqual((a["operator_id"], a["row"], a["col"], a["direction"]), (IRIS, 5, 7, "LEFT"))
        self.assertEqual(a["when"]["all"][0]["type"], "deployable")
        self.assertEqual(a["when"]["start"], 4560)
        for key in ("max_operators", "slots"):
            self.assertFalse(reinforce(self.batch, dict(self.ctx, **{key: 1})))
        self.assertFalse(reinforce(dict(self.batch, runs=[dict(leaks=[])]), self.ctx))
