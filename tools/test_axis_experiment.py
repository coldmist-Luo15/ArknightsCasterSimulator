"""现场可见条件、事件交接和整局成对比较的回归。"""
import gzip
import json
import unittest
from collections import defaultdict
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from arkengine.action_timeline import ActionTimeline, validate_when
from arkengine.dimo_battle import DimoBattle
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables
from tools.axis_batch import prepare_request, sample_pairs
from tools.axis_compare import compare, read_report, render
from tools.axis_experiment import (
    BASE,
    confirm_inputs,
    excluded_pairs,
    load_study,
    markdown,
    needs_review,
    run_study,
    select_pairs,
    shortlist,
    timing_variants,
)
from tools.axis_fork import boundary
from tools.axis_milestones import observe, ordinary_history, validate
from tools.axis_native import NativeMap, result_label
from tools.axis_review import review, select
from tools.axis_signal import (
    examine,
    information_limit,
    paired_examples,
    sample,
    study_samples,
)
from tools.eval_seeds import fingerprint, seed_pool, write_json
from tools.test_axis_simulation import BIRD, battle, normal, quick, withdraw
from tools.test_dimo_battle import LOGOS, read
from tools.threat_audit import _inputs, attacks, describe

GROUP = dict(type="group_kills", targets=[BIRD, "w0-f1-a3-n0"], value=1)


class LiveRuleTests(unittest.TestCase):
    def test_hp_split_uses_visible_living_units_and_a_strict_boundary(self):
        high = dict(type="enemy_hp_above", target=BIRD, value=25)
        low = dict(high, type="enemy_hp")
        for value in (0, 101, 1.5, True):
            with self.assertRaises(ValueError):
                validate_when(withdraw(1, [dict(high, value=value)]))
        enemy = SimpleNamespace(hp=25*ONE, cursor=SimpleNamespace(hidden=False), attr=lambda k: 100)
        world = SimpleNamespace(births={BIRD: dict(frame=3)}, active={3: [BIRD]}, stats={BIRD: dict(hp=100)})
        for ordinary in (False, True):
            b = SimpleNamespace(live={BIRD: enemy}, states={BIRD: enemy}, world=world, alive=lambda k: True)
            t = ActionTimeline([withdraw(3, [high])], defaultdict(list), ordinary)
            for hp, matches in ((25*ONE+1, [True, False]), (25*ONE, [False, True]),
                                (24*ONE, [False, True]), (0, [False, False])):
                enemy.hp = hp
                self.assertEqual([t._matches(b, 3, s) for s in (high, low)], matches)
            enemy.hp = 50*ONE
            if ordinary:
                self.assertFalse(t._matches(b, 2, high))
                self.assertFalse(t._matches(b, 4, high))
            else:
                enemy.cursor.hidden = True
                self.assertFalse(t._matches(b, 3, high))
                enemy.cursor.hidden = False
                b.live.clear()
                self.assertFalse(t._matches(b, 3, high))

    def test_timing_and_stability_reset(self):
        rule = withdraw(12, [dict(type="dp", value=2)], start=5, end=10, stable_frames=3, delay=1)
        timeline = ActionTimeline([rule], defaultdict(list), False)
        for f, value in enumerate([3, 2, 0, 2, 2, 2], 5):
            timeline.observe(SimpleNamespace(events=[], dp=value), f, before_input=False)
        self.assertEqual(timeline.report(), [
            dict(index=0, planned=12, status="triggered", matched=[0], stable_since=8, observed=10, frame=11)])

    def test_actual_bird_death_and_inclusive_deadline(self):
        cmd = withdraw(640, [GROUP], start=629, end=631, stable_frames=2, delay=0)
        b = battle(quick(cmd), 631)
        rec, = b.timeline.report()
        self.assertEqual((rec["stable_since"], rec["frame"]), (630, 631))
        self.assertTrue(any(e["kind"] == "withdraw" and e["frame"] == 631 for e in b.events))

    def test_check_group_and_trigger_legality(self):
        for test in (dict(GROUP, targets=[BIRD, BIRD]), dict(GROUP, value=3), dict(GROUP, targets=BIRD),
                     dict(GROUP, value=0), dict(type="deploy_rejected", actor=LOGOS)):
            with self.subTest(test=test), self.assertRaises(ValueError):
                validate_when(withdraw(12, [test], delay=0))
        for stable in (0, False, 1.5):
            with self.assertRaises(ValueError):
                validate_when(withdraw(12, [GROUP], stable_frames=stable))
        with self.assertRaises(ValueError):
            validate_when(withdraw(12, [dict(type="carp_exposed", target="fish")]), ordinary=True)

    def test_group_does_not_count_absorption_or_replay_past_pulses(self):
        rule = withdraw(12, [GROUP], start=11, end=11, delay=0)
        history = [dict(kind="soldier_absorbed", source=BIRD, frame=10),
                   dict(kind="enemy_killed", target=BIRD, enemy="soldier", frame=10)]
        b = SimpleNamespace(events=history, enemies={}, _next_frame=11)
        timeline = ActionTimeline([rule], defaultdict(list), False)
        timeline.resume_before_observation(b)
        timeline.observe(b, 11, before_input=True)
        self.assertEqual(timeline.report()[0]["status"], "skipped")
        self.assertTrue(timeline._matches(b, 11, dict(GROUP, type="group_kills_below")))
        self.assertFalse(timeline._matches(b, 11, dict(type="enemy_killed", target=BIRD)))
        b._next_frame = 12
        with self.assertRaises(ValueError):
            timeline.resume_before_observation(b)

    def test_complement_decided_once_after_last_frame_of_observation(self):
        low = dict(GROUP, type="group_kills_below")
        for f, expected in ((629, 1), (630, 0)):
            actions = [withdraw(650, [test], start=f, end=f, delay=650-f) for test in (GROUP, low)]
            b = battle(quick(*actions), 650)
            recs = b.timeline.report()
            self.assertEqual(recs[expected]["status"], "triggered")
            self.assertEqual(recs[1-expected]["status"], "skipped")
            self.assertEqual([e["frame"] for e in b.events if e["kind"] == "withdraw"], [650])

    def test_real_deployment_reserve_and_rejection(self):
        q = read("requests/A01")
        q.update(read("contracts-835"))
        rejected = dict(frame=0, operator_id=LOGOS, row=5, col=6, direction="UP")
        retry = dict(rejected, frame=5, col=3, when=dict(start=0, end=1, delay=1, all=[
            dict(type="deploy_rejected", actor=LOGOS),
            dict(type="deploy_reserve", actor=LOGOS, row=5, col=3, value=1)]))
        b = DimoBattle(PinnedTables(), dict(q, actions=[rejected, retry]))
        b.dp = 29
        probe = retry["when"]["all"][1]
        self.assertFalse(b.timeline._matches(b, 0, probe))
        self.assertTrue(b.timeline._matches(b, 0, dict(probe, value=0)))
        self.assertEqual((b.dp, b.operators), (29, {}))
        b.dp = 30
        self.assertTrue(b.timeline._matches(b, 0, probe))
        b.advance(1)
        self.assertEqual(b.timeline.report()[0]["frame"], 1)
        self.assertIn(LOGOS, b.operators)
        self.assertEqual(b.dp, 1)

    def test_carp_surface_is_an_instant_not_a_persistent_cell(self):
        cmd = dict(type="carp_exposed", target="fish")
        t = ActionTimeline([withdraw(4, [cmd], start=1)], defaultdict(list), False)
        fish = SimpleNamespace(cursor=SimpleNamespace(hidden=True))
        b = SimpleNamespace(events=[dict(kind="carp_exposed", target="fish", frame=1)], live=dict(fish=fish))
        t.observe(b, 1, before_input=False)
        fish.cursor.hidden = False
        t.observe(b, 2, before_input=False)
        self.assertEqual(t.report()[0]["status"], "waiting")
        b.events.append(dict(kind="carp_exposed", target="fish", frame=3))
        t.observe(b, 3, before_input=False)
        self.assertEqual(t.report()[0]["frame"], 4)


def report(labels, *, frames=(25,), versions="same"):
    q = dict(stage_id="crisis_v2_05-01", squad=[dict(operator=LOGOS)],
             actions=[dict(frame=f, operator_id=LOGOS, kind="skill") for f in frames])
    rows = []
    for i, state in enumerate(labels, 1):
        row = dict(index=i, battle_random_seed=i, map_random_seed=50+i, outcome=state,
                   stage_id=q["stage_id"], applied_rules=["dimo_native_waves_and_print", "dimo_contract"],
                   scope_status="observed" if state != "unsettled" else "unconfirmed", through_frame=65,
                   rejected=[], leaks=[], first_leak=None, axis_decisions=[],
                   gates={"前段": dict(met=False), "换班": dict(met=True)})
        rows.append(row)
    return dict(format="arkskill.batch.v1", request=q, request_sha256=fingerprint(q),
                engine_revision=versions, runs=rows, stage_id=q["stage_id"], total_target_seeds=len(rows),
                milestones=[dict(name="前段", at=30), dict(name="换班", at=60, protect=True)])


class PairTests(unittest.TestCase):
    def test_ambiguous_receipts_are_not_verified_wins(self):
        from tools.axis_compare import review_counts
        win = dict(outcome="win",scope_status="observed",stage_id="main_01-07")
        rows = [win, dict(win, receipt_counts={"未确认":2}), dict(win, rejected=[dict(index=8)]),
                dict(win, leaks=[dict(frame=10)]), dict(outcome="unsettled"), dict(outcome="error")]
        self.assertEqual(review_counts(rows), dict(passed=3, clean=1, pending=2, errors=1))

    def test_native_receipts_required_only_for_selected_contracts(self):
        a, b = report(["loss"]), report(["win"])
        b["runs"][0]["applied_rules"] = []
        self.assertEqual(compare(a, b)["clean"]["unverified"], 1)
        b["runs"][0]["applied_rules"] = ["dimo_native_waves_and_print"]
        self.assertEqual(compare(a, b)["clean"]["rescued"], 1)
        for batch in (a, b):
            batch["request"]["crisis_rune_ids"] = ["c"]
            batch["request_sha256"] = fingerprint(batch["request"])
        self.assertEqual(compare(a, b)["clean"]["unverified"], 1)

    def test_ordinary_receipts_do_not_share_evidence(self):
        action = dict(frame=11, kind="skill", operator_id="a")
        actions = [(3, action), (7, dict(action, operator_id="b"))]
        event = dict(frame=11, kind="trigger_delivery", trigger="MANUAL", source="a", outcome="cast_and_buff")
        rejected = dict(event, source="b", outcome="cast_failed_at_ability_or_target_gate")
        labels = NativeMap._receipts(actions, [event, rejected], 11)
        self.assertEqual(labels[3], "已执行")
        self.assertTrue(labels[7].startswith("拒绝"), labels)
        self.assertEqual(NativeMap._receipts([(0, action),(1, action)], [event], 11), {0:"未确认", 1:"未确认"})
        self.assertEqual(NativeMap._receipts(actions[:1], [dict(event,trigger="AUTO")], 11), {3:"未确认"})
        self.assertTrue(result_label([rejected]).startswith("拒绝"))
        self.assertEqual(NativeMap._receipts(actions[:1], [event, dict(rejected, source="a")], 11), {3:"未确认"})
        self.assertEqual(NativeMap._receipts(actions, [dict(kind="skill_pressed", frame=11)], 11),
                         {3:"未确认", 7:"未确认"})

    def test_same_ordinary_stage_and_request_fingerprint(self):
        q = normal()
        r = dict(stage="0-4", through_frame=30)
        rows, matched = _inputs(r, [], q)
        self.assertFalse(matched)
        self.assertEqual(rows[0]["status"], "not_reached")
        with self.assertRaises(ValueError):
            _inputs(dict(r, stage="0-5"), [], q)
        with self.assertRaises(ValueError):
            _inputs(dict(r, input_request_sha256=fingerprint(q)), [], dict(q, battle_random_seed=38))

    def test_join_by_seeds_and_protect_secondary_task(self):
        a, b = report(["win", "loss", "win", "loss"]), report(["loss", "win", "win", "loss"], frames=(26,))
        b["runs"][0]["gates"] = {"前段": dict(met=True), "换班": dict(met=False)}
        b["runs"].reverse()
        r = compare(a, b)
        self.assertEqual(r["clean"], dict(rescued=1, harmed=1, both_loss=1, both_win=1, unverified=0))
        self.assertEqual([(c["case"], c["sample"]) for c in r["review_cases"]],
                         [("harmed",[1,51]), ("protected",[1,51]), ("rescued",[2,52])])
        self.assertEqual(r["protected_losses"], ["换班"])
        self.assertEqual(r["gates"][0]["rescued_but_harmed"], 1)
        self.assertEqual(r["reversals"], [dict(improved="前段", declined="换班", same_pair=1)])
        self.assertEqual(r["matched"][0]["first_difference"]["frame"], 25)
        self.assertIn("改坏", render(r))
        a["pairs"] = [[i, i+50] for i in range(1, 5)]
        a["runs"].reverse()
        self.assertEqual(compare(a, b), r)

    def test_projected_win_can_still_be_a_leak_and_unknowns_stay_in_denominator(self):
        a, b = report(["win", "loss", "loss"]), report(["win", "win", "unsettled"])
        b["runs"][0]["rejected"] = [dict(frame=25)]
        b["runs"][1]["leaks"] = [dict(frame=55)]
        r = compare(a, b)
        self.assertEqual(r["stage"]["rescued"], 1)
        self.assertEqual(r["clean"]["rescued"], 0)
        self.assertEqual(r["clean"]["harmed"], 1)
        self.assertEqual(r["clean"]["unverified"], 1)
        self.assertEqual(r["gates"][0]["individual"], [dict(met=0, known=3), dict(met=0, known=2)])
        self.assertIsNone(r["clean_rate_delta"])

    def test_late_reach_ceiling_and_same_instance_health(self):
        a = report(["loss"]*3)
        b = report(["loss"]*3, frames=(27,))
        for batch in a, b:
            batch["runs"][0]["through_frame"] = 20
            for row in batch["runs"]:
                row["first_leak"] = dict(instance="x", enemy="carp", frame=19, hp=250, max_hp=500)
        b["runs"][1]["first_leak"].update(frame=23, hp=310)
        b["runs"][2]["first_leak"].update(instance="y")
        r = compare(a, b)
        self.assertEqual(r["opportunity"]["reachable_losses"], 2)
        self.assertEqual(r["same_leak"][0]["later_but_more_hp"], 1)
        self.assertEqual(r["same_leak"][0]["n"], 2)
        self.assertEqual(r["review_cases"][0]["case"], "early")
        self.assertEqual(next(c["sample"] for c in r["review_cases"] if c["case"]=="late"), [2,52])
        self.assertIsNone(r["matched"][0]["first_difference"])

    def test_unsafe_pairs_and_mixed_conditions_are_blocked(self):
        a = report(["loss"]*2)
        for change in (dict(early_stopped=True), dict(pruned_count=1), dict(map_sha256="other"),
                       dict(engine_revision="other"), dict(total_target_seeds=3), dict(pairs=[[1,51],[9,52]])):
            with self.subTest(change=change), self.assertRaises(ValueError):
                compare(a, dict(a, **change))
        for change in (dict(crisis_rune_ids=["other"]), dict(end_frame=200)):
            b = deepcopy(a)
            b["request"].update(change)
            b["request_sha256"] = fingerprint(b["request"])
            with self.assertRaises(ValueError):
                compare(a, b)
        for change in (dict(battle_random_seed=-1, map_random_seed=-51), dict(pruned=True),
                       dict(axis_decisions=[dict(index=0)]), dict(map_random_seed=True)):
            b = deepcopy(a)
            b["runs"][1].update(change)
            with self.assertRaises(ValueError):
                compare(a, b)
        with self.assertRaises(ValueError):
            seed_pool({}, 2, pool=[[1, -2], [-1, 2]])
        self.assertEqual(excluded_pairs(dict(runs=a["runs"])), {(1, 51), (2, 52)})

    def test_diversity_before_more_variants_of_one_idea(self):
        a, b, c = report(["loss"]*3), report(["win"]*3), report(["win", "win", "loss"])
        d = report(["win", "loss", "loss"])
        opts = [dict(name="a", family="锁敌"), dict(name="b", family="锁敌"), dict(name="c", family="费用")]
        pairs = {k: compare(a, r) for k, r in zip("abc", [b, c, d])}
        chosen, _ = shortlist(opts, a["milestones"], pairs, 2)
        self.assertEqual(chosen, ["a", "c"])

    def test_boundary_precedes_first_observation_and_lookahead(self):
        a = report(["loss"], frames=(15, 230))["request"]
        b = deepcopy(a)
        b["actions"][-1].update(when=dict(start=45))
        self.assertEqual(boundary(a, b), 45)
        a["actions"][0]["operator_id"] = b["actions"][0]["operator_id"] = "char_4141_marcil"
        self.assertEqual(boundary(a, b), 15)
        self.assertEqual(boundary(a, dict(b, squad=[])), 0)
        self.assertEqual(boundary(dict(a, stage_id="ordinary"), b), 0)


class DiagnosisTests(unittest.TestCase):
    def test_interruption_retarget_and_withdrawal_before_hit(self):
        start = dict(kind="enemy_attack_start", source="e", targets=["m"], attack="spell")
        records = attacks([dict(start, frame=1, release_frame=5),
                           dict(kind="mantra_attack_interrupted", frame=5, target="e", stacks=1),
                           dict(start, frame=6, release_frame=10),
                           dict(kind="enemy_spell_release", frame=10, source="e", target="g"),
                           dict(kind="withdraw", frame=11, operator_id="g"),
                           dict(start, frame=12, release_frame=16),
                           dict(kind="enemy_spell_release", frame=16, source="e", target="m"),
                           dict(kind="enemy_spell_hit", frame=18, source="e", operator_id="m", hp_after=0)])
        self.assertEqual(records[0]["interrupted"]["frame"], 5)
        self.assertFalse(records[0]["releases"])
        self.assertEqual(records[1]["releases"][0]["left"], dict(kind="withdraw", frame=11))
        self.assertEqual(records[1]["next_lock"]["frame"], 12)
        self.assertEqual(records[2]["releases"][0]["hit"], dict(frame=18, hp_after=0))

    def test_handoff_only_counts_hp_taken_in_exposure_and_checks_inputs(self):
        action = dict(operator_id=LOGOS, kind="skill", frame=26)
        q = dict(stage_id="s", actions=[action, dict(action, frame=51)])
        r = dict(stage_id="s", through_frame=50, battle_random_seed=2)
        e = [dict(kind="carp_exposed", frame=25, target="x"), dict(kind="player_input", frame=26, action=action)]
        foes = {"x": dict(instance="x", frame=50, birth=0, escaped=True, hp=20)}
        packets = [(4, "x", LOGOS, "attack", 5), (27, "x", LOGOS, "attack", 7),
                   (27, "y", LOGOS, "attack", 8), (28, "x", LOGOS, "attack", None)]
        audit = describe(r, e, foes, packets, "x", q)
        self.assertEqual(audit["frames_to_next_input"], 1)
        self.assertEqual(audit["last_damage"], 27)
        self.assertEqual((audit["window_sources"][0]["all_hits"], audit["window_sources"][0]["damage"]), (2, 7))
        self.assertTrue(audit["input_sequence_matched"])
        for change in (dict(battle_random_seed=4), dict(actions=[]), dict(stage_id="another")):
            with self.assertRaises(ValueError):
                describe(r, e, foes, packets, "x", dict(q, **change))

    def test_accepted_does_not_mean_killed(self):
        gates = [dict(name="开技能", input=dict(kind="skill", operator_id="op")),
                 dict(name="压印", event=dict(kind="print_effect", index=2, blocked_cell=[5, 4])),
                 dict(name="目标死亡", targets=["fish", "soldier"], count=1),
                 dict(name="守过", at=10)]
        board = SimpleNamespace(shared=True, grid={(5, 4)}, enemy_choices={"fish", "soldier"})
        validate(gates, board)
        row = dict(through_frame=10, outcome="loss", leaks=[dict(frame=10)])
        events = [dict(frame=2, kind="print_effect", index=2, blocked=[(5,4)]),
                  dict(frame=6, kind="soldier_absorbed", source="soldier", target="mountain"),
                  dict(frame=6, kind="enemy_killed", target="soldier")]
        indexed = [(0, dict(frame=1, operator_id="op", kind="skill"))]
        values = observe(gates, row, events, indexed, {0: "已执行"})
        self.assertEqual([g["met"] for g in values.values()], [True, True, False, False])
        self.assertEqual(values["目标死亡"]["targets"]["soldier"]["state"], "absorbed")
        self.assertIsNone(observe(gates, row, events, indexed, {0: "未确认"})["开技能"]["met"])
        for change in (dict(targets=["fish", "fish"]), dict(count=0), dict(by=True), dict(protect="true")):
            with self.assertRaises(ValueError):
                validate([dict(gates[2], **change)], board)


    def test_ordinary_zero_is_not_an_inferred_kill_or_a_long_idle_window(self):
        foes = {"x": dict(instance="x", frame=1000, birth=None, escaped=False, hp=0, hp_zero_frame=10)}
        result = describe({}, [], foes, [(10, "x", "iris", "projectile", 120)], "x")
        self.assertTrue(result["hp_zero_only"])
        self.assertEqual((result["window_end"], result["frames_after_last_damage"]), (10,0))
        self.assertEqual(result["foe"]["frame"], 1000)


class DecisionTests(unittest.TestCase):
    def test_indistinguishable_choices_bound_and_training_features(self):
        groups = {"指定两只":["a","b"]}
        row = dict(status="active", seeds=(7,17), original=False, candidate=True, kills={"a","other"})
        lost = dict(row, seeds=(8,18), original=True, candidate=False, kills={"b"})
        rows = [dict(status="unverified"),row,dict(status="ended",original=True),lost]
        self.assertEqual(information_limit(rows,groups),
                         dict(distinct=1, largest=2, conflicts=1, win_ceiling=2))
        training = list(paired_examples(rows,groups,2))
        self.assertEqual([(r["part"],r["delta"]) for r in training], [("train",1),("check",-1)])
        self.assertEqual([r["features"] for r in training],[{"指定两只":1}]*2)

    def samples(self):
        left = report(["loss", "win"] * 4)
        right = report(["win", "loss"] * 4)
        results = []
        for i, (a, b) in enumerate(zip(left["runs"], right["runs"])):
            a["killed_at"] = b["killed_at"] = {"fish": 11 if i % 2 else 10}
            results.append(sample(a, b, 10, 20))
        return results

    def test_train_before_check_and_no_future(self):
        rows = self.samples()
        self.assertEqual(rows[1]["kills"], set())
        result = examine(rows, 10, {"第一批": ["fish"]}, 4, min_branch=2)
        self.assertEqual(result["rule"]["threshold"], 1)
        self.assertTrue(result["rule"]["candidate_if_high"])
        self.assertEqual(result["check"]["rescued"], 2)
        self.assertEqual(result["check"]["harmed"], 0)
        for r in rows[4:]:
            r["original"], r["candidate"] = r["candidate"], r["original"]
        failed = examine(rows, 10, {"第一批": ["fish"]}, 4, min_branch=2)
        self.assertEqual(result["rule"], failed["rule"])
        self.assertLess(failed["check"]["vs_better"], 0)
        self.assertIn("保留原轴", failed["result"])

    def test_no_forced_fit_and_no_duplicate_streams(self):
        rows = self.samples()
        self.assertIsNone(examine(rows, 10, {"第一批": ["fish"]}, 4)["rule"])
        for r in rows:
            r.update(original=False, candidate=False)
        self.assertIsNone(examine(rows, 10, {"第一批": ["fish"]}, 4, 1)["rule"])
        rows[7]["seeds"] = tuple(-x for x in rows[0]["seeds"])
        with self.assertRaises(ValueError):
            examine(rows, 10, {"第一批": ["fish"]}, 4)

    def test_policy_checks_evidence_prefix_and_early_failure(self):
        a, b = (report(["loss"])["runs"][0] for _ in range(2))
        a["killed_at"] = {"fish": 10}
        b["killed_at"] = {"fish": 11}
        with self.assertRaises(ValueError):
            sample(a, b, 10, 15)
        self.assertEqual(sample(a, b, 10, 10)["status"], "different_prefix")
        self.assertEqual(sample(a, b, 66, None)["status"], "ended")
        self.assertEqual(sample(a, dict(b, unconfirmed=["未出手"]), 10, None)["status"], "unverified")
        with self.assertRaises(ValueError):
            study_samples(dict(format="arkskill.study.v1", purpose="confirmation"), "c", 10)


class ExecutionTests(unittest.TestCase):
    def test_ordinary_release_is_not_automatically_a_kill(self):
        row = dict(through_frame=80, outcome="loss", leaks=[dict(instance="e", frame=30)])
        report = dict(spawns={k:dict(frame=1) for k in "abcde"},
                      scheduler_release_frames=dict(a=10, b=20, e=30),
                      remaining_hp_q32=dict(a=0, b=ONE, c=0, d=ONE, e=0))
        hist = ordinary_history(report, None, row)
        self.assertEqual(hist["dead"], {"a":10})
        gates = [dict(name=str(n), targets=list("abcde"), count=n) for n in (1, 2, 4)]
        data = observe(gates, row, [], [], {}, ordinary=hist)
        self.assertEqual([v["met"] for v in data.values()], [True, None, False])
        self.assertEqual([v["state"] for v in data["1"]["targets"].values()],
                         ["killed", "unknown", "unknown", "alive", "escaped"])

    def test_ordinary_targets_share_the_clock_with_live_inputs(self):
        q = prepare_request(normal())
        alt = deepcopy(q)
        alt["actions"][2]["frame"] -= 1
        first = "w0-f1-a0-n0"
        gates = [dict(name=str(f), targets=[first], by=f) for f in (561,562)]
        spec = dict(question="普通图", candidates=[dict(name="early", hypothesis="早一帧")], milestones=gates)
        result = run_study(spec, {BASE:q, "early":alt}, [(17,51)])
        row = result["batches"][BASE]["runs"][0]
        self.assertEqual(row["killed_at"][first], 562)
        self.assertEqual(len(row["killed_at"]), 24)
        self.assertTrue(row["instance_history"]["complete"])
        self.assertEqual([v["met"] for v in row["gates"].values()], [False, True])
        self.assertNotIn(first, study_samples(result, "early", 561)[0]["kills"])
        self.assertIn(first, study_samples(result, "early", 562)[0]["kills"])
        self.assertEqual(boundary(q, alt), 0)
        row["instance_history"]["complete"] = False
        with self.assertRaises(ValueError):
            study_samples(result, "early", 562)

    def test_pending_gate_is_not_a_failure_or_a_confirmable_study(self):
        q = prepare_request(normal())
        earlier = deepcopy(q)
        earlier["actions"][2]["frame"] = 511
        spec = dict(question="施法证据", candidates=[dict(name="early", hypothesis="检查开技目标是否具备")],
                    milestones=[dict(name="开技", input=dict(kind="skill", operator_id="char_338_iris"), by=1340)])
        # 同帧顺序仍按请求校验，提前的按键须移动到第二手。
        earlier["actions"].sort(key=lambda a: a["frame"])
        dev = run_study(spec, {BASE:q, "early":earlier}, [(17,51)])
        a, b = [v["runs"][0] for v in dev["batches"].values()]
        self.assertEqual(a["receipt_counts"], {"已执行": 6})
        self.assertTrue(a["gates"]["开技"]["met"])
        self.assertIs(b["gates"]["开技"]["met"], False)
        self.assertTrue(any(r["frame"] == 511 and "沉睡目标" in r["reason"] for r in b["rejected"]), b)
        self.assertFalse(needs_review(dev))
        b["gates"]["开技"]["met"] = None
        self.assertTrue(needs_review(dev))
        with self.assertRaises(ValueError):
            confirm_inputs(dev, "early", 3, 42)

    def test_shift_one_parameter_without_changing_base_or_other_hand(self):
        q = quick(withdraw(700, [GROUP], start=641, end=650, delay=2))
        original = deepcopy(q)
        opts = dict(name="延迟", hypothesis="补第二发", vary=dict(index=2, field="delay", offsets=[-1, 2]))
        changes = list(timing_variants(q, opts))
        self.assertEqual([x["actions"][2]["when"]["delay"] for _, x in changes], [1, 4])
        self.assertEqual([o["name"] for o, _ in changes], ["延迟-1", "延迟+2"])
        self.assertEqual(q, original)
        for change in (dict(index=3), dict(field="frame"), dict(offsets=[0]), dict(offsets=[-4]),
                       dict(offsets=[1,1]), dict(index=0,field="start")):
            with self.assertRaises(ValueError):
                list(timing_variants(q, dict(opts, vary=dict(opts["vary"], **change))))

    def test_real_shared_stage_uses_verified_snapshot_and_history(self):
        a = prepare_request(quick())
        b = prepare_request(quick(withdraw(700, [GROUP], start=641, end=650, delay=0)))
        spec = dict(question="已击杀后才观察", candidates=[dict(name="late", hypothesis="保持击杀历史")])
        values = run_study(spec, {BASE:a, "late":b}, [(17,51)], verify=True)
        row, = values["batches"]["late"]["runs"]
        self.assertTrue(row.get("verified_from_f0"), row.get("prefix_issue", row.get("reason")))
        self.assertEqual(row["axis_decisions"][0]["observed"], 641)
        # 原示例是 F630。这一对种子实际到 F639 才击杀，不能把结果提前借给观察点。
        self.assertEqual(row["killed_at"][BIRD], 639)
        with TemporaryDirectory() as temp:
            dest = Path(temp)/"review"
            text = review(values, "late", dest, index=1, probe=(LOGOS, BIRD))
            self.assertIn("完整回放摘要一致", text)
            restored = read_report(dest/"candidate.replay.json.gz")
            self.assertEqual(fingerprint(restored), row["replay_sha256"])
            self.assertEqual(read_report(dest/"candidate.json")["map_random_seed"], 51)
            self.assertEqual(read_report(dest/"comparison.json")["runs"][1]["probe"]["target"], BIRD)
            with self.assertRaises(ValueError):
                review(values, "late", dest, index=1)
            with self.assertRaises(ValueError):
                select(values, "late", index=2)
            with self.assertRaises(ValueError):
                select(values, "late", case="unknown")
            with self.assertRaises(ValueError):
                select(dict(values, engine_revision="old"), "late", index=1)
            tampered = deepcopy(values)
            tampered["batches"]["late"]["runs"][0]["replay_sha256"] = "broken"
            with self.assertRaisesRegex(ValueError, "replay_sha256"):
                review(tampered, "late", Path(temp)/"tampered", index=1)
        self.assertNotIn(BIRD, study_samples(values, "late", 638)[0]["kills"])
        self.assertIn(BIRD, study_samples(values, "late", 639)[0]["kills"])
        with self.assertRaises(ValueError):
            study_samples(values, "late", 641)

    def test_complete_before_any_observation_and_rebuild_waiting_receipt(self):
        a = prepare_request(quick())
        b = prepare_request(quick(withdraw(50000, [GROUP], start=49000, end=50000, delay=0)))
        spec = dict(question="终局前未到达", candidates=[dict(name="late", hypothesis="未按")])
        values = run_study(spec, {BASE:a, "late":b}, [(17,51)], verify=True)
        row, = values["batches"]["late"]["runs"]
        self.assertTrue(row.get("verified_from_f0"), row)
        self.assertTrue(row["settled_before_branch"])
        self.assertEqual(row["axis_decisions"][0]["status"], "waiting")

    def test_load_screen_and_frozen_confirmation(self):
        q = prepare_request(normal())
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            spec = dict(question="同轴回放", baseline="q.json", candidates=[
                dict(name=k, request="q.json", hypothesis="重放一致") for k in ("a", "b")])
            p = folder / "task.json"
            write_json(p, spec)
            write_json(folder / "q.json", q)
            spec, requests, _ = load_study(p)
            pairs = select_pairs(spec, q, 2, 12)
            dev = run_study(spec, requests, pairs, screen=1, keep=1)
            self.assertEqual(dev["evaluations"], 5)
            self.assertTrue(dev["batches"]["b"].get("screen_only"), markdown(dev))
            self.assertIn("初筛", markdown(dev))
            saved = json.loads(json.dumps(dev))
            packed = folder / "dev.json.gz"
            packed.write_bytes(gzip.compress(json.dumps(dev).encode(), mtime=0))
            self.assertEqual(read_report(packed), saved)
            with self.assertRaises(ValueError):
                confirm_inputs(saved, "b", 2, 24)
            with self.assertRaises(ValueError):
                confirm_inputs(saved, "a", 2, 12)
            extra = sample_pairs(q, "random", 1, 24)
            with self.assertRaises(ValueError):
                confirm_inputs(saved, "a", 2, 24, exclude=[[[-n for n in extra[0]]]])
            spec, frozen, test = confirm_inputs(saved, "a", 1, 24)
            self.assertEqual(test, extra)
            self.assertFalse(set(test).intersection(pairs))
            result = run_study(spec, frozen, test, purpose="confirmation")
            self.assertIn("独立复验", markdown(result))
            self.assertEqual(result["comparisons"]["a"]["net"], 0)
            with self.assertRaises(ValueError):
                run_study(spec, frozen, test, purpose="confirmation", reuse=True)
            saved["batches"]["a"]["request"]["actions"] = []
            with self.assertRaises(ValueError):
                confirm_inputs(saved, "a", 2, 24)
            write_json(folder / "q.json", dict(q, end_frame=500))
            with self.assertRaises(ValueError):
                load_study(p)


if __name__ == "__main__":
    unittest.main()
