"""合约计分、开局交接和修复的整局回归。"""

import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from arkengine.arclight_scene import STAR
from tools.axis_compare import settled
from tools.axis_solve import audit_options
from tools.contract_handoff import openings
from tools.contract_replay import (
    casualty,
    compare,
    objective_counts,
    qualifies,
    summarize,
)
from tools.contract_rescue import prepare_rescue
from tools.contract_search import (
    change_selection,
    neighbors,
    prepare,
    prepare_handoff,
    rules_for,
    search,
)
from tools.eval_seeds import fingerprint, read_json
from tools.rolling_checkpoints import engine_revision

INPUTS = Path(__file__).resolve().parents[1] / "runs/2026-12-30-contract-search/inputs"


class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.arc = read_json(INPUTS / "arc-881.json")
        cls.opening = read_json(INPUTS / "arc-261.json")
        cls.dimo = read_json(INPUTS / "dimo-D22.json")
        cls.plan, cls.requests = prepare(cls.arc, budget=4)
        cls.hard = cls.requests[next(c["key"] for c in cls.plan["candidates"] if c["added"] == "gx_lyengs_2")]

    def test_both_trees_have_real_gains_and_validate_all_moves(self):
        for base in (self.arc, self.dimo):
            before = fingerprint(base)
            rules = rules_for(base)
            total = rules.selection(base)[1]["score"]
            cases = neighbors(base, exchanges=True, sidegrades=True)
            self.assertTrue(any(c["gain"] == 0 for c in cases))
            self.assertTrue(any(c["gain"] > 0 for c in cases))
            self.assertTrue(any(c["forced"] for c in cases))
            self.assertEqual(len(cases), len({tuple(c["ids"]) for c in cases}))
            for case in cases:
                q = change_selection(base, case["ids"])
                self.assertEqual(rules.selection(q)[1]["score"], total + case["gain"])
                self.assertEqual(case["gain"], case["bonus_delta"] + case["node_delta"])
                self.assertFalse(set(case["removed"]) & set(case["ids"]))
                self.assertEqual(q["squad"], base["squad"])
                self.assertEqual(q["actions"], base["actions"])
            self.assertEqual(fingerprint(base), before)
        self.assertEqual(self.plan["score"], 815)
        self.assertEqual(sorted(x["score"] for x in self.plan["candidates"]), [825, 825, 830, 835])
        self.assertEqual(len(self.requests), 5)

    def test_joint_runes_recheck_paths_mutual_exclusion_and_pack_bonus(self):
        additions = ("enemy_magical_reduction_1", "enemy_magical_reduction_2", "gx_lyengs_2")
        before = fingerprint(self.arc)
        cases = neighbors(self.arc, combine=additions, exchanges=True)
        self.assertEqual(len(cases), 584)
        self.assertEqual(len({tuple(row["ids"]) for row in cases}), len(cases))
        self.assertEqual({len(row["additions"]) for row in cases}, {2, 3})
        self.assertEqual({len(row["removed"]) for row in cases}, {0, 1, 2})
        self.assertEqual(max(row["score"] for row in cases), 860)
        self.assertTrue(any(row["bonus_delta"] < 0 for row in cases))
        rules = rules_for(self.arc)
        for row in cases:
            self.assertLessEqual(set(row["additions"]), set(additions))
            self.assertEqual(set(row["ids"]) - set(self.arc["crisis_rune_ids"]), set(row["additions"]))
            self.assertEqual(set(self.arc["crisis_rune_ids"]) - set(row["ids"]), set(row["removed"]))
            _, actual = rules.selection(change_selection(self.arc, row["ids"]))
            self.assertGreater(row["gain"], 0)
            self.assertEqual(row["gain"], row["node_delta"] + row["bonus_delta"])
            self.assertEqual(row["score"], actual["score"])
        plan, trials = prepare(self.arc, combine=additions[::-1], budget=2)
        self.assertEqual(len(trials), 3)
        self.assertEqual(plan["candidates"][0]["ids"], cases[0]["ids"])
        for q in trials.values():
            self.assertEqual(q["squad"], self.arc["squad"])
            self.assertEqual(q["actions"], self.arc["actions"])
        self.assertEqual(fingerprint(self.arc), before)
        self.assertEqual(neighbors(self.arc, combine=("global_squadnum_1", "global_squadnum_2")), [])
        for wrong in (
            "xy",
            additions[:1],
            additions[:1] * 2,
            (*additions, "unknown"),
            (*additions, "enemy_atk_1"),
        ):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                neighbors(self.arc, combine=wrong)

    def test_blocked_squads_and_invalid_inputs(self):
        report, requests = prepare(self.dimo, budget=20, sidegrades=True)
        blocked = [c for c in report["candidates"] if c["status"] == "blocked"]
        self.assertTrue(blocked)
        self.assertTrue(any("7" in c["reason"] for c in blocked))
        self.assertEqual(len(requests), 1 + sum(c["status"] == "ready" for c in report["candidates"]))
        with self.assertRaises(ValueError):
            rules_for(dict(stage_id="hard_05-01"))
        with self.assertRaises(ValueError):
            prepare(dict(self.arc, end_frame=700))
        with self.assertRaises(ValueError):
            prepare(self.arc, budget=0)

    def test_replay_and_actual_score_gate(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "search"
            result = search(self.arc, path, workers=1, budget=1, no_deaths=True)
            self.assertEqual(result["highest_won_score"], 815)
            row = result["results"]["baseline"]["runs"][0]
            self.assertTrue(settled(row))
            self.assertEqual(row["objectives"]["killed"], 42)
            self.assertEqual(row["objectives"]["extra_killed"], 12)
            self.assertEqual(row["hud_count"], {"processed": 42, "total": 42})
            self.assertTrue(qualifies(row, 815, no_deaths=True))
            self.assertFalse(qualifies(row, 825))
            for patch in [
                dict(defeats=[{}]),
                dict(rejected=[{}]),
                dict(pruned=True),
                dict(leaks=[{}]),
                dict(stop="end_frame"),
                dict(scope_status="unconfirmed"),
                dict(objectives={"killed": 41, "planned": 42}),
            ]:
                self.assertFalse(qualifies(dict(row, **patch), 815, no_deaths=True))
            first = result["results"]["trial_001"]["runs"][0]
            self.assertFalse(first["credited"])
            self.assertEqual(first["rejected"][0]["frame"], 360)
            self.assertIsNotNone(first["first_change"])
            self.assertTrue((path / "search_log.md").exists())
            base = read_json(path / "baseline.json")
            trial = read_json(path / "trial_001.json")
            with self.assertRaises(ValueError):
                compare(
                    result["plan"],
                    dict(baseline=base, trial_001=dict(trial, actions=[])),
                    workers=1,
                    checkpoints=path / "c.jsonl",
                )
            with self.assertRaises(FileExistsError):
                search(self.arc, path, budget=1, plan_only=True)
            with self.assertRaises(ValueError):
                search(self.arc, path, pairs=[(1, 2), (1, 2)], plan_only=True)

    def test_provenance_and_no_per_seed_cherry_picking(self):
        report = summarize(
            dict(
                baseline=[dict(credited=True), dict(credited=False)],
                other=[dict(credited=False), dict(credited=True)],
            ),
            dict(baseline=815, other=825),
        )
        self.assertEqual(report["results"]["other"]["credited"], 1)
        self.assertEqual(report["results"]["baseline"]["credited"], 1)
        schedule = [
            dict(kind="spawn", instance_id=k, enemy_key=v) for k, v in (("a", "e"), ("b", "e"), ("s", STAR))
        ]
        events = [dict(kind="spawn", target=k) for k in ("a", "b", "s", "add")] + [
            dict(kind="enemy_killed", target="a"),
            dict(kind="enemy_escaped", target="b"),
            dict(kind="enemy_killed", target="add"),
        ]
        counts = objective_counts(events, schedule, dict(processed=2, total=2))
        self.assertEqual([counts[k] for k in ("killed", "escaped", "extra_killed")], [1, 1, 1])
        with self.assertRaises(ValueError):
            objective_counts(events, schedule, dict(processed=1, total=2))

    def test_progress_alignment_and_conditions(self):
        plan, q = prepare_handoff(self.hard, self.opening, budget=12)
        times = {(c["frame"], c["target_frame"]) for c in plan["candidates"]}
        self.assertIn((3715, 3880), times)
        self.assertNotIn((2080, 2080), times)
        self.assertFalse(any(c["status"] == "blocked" for c in plan["candidates"]))
        self.assertTrue(any(c["guarded"] for c in plan["candidates"]))
        for v in q.values():
            self.assertEqual(v["squad"], q["baseline"]["squad"])
            self.assertEqual(len(v["actions"]), len(self.hard["actions"]))
            by_actor = lambda seq: {
                uid: [a.get("kind", "deploy") for a in seq if a["operator_id"] == uid]
                for uid in {x["operator_id"] for x in seq}
            }
            self.assertEqual(by_actor(v["actions"]), by_actor(self.hard["actions"]))
            for a in v["actions"]:
                if "when" in a:
                    self.assertNotIn(a["kind"], ("relay_deploy", "relay_withdraw", "chant_stop"))
                    self.assertGreaterEqual(a["when"].get("end", a["frame"]), a["frame"])
        with self.assertRaises(ValueError):
            list(openings(self.arc, self.opening))
        altered = deepcopy(self.opening)
        altered["actions"][0]["when"] = dict(all=[dict(type="dp", value=35)])
        with self.assertRaises(ValueError):
            list(openings(self.hard, altered))

    def test_lethal_hit_and_linked_retiming(self):
        q = audit_options(self.arc)
        idx = next(i for i, a in enumerate(q["actions"]) if a.get("kind") == "relay_deploy")
        uid = q["actions"][idx]["operator_id"]
        at = next(a["frame"] for a in q["actions"] if a["operator_id"] == uid)
        events = [
            dict(kind="enemy_attack_start", source="s", targets=[uid], frame=at + 10, release_frame=at + 12),
            dict(kind="cross_beam_hit", operator_id=uid, source="c", damage=40, hp_after=0, frame=at + 21),
            dict(kind="operator_defeated", operator_id=uid, frame=at + 21),
        ]
        first = casualty(events)
        self.assertEqual(first["lethal_hit"]["source"], "c")
        self.assertEqual(first["recent_locks"][0]["source"], "s")
        history = dict(
            plan=dict(
                stage_id=q["stage_id"],
                engine_revision=engine_revision(),
                hashes=dict(baseline=fingerprint(q)),
            ),
            results=dict(baseline=dict(selected_score=815, runs=[dict(first_casualty=first)])),
        )
        plan, qs = prepare_rescue(q, history, budget=2)
        self.assertEqual(len(qs), 3)
        self.assertEqual(plan["candidates"][0]["actor"], uid)
        for i in (idx, idx + 1, idx - 1):
            x = q["actions"][i]
            self.assertIn(dict(x, frame=x["frame"] + 11), qs["rescue_001"]["actions"])
        with self.assertRaises(ValueError):
            prepare_rescue(self.dimo, history, budget=2)
