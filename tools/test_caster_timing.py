"""同种子联动计算与独立 F0 回放的对照。"""
import json
from itertools import product
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch

from arkengine.opening_scene import PinnedTables
from arkengine.caster_start import trace_manual_inputs
from arkengine.recal_variants import RecalVariants
from tools.run_caster_seeds import evaluate_batch, evaluate_seed, stage_input_receipts
from tools.run_caster_timing import (linked_offsets, node_window, pick_ready_actions, planned_inputs, ready_option,
                                     report_linked, scan_nodes, select_actions, shifted_variant)


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tools" / "fixtures" / "recal"
AXIS = FIXTURES / "skill-timing.json"
WINNING_AXIS = FIXTURES / "seed-replay.json"


class LinkedTimingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.request = json.loads(AXIS.read_bytes())
        cls.seed = (cls.request["battle_random_seed"], cls.request["map_random_seed"])

    def test_same_tile_order_and_settlement_before_the_split(self):
        q = json.loads(WINNING_AXIS.read_bytes())
        groups = [select_actions(q, {9576}, kind=kind) for kind in ("withdraw", "deploy")]
        offsets = list(product((0, 1), repeat=2))
        requests, watches = zip(*(shifted_variant(q, groups, pair) for pair in offsets))
        seeds = [(q["battle_random_seed"],q["map_random_seed"]), (1027741908, 1558545724)]
        reports = evaluate_batch(requests, seeds, watches=watches, workers=1)
        report = report_linked(offsets, reports, 0)
        self.assertEqual(report["windows_by_first_offset"][1]["follow_ranges_preserving_nominal_confirmed_wins"], [[1, 1]])
        self.assertEqual(report["windows_by_first_offset"][1]["gap_ranges_preserving_nominal_confirmed_wins"], [[0, 0]])
        self.assertEqual(report["cells"][2]["follow_inputs"], {"rejected:tile_unavailable": 1, "not_reached": 1})
        self.assertEqual(report["cells"][2]["both_inputs_accepted"], 0)
        hands = planned_inputs(requests[0]["actions"], watches[0])
        self.assertEqual([group[0]["frames_since_previous_input"] for group in hands], [26, 0])
        tables = PinnedTables()
        for request, column in zip(requests, reports):
            for pair, row in zip(seeds, column["runs"]):
                self.assertEqual({k: v for k, v in row.items() if k != "inputs"}, evaluate_seed(tables, request, *pair))

    def test_chant_reads_the_later_button_on_the_earlier_frame(self):
        q = self.request
        first = select_actions(q, {2020})
        follow = select_actions(q, {2365})
        variants, watches = zip(*(shifted_variant(q, [first, follow], (0, delta)) for delta in (0, 3)))
        plan = RecalVariants(variants, watches)
        self.assertEqual(plan.root.frame, 2020)
        reports = evaluate_batch(variants, [self.seed], watches=watches, workers=1)
        tables = PinnedTables()
        for request, report in zip(variants, reports):
            row, = report["runs"]
            self.assertEqual(row["inputs"][0][0]["status"], "accepted")
            self.assertEqual({k: v for k, v in row.items() if k != "inputs"}, evaluate_seed(tables, request, *self.seed))

    def test_pending_victory_timer_survives_a_fork(self):
        q = json.loads(WINNING_AXIS.read_bytes())
        seed = (q["battle_random_seed"],q["map_random_seed"])
        action = dict(kind="withdraw", operator_id="char_213_mostma")
        variants = [dict(q, actions=[*q["actions"], dict(action, frame=f)]) for f in (11109, 11110)]
        tables = PinnedTables()
        for v, col in zip(variants, evaluate_batch(variants, [seed], workers=1)):
            outcome = evaluate_seed(tables, v, *seed)
            self.assertEqual(outcome["outcome"], "win")
            self.assertEqual(col["runs"][0], outcome)

    def test_actual_recharge_after_delaying_the_first_skill(self):
        q = self.request
        groups = [select_actions(q, {frame}, kind="skill") for frame in (4900, 8663)]
        offsets = [(0, 0), (15, 0), (15, -593), (15, -576)]
        variants, watches = zip(*(shifted_variant(q, groups, pair) for pair in offsets))
        reports = evaluate_batch(variants, [self.seed], watches=watches, workers=1)
        records = [r["runs"][0]["inputs"][1][0] for r in reports]
        self.assertEqual([r["sp_ready_since"] for r in records], [8070, 8085, None, 8085])
        self.assertEqual([r["frames_after_sp_ready"] for r in records], [593, 578, None, 2])
        self.assertEqual(records[2]["sp_before"], 109)
        self.assertEqual(records[2]["status"], "rejected:sp_not_ready")

    def test_redeploy_ready_frame_follows_actual_withdrawal(self):
        q = self.request
        groups = [select_actions(q, {1678}, kind="withdraw"), select_actions(q, {5448}, kind="deploy")]
        offsets = [(0, -94), (3, -94), (3, -91)]
        variants, watches = zip(*(shifted_variant(q, groups, pair) for pair in offsets))
        reports = evaluate_batch(variants, [self.seed], watches=watches, workers=1)
        buttons = [report["runs"][0]["inputs"] for report in reports]
        self.assertEqual([a[0]["redeploy_ready_frame"] for a, _ in buttons], [5354, 5357, 5357])
        self.assertEqual([b[0]["status"] for _, b in buttons], ["accepted", "rejected:card_unavailable", "accepted"])
        self.assertEqual([b[0]["frames_after_redeploy_ready"] for _, b in buttons], [0, -3, 0])

    def test_relative_gaps_and_fixed_deadlines_use_distinct_controls(self):
        offsets = linked_offsets([0, 1, 2], [0], 2100, (2100, 2102))
        self.assertEqual(offsets, [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (1, 3),
                                   (2, 0), (2, 2), (2, 3), (2, 4)])
        self.assertEqual(linked_offsets([0], [0], 2100, (2100, 2100)), [(0, 0)])
        for bounds in ((-1, 1), (2102, 2101)):
            with self.assertRaises(ValueError):
                linked_offsets([0], [0], 2100, bounds)
        q = dict(actions=[dict(operator_id="A", kind="withdraw", frame=1000),
                          dict(operator_id="B", kind="skill", frame=3098),
                          dict(operator_id="A", kind="deploy", frame=3100)])
        variant, watches = shifted_variant(q, [{0}, {2}], (2, 3))
        first, follow = planned_inputs(variant["actions"], watches)
        self.assertIsNone(first[0]["previous_input_frame"])
        self.assertEqual(follow[0]["frame"] - first[0]["frame"], 2101)
        self.assertEqual(follow[0]["frames_since_previous_input"], 5)

    def test_equal_marginal_rates_and_an_untested_gap(self):
        offsets = [(0, -2), (0, 0), (0, 1), (0, 2)]
        def report(winner):
            runs = [dict(outcome="win" if i == winner else "loss", inputs=[[{"status": "accepted"}]] * 2) for i in (0, 1)]
            return dict(wins=1, runs=runs)
        data = report_linked(offsets, [report(i) for i in (0, 0, 1, 0)], 100)
        self.assertEqual(data["wins_at_every_combination"], 0)
        self.assertEqual(data["windows_by_first_offset"][0]["follow_ranges_preserving_nominal_confirmed_wins"],
                         [[-2, -2], [0, 0], [2, 2]])


class ReadyActionTests(unittest.TestCase):
    def test_ready_deployment_retimes_the_next_gauge_but_keeps_the_winning_skill(self):
        q = json.loads(WINNING_AXIS.read_bytes())
        pair = (q["battle_random_seed"], q["map_random_seed"])
        report = pick_ready_actions(q, {936, 1238}, [0], [pair], workers=1)
        deploy, skill = report["nodes"]
        self.assertEqual((deploy["chosen_frame"], deploy["decision"], deploy["signals"]),
                         (931, "first_accepted", [dict(frame=931, source=["deployable_since"])]))
        self.assertEqual((skill["first_accepted_tested_frame"], skill["chosen_frame"], skill["decision"]), (1231, 1238, "hold"))
        self.assertEqual(skill["wait_after_first_tested_frames"], 7)
        on_ready = next(o for o in skill["options"] if o["frame"] == 1231)
        self.assertEqual((on_ready["inputs"], on_ready["transitions"]), ({"accepted": 1}, {"win_to_loss": 1}))
        self.assertEqual(report["verification"]["runs"][0]["remaining_life"], 1)
        self.assertIn(931, [a["frame"] for a in report["candidate_request"]["actions"]])
        self.assertIn(936, [a["frame"] for a in q["actions"]])

    def test_counts_winners_by_seed_and_requires_receipts_and_remaining_life(self):
        def report(*states):
            rows = [dict(outcome=outcome, remaining_life=life,
                         inputs=[[dict(status=pressed)], [dict(status=other)]]) for outcome, life, pressed, other in states]
            return dict(runs=rows, wins=sum(r["outcome"] == "win" for r in rows),
                        losses=sum(r["outcome"] == "loss" for r in rows), unsettled=0)
        win = ("win", 2, "accepted", "accepted")
        loss = ("loss", 0, "accepted", "accepted")
        base = report(win, loss)
        for alternative in (report(loss, win), report(("win", 1, "accepted", "accepted"), win),
                            report(("win", 2, "unconfirmed", "accepted"), win),
                            report(("win", 2, "accepted", "rejected:sp_not_ready"), win)):
            self.assertFalse(ready_option(20, base, alternative)["selectable"])
        self.assertTrue(ready_option(20, base, report(win, win))["selectable"])

    def test_ordinary_morpheus_records_native_ready_signals_without_changing_settlement(self):
        q = json.loads((ROOT / "examples/1-9-morphs-s3.json").read_bytes())
        watches = [[(365, 0)], [(990, 0)]]
        tables = PinnedTables()
        observed = evaluate_seed(tables, q, 0, 0, watches=watches, readiness=True)
        deploy, skill = (g[0] for g in observed["inputs"])
        self.assertLess(deploy["deployable_since"], 365)
        self.assertLess(skill["sp_ready_since"], 990)
        ordinary = evaluate_seed(tables, q, 0, 0)
        self.assertEqual({k: v for k, v in observed.items() if k != "inputs"}, ordinary)


class NodeWindowTests(unittest.TestCase):
    def test_partial_frame_tolerance_uses_the_same_winners_across_both_sides(self):
        def result(lost):
            rows = [dict(outcome="loss" if i in lost else "win", inputs=[[dict(status="accepted")]]) for i in range(4)]
            return dict(runs=rows, unsettled=0), 0
        n = node_window(50, {0: result(set()), -1: result({0}), 1: result({1}),
                             -2: result({2}), 2: result({3}), 4: result(set())})
        self.assertEqual(n["accepted_window"]["first_frame"], n["accepted_window"]["last_frame"])
        self.assertEqual(n["symmetric_windows"], [dict(radius_frames=1, wins=2, accepted_wins=2),
                                                 dict(radius_frames=2, wins=0, accepted_wins=0)])
        note = runpy.run_path(str(ROOT / "skills/arknights-timeline/scripts/export_timeline.py"))["window_note"](n)
        self.assertIn("±1 帧内仍有 2/4", note)

    def test_same_winners_button_receipts_and_unsampled_frames(self):
        def report(outcomes, statuses):
            return dict(runs=[dict(outcome=o, inputs=[[dict(status=s)]]) for o, s in zip(outcomes, statuses)],
                        unsettled=outcomes.count("unsettled")), 0
        base = report(["win", "loss", "win"], ["accepted", "accepted", "not_reached"])
        others_win = report(["loss", "win", "win"], ["accepted"] * 3)
        missed = report(["win", "loss", "win"], ["unconfirmed", "accepted", "not_reached"])
        results = {-3: base, -2: others_win, -1: missed, 0: base, 1: base, 3: base}
        node = node_window(100, results)
        self.assertEqual((node["nominal_wins"], node["nominal_accepted_wins"]), (2, 1))
        self.assertEqual((node["outcome_window"]["first_frame"], node["outcome_window"]["last_frame"]), (99, 101))
        self.assertEqual((node["accepted_window"]["first_frame"], node["accepted_window"]["last_frame"]), (100, 101))
        self.assertEqual(node["wins_at_every_tested_offset"], 1)
        self.assertEqual(node["accepted_wins_at_every_tested_offset"], 0)
        self.assertIsNone(node_window(100, {0: report(["loss", "unsettled"], ["accepted"] * 2)})["outcome_window"])
        self.assertIsNone(node_window(100, {0: missed})["accepted_window"])

    def test_nodes_move_separately_same_frame_stays_ordered_and_first_cannot_move_before_zero(self):
        q = dict(actions=[dict(operator_id=o, frame=f, kind=k) for f, o, k in
                          [(0, "A", "deploy"), (14, "B", "deploy"), (29, "A", "withdraw"), (29, "C", "deploy")]])
        def batch(variants, seeds, *, workers, watches):
            self.assertEqual(len(variants), 6)
            self.assertEqual(sum(v == q for v in variants), 1)
            for variant in variants:
                frames = {a["operator_id"]: a["frame"] for a in variant["actions"]}
                self.assertEqual(frames["A"], frames["C"])
                self.assertLessEqual(sum(x != y for x, y in zip((variant["actions"][0]["frame"], frames["B"], frames["C"]),
                                                               (0, 14, 29))), 1)
            return [dict(trials=1, wins=1, unsettled=0, runs=[dict(outcome="win", inputs=[
                [dict(status="accepted") for _ in group] for group in watch])]) for watch in watches]
        with patch("tools.run_caster_timing.evaluate_batch", batch):
            report = scan_nodes(q, set(), [-1, 0, 1], [(1, 2)], workers=1)
        a, b, c = report["nodes"]
        self.assertEqual([n["review_wait"] for n in (a, b, c)], [False, False, True])
        self.assertEqual([r["offset"] for r in a["offsets"]], [0, 1])
        self.assertEqual([r["frames_since_previous_input"] for r in c["planned_inputs"]], [15, 0])

    def test_stage_receipts_preserve_identity_and_skip_ambiguous_inputs(self):
        q = dict(actions=[dict(operator_id=o, frame=f, kind=k) for f, o, k in
                          [(5, "A", "skill"), (5, "B", "skill"), (6, "A", "skill"), (6, "A", "skill"),
                           (7, "A", "withdraw"), (8, "A", "deploy"), (9, "A", "skill")]])
        r = dict(operator_id="A", through_frame=8, events=[
            dict(frame=5, kind="skill_pressed"), dict(frame=5, kind="skill_rejected", operator_id="B", reason="sp"),
            dict(frame=6, kind="skill_pressed", operator_id="A"), dict(frame=7, kind="skill_pressed"),
            dict(frame=8, kind="deployed", operator_id="A")])
        grouped = [[(5, 0), (5, 1), (6, 0), (6, 1), (7, 0), (8, 0), (9, 0)]]
        hand, = stage_input_receipts(q, r, grouped)
        self.assertEqual([v["status"] for v in hand], ["unconfirmed", "rejected:sp", "unconfirmed", "unconfirmed",
                                                      "unconfirmed", "accepted", "not_reached"])

    def test_shared_manual_cast_receipt_on_another_stage(self):
        q = json.loads((ROOT / "examples/S3-6-passenger-s2-y.json").read_bytes())
        r = evaluate_seed(PinnedTables(), q, 0, 0, watches=[[(1310, 0)]])
        self.assertEqual(r["inputs"][0][0]["status"], "accepted")
        self.assertGreater(r["through_frame"], 1310)
        self.assertFalse(trace_manual_inputs.get())
        uid = q["actions"][1]["operator_id"]
        automatic = dict(kind="trigger_delivery", frame=1310, operator_id=uid, trigger="AUTO", outcome="cast_and_first_ability_spell", cast_frame=1310)
        row, = stage_input_receipts(q, dict(events=[automatic]), [[(1310, 0)]])
        self.assertEqual(row[0]["status"], "unconfirmed")

    def test_ordinary_stage_skill_sample_runs_to_settlement(self):
        q = json.loads((ROOT / "examples/1-9-morphs-s3.json").read_bytes())
        result = scan_nodes(q, {990}, [-1, 0, 1], [(0, 0)], workers=1)
        node, = result["nodes"]
        self.assertEqual(node["accepted_window"], dict(first_frame=989, last_frame=991, early_frames=1, late_frames=1))
        self.assertTrue(all(s["wins"] == 1 and s["inputs"] == {"accepted": 1} for s in node["offsets"]))

    def test_player_table_shows_one_sided_and_unconfirmed_windows(self):
        render = runpy.run_path(str(ROOT / "skills/arknights-timeline/scripts/export_timeline.py"))["render"]
        axis = dict(title="操作轴", setup="同帧先撤后下", result="通关", steps=[
            dict(frame=f, operation=op) for f, op in [(10, "撤退"), (10, "部署"), (20, "开技"), (30, "撤退")]])
        def node(frame, count, receipt):
            window = dict(first_frame=frame, last_frame=frame + 2, early_frames=0, late_frames=2)
            return dict(frame=frame, whole_node=True, nominal_wins=2, nominal_accepted_wins=2 if receipt else 0,
                        outcome_window=window, accepted_window=window if receipt else None, planned_inputs=[{}] * count)
        windows = dict(trials=3, nominal_wins=2, sample_seed=8, nodes=[node(10, 2, True), node(20, 1, False)])
        ruler, table = render(axis, windows)
        self.assertEqual(ruler, render(axis)[0])
        self.assertEqual(table.count("可晚 2 帧"), 1)
        self.assertIn("同帧接上手", table)
        self.assertIn("F20–F22 保住整局胜例，按键待核", table)
        self.assertIn("未核实整段窗口", table)


if __name__ == "__main__":
    unittest.main()
