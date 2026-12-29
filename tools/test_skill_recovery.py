import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))
from arkengine.fixed import ONE
from arkengine.opening_replay import run_opening
from arkengine.opening_scene import PinnedTables
from arkengine.skill_recovery import NaturalSkillPoints, READY_EPSILON, RecoveryTimer, lin_hit_draw, lin_native_stream
from read_cost_bar_clock import measure
from verify_skill_recovery import verify


class SkillRecoveryTest(unittest.TestCase):
    def test_lin_seed_aliases_consume_the_same_native_stream_in_dispatch_order(self):
        from arkengine.battle_random import BattleRandom
        reference = BattleRandom(2)
        events = [(5437, "OBJECTS", 0, "w0-f5-a10-n0"), (5438, "COROUTINES", 0, "trap_124_eradio#3"),
                  (5705, "OBJECTS", 0, "w0-f5-a11-n0")]
        expected = [reference.dice(.75) for _ in events]
        for key in ("lin_hit_native_seed","lin_hit_talent_seed"):
            profile = {key: 2, "hit_recovery": {"rolls": [{"probability": .75}]}}
            for order in (events, reversed(events)):
                stream = lin_native_stream(profile)
                self.assertEqual([lin_hit_draw(profile, *event, stream) for event in order],expected)
                self.assertEqual(stream.draws,len(events))
        for invalid in (dict(lin_hit_talent_seed=True), dict(lin_hit_talent_success=False, lin_hit_talent_seed=2)):
            with self.assertRaises(ValueError):
                run_opening(dict(invalid, track_damage=True))

    def test_native_timer_boundaries(self):
        result = verify()
        self.assertEqual(result["epsilon_q32"], 42950)
        self.assertEqual(sum(s["progress_checks"] for s in result["timer_checks"]), 1057)
        self.assertEqual(result["timer_checks"][0]["credits"][:12],
                         [[n, 1] for n in [30, 60, 90, 120, 150, 180, 210, 240, 270, 300, 331, 361]])
        timer = RecoveryTimer(ONE)
        self.assertEqual(timer.advance(ONE - READY_EPSILON), 0)
        self.assertEqual(timer.advance(1), 1)
        self.assertGreater(timer.remaining, timer.period)
        self.assertEqual(timer.progress, 0)

    def test_recovery_stop_full_and_rate_change(self):
        timer = RecoveryTimer(ONE)
        state = NaturalSkillPoints(18, 20, 20, timer)
        self.assertEqual(state.advance(ONE // 2), 0)
        self.assertEqual(state.advance(ONE, stopped=True), 0)
        self.assertEqual(timer.remaining, ONE // 2)
        timer.change_period(ONE // 4)
        self.assertEqual(timer.remaining, 0)
        self.assertEqual(state.advance(0), 1)
        self.assertEqual(state.advance(2 * ONE), 1)
        before = state.snapshot()
        self.assertEqual(state.advance(ONE // 2), 0)
        self.assertEqual(before, state.snapshot())

    def test_deployment_and_first_ready_frame(self):
        request = json.loads((ROOT / "runs/2026-11-19-mystic-cycle/reference-skin-request.json").read_bytes())
        request["clock"]["cost_model"] = "uniform_frames"  # Archived P146 input clock.
        for key in ("track_ordinary_attack", "track_attack_range", "movement"):
            del request[key]
        tables = PinnedTables()
        report = run_opening(request, tables=tables)["skill_points"]
        self.assertEqual(report["first_ready_frame"], 690)
        self.assertEqual([c["frame"] for c in report["credits"]], list(range(420, 691, 30)))
        samples = {s["frame"]: s for s in report["samples"]}
        self.assertEqual((samples[390]["sp"], samples[391]["sp"]), (10, 10))
        self.assertLess(samples[390]["ready_gauge_q32"], samples[391]["ready_gauge_q32"])
        self.assertEqual((samples[689]["sp"], samples[690]["sp"]), (19, 20))
        del request["squad"][0]["skill_level"]
        self.assertEqual(run_opening(request, tables=tables)["skill_points"]["reason"], "skill_level_unknown")

    def test_manual_stop_second_ready_and_affordable_frame_input(self):
        request = json.loads((ROOT / "runs/2026-11-19-skill-recovery/request.json").read_bytes())
        request["clock"]["cost_model"] = "uniform_frames"  # Archived P146 input clock.
        tables = PinnedTables()
        replay = run_opening(request, tables=tables)
        sp = replay["skill_points"]
        self.assertEqual(sp["ready_frames"], [690, 1313])
        self.assertEqual([b["outcome"] for b in sp["buttons"]], ["activated", "stopped"])
        samples = {s["frame"]: s for s in sp["samples"]}
        self.assertTrue(samples[711]["recovery_stopped"])
        self.assertFalse(samples[712]["recovery_stopped"])
        self.assertEqual(samples[711]["timer_remaining_q32"], samples[712]["timer_remaining_q32"])
        self.assertLess(samples[713]["timer_remaining_q32"], samples[712]["timer_remaining_q32"])
        self.assertEqual(sp["credits"][10], dict(frame=743, sp=1))
        self.assertEqual([samples[f]["sp"] for f in (742, 743, 1312, 1313)], [0, 1, 19, 20])
        directory = ROOT / "runs/2026-11-19-skill-recovery"
        video = measure(directory / "video-case.json")
        self.assertEqual(json.loads(json.dumps(video)), json.loads((directory / "video-result.json").read_bytes()))
        observed = {row["pts"]: row["cost_clock_frame"] for row in video["observations"]}
        for before, after, ready in zip((383856, 647584), (384384, 648112), sp["ready_frames"]):
            self.assertEqual([observed[before], observed[after]], [ready - 1, ready])
        self.assertEqual([observed[p] for p in (392928, 420160)], [b["frame"] for b in sp["buttons"]])
        self.assertEqual([b["name"] for b in replay["source"]["manual_skill_prefabs"]["skchr_ebnhlz_3"]["scripts"]],
                         ["CastSkillWithSuspendable", "ActiveBuffAbility"])
        request["actions"][1]["frame"] = 690
        request["actions"].append(dict(request["actions"][1], frame=689))
        report = run_opening(request, tables=tables)
        self.assertEqual([b["outcome"] for b in report["skill_points"]["buttons"]],
                         ["rejected", "activated", "stopped"])
        self.assertEqual([e["kind"] for e in report["events"] if e["frame"] == 690
                          and e["kind"] in ("skill_sp_ready", "skill_button")], ["skill_sp_ready", "skill_button"])

    def test_natural_end_and_button_on_the_last_frame(self):
        request = json.loads((ROOT / "runs/2026-11-19-skill-expiry/request.json").read_bytes())
        request["clock"]["cost_model"] = "uniform_frames"  # Archived P146 input clock.
        tables = PinnedTables()
        replay = run_opening(request, tables=tables)
        sp = replay["skill_points"]
        self.assertEqual(sp["buttons"][0]["scheduled_end"], 1591)
        self.assertEqual(sp["natural_ends"], [1591])
        self.assertEqual(sp["ready_frames"], [690, 2193])
        self.assertEqual(sp["credits"][10], dict(frame=1623, sp=1))
        samples = {s["frame"]: s for s in sp["samples"]}
        self.assertTrue(samples[1590]["affecting"])
        self.assertFalse(samples[1591]["affecting"])
        self.assertTrue(samples[1591]["recovery_stopped"])
        self.assertFalse(samples[1592]["recovery_stopped"])
        self.assertEqual(samples[1591]["timer_remaining_q32"], samples[1592]["timer_remaining_q32"])
        self.assertEqual(samples[1592]["timer_remaining_q32"] - samples[1593]["timer_remaining_q32"], sp["step_q32"])
        self.assertEqual([e["phase"] for e in replay["events"] if e["kind"] == "skill_natural_end"], ["COROUTINES"])
        request["actions"].append(dict(request["actions"][1], frame=1591))
        sp = run_opening(request, tables=tables)["skill_points"]
        self.assertEqual(sp.get("natural_ends", []), [])
        self.assertEqual(sp["buttons"][1]["outcome"], "stopped")
        request["actions"][2]["frame"] += 1
        sp = run_opening(request, tables=tables)["skill_points"]
        self.assertEqual(sp["natural_ends"], [1591])
        self.assertEqual(sp["buttons"][1]["reason"], "insufficient_sp")
