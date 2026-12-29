import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.axis_compare import pending_reason, settled
from tools.axis_experiment import timing_variants
from tools.axis_solve import solve
from tools.axis_tolerance import (
    analyze,
    design,
    mixed_design,
    mixed_patterns,
    mixed_result,
    offsets,
    render,
)
from tools.test_axis_solve import batch


def minimal():
    uid = "char_002_amiya"
    card = dict(
        operator_id=uid,
        elite=2,
        level=80,
        potential=6,
        skill=3,
        skill_level=10,
        module="uniequip_002_amiya",
        module_level=3,
    )
    a = dict(
        kind="deploy",
        frame=902,
        operator_id=uid,
        row=2,
        col=5,
        direction="UP",
        when=dict(start=0, delay=1, all=[dict(type="deployable", actor=uid, row=2, col=5)]),
    )
    return dict(stage_id="main_00-04", scene_model="caster_combat", squad=[card], actions=[a])


class DelayTests(unittest.TestCase):
    def test_rotations_cover_each_level_and_keep_condition_clock(self):
        patterns = list(mixed_patterns(9, [3, 2, 1]))
        self.assertEqual(len(patterns), 4)
        self.assertEqual(patterns[0][:4], (0, 3, 1, 2))
        for col in zip(*patterns, strict=True):
            self.assertEqual(sorted(col), list(range(4)))
        self.assertFalse(list(mixed_patterns(1, [1, 2])))
        q = minimal()
        q["actions"].append(dict(kind="skill", operator_id=q["squad"][0]["operator_id"], frame=2100))
        saved = deepcopy(q)
        ideas = list(mixed_design(q, [1]))
        self.assertEqual(ideas[0][1]["actions"][1]["frame"], 2101)
        self.assertEqual(ideas[1][1]["actions"][0]["when"]["delay"], 2)
        self.assertEqual(q, saved)

        base = batch(0)
        base["request"] = q
        row = base["runs"][0]
        row.update(
            index=1,
            field=dict(
                orders=[dict(index=0, frame=20, receipt="已执行"), dict(index=1, frame=1700, receipt="已执行")]
            ),
        )
        study = dict(batches={"baseline": base}, evaluations=3)
        for meta, v in ideas:
            b = deepcopy(base)
            b["request"] = v
            b["runs"][0]["field"]["orders"][1]["frame"] += 1
            study["batches"][meta["name"]] = b
        report = mixed_result(study, [1])
        self.assertEqual(report["complete"], 2)
        self.assertEqual([r["exact"] for r in report["cases"]], [2, 0])
        self.assertEqual(report["cases"][1]["other"], {"位移不同": 2})
        study["batches"]["mix_1"]["request"] = q
        with self.assertRaisesRegex(ValueError, "序列"):
            mixed_result(study, [1])

    def test_advance_one_field_only(self):
        q = minimal()
        q["actions"].append(dict(frame=2700, kind="skill", operator_id=q["squad"][0]["operator_id"]))
        original = deepcopy(q)
        first, second, all1, all2 = list(design(q, [3, 1]))
        self.assertEqual(first[0]["vary"]["field"], "delay")
        self.assertEqual(second[0]["vary"]["field"], "frame")
        self.assertEqual(all1[1]["actions"][1]["frame"], 2701)
        self.assertEqual(all2[1]["actions"][0]["when"]["delay"], 4)
        self.assertEqual(q, original)
        for invalid in ([], [1, 1], [True], [0], [-1], "3"):
            with self.assertRaises(ValueError):
                offsets(invalid)

    def test_inactive_and_phase_changed_actions_do_not_create_fake_margin(self):
        data = batch(0, 0)
        q = minimal()
        data.update(request=q, diversity=dict(distinct=1))
        for i, r in enumerate(data["runs"], 1):
            r.update(index=i, field=dict(orders=[dict(index=0, frame=20, receipt="已执行")]))
        study = dict(batches=dict(baseline=data), candidates=[], comparisons={}, evaluations=10)
        for opt, q1 in timing_variants(q, list(design(q, [1, 2, 3, 6]))[0][0]):
            study["candidates"].append(opt)
            name = opt["name"]
            offset = opt["timing"]["offset"]
            changed = study["batches"][name] = deepcopy(data)
            changed["request"] = q1
            for r in changed["runs"]:
                r["field"]["orders"][0]["frame"] += offset
            if offset == 2:
                changed["runs"][0]["field"]["orders"].clear()
            if offset == 3:
                changed["runs"][0]["outcome"] = "loss"
            study["comparisons"][name] = dict(clean=dict(harmed=int(offset == 3)))
        proof = analyze(study)
        hand = proof["hands"]["1"]
        self.assertEqual(hand["consecutive"], 1)
        self.assertEqual([s["status"] for s in hand["cases"]], ["通过", "实收变化不符", "失守", "通过"])
        self.assertIn("实收变化不符", render(proof))
        study["batches"][name]["runs"][0]["map_random_seed"] = 1
        with self.assertRaisesRegex(ValueError, "随机流"):
            analyze(study)

    def test_records_special_enemy_in_unverified_battle(self):
        row = batch(0)["runs"][0]
        row.update(
            applied_rules=["base_receiver_and_route_without_special_enemy_actions"],
            fallback_enemies=[dict(frame=45, name="术师", target="e")],
        )
        self.assertFalse(settled(row))
        self.assertIn("F45 术师 e", pending_reason(row))

    def test_solve_from_f0_same_pool_separate_validation(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "run"
            result = solve(
                root,
                request=minimal(),
                budget=1,
                rounds=0,
                trials=1,
                base=42,
                delays=[1, 3],
                confirm=1,
                confirm_base=43,
            )
            group = result["versions"]["V079"]
            self.assertEqual(group["unique"], 1)
            self.assertEqual(group["confirmation"]["clean"], 1)
            self.assertEqual(group["tolerance"]["evaluations"], 3)
            self.assertEqual(group["tolerance"]["hands"]["1"]["consecutive"], 1)
            self.assertTrue((root / "V079/tolerance/delay.md").exists())
            self.assertNotEqual(group["confirmation_pairs"], result["pairs"])


if __name__ == "__main__":
    unittest.main()
