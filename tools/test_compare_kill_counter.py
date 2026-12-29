import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.compare_kill_counter import compare, with_post_cap_clock
from arkengine.opening_replay import run_opening


class CounterIntervalTests(unittest.TestCase):
    def test_no_hit_attachment_when_lin_kills_the_trace_target_in_flight(self):
        run = Path(__file__).resolve().parents[1] / "runs/2026-11-20-mode-replay"
        request = json.loads((run / "lin-roll-all-success-request.json").read_bytes())
        request["clock"]["cost_model"] = "uniform_frames"  # Archived P146 input clock.
        # Delay Lin so the fatal hit still lands between launch and impact.
        next(a for a in request["actions"] if a["frame"] == 5813)["frame"] = 5818
        request["end_frame"] = 5910
        request["actions"] = [a for a in request["actions"] if a["frame"] <= request["end_frame"]]
        report = run_opening(request)
        mode = report["mode_replay"]
        shot, = [s for s in mode["subsequent_volleys"] if s["launch_frame"] == 5896]
        self.assertEqual((shot["target"], shot["status"], shot["target_dead_by_frame"]),
                         ("w0-f5-a8-n3", "no_hit_target_died_in_flight", 5897))
        self.assertNotIn("damage", shot)
        life = mode["scenarios"][0]["replay"]["enemy_lifecycle"]
        self.assertEqual((life["through_frame"], len(life["finishes"])), (5910, 33))

    def test_p146_lin_kills_swordsman_while_projectile_is_in_flight(self):
        run = Path(__file__).resolve().parents[1] / "runs/2026-11-20-mode-replay"
        request = json.loads((run / "interleaved-input-request.json").read_bytes())
        request["clock"]["cost_model"] = "uniform_frames"  # Archived P146 input clock.
        request["end_frame"] = 5204
        request["actions"] = [a for a in request["actions"] if a["frame"] <= request["end_frame"]]
        report = run_opening(request)
        mode = report["mode_replay"]
        self.assertEqual([e["instance_id"] for e in report["events"]
                          if e["frame"] == 5081 and e["kind"] == "enemy_stun_hold"],
                         ["w0-f5-a0-n1", "w0-f5-a6-n0", "w0-f4-a2-n0", "w0-f5-a7-n0"])
        branch, = mode["scenarios"]
        replay = branch["replay"]
        life = replay["enemy_lifecycle"]
        sword, drone = "w0-f5-a2-n1", "w0-f5-a6-n0"
        self.assertGreaterEqual(life["through_frame"], 5194)
        self.assertEqual([(row["instance"], row["finished_by_frame"]) for row in life["finishes"][25:27]],
                         [(sword, 5193), (drone, 5194)])
        hit, = [e for e in replay["joint_operator_events"] if e["frame"] == 5193 and e["kind"] == "lin_s3_direct_hit"]
        self.assertEqual(hit["receiver_updates"][sword]["kill"], "certain")
        self.assertEqual(hit["receiver_updates"][drone]["kill"], "none")
        shot, = [v for v in mode["subsequent_volleys"] if v["launch_frame"] == 5186 and v["target"] == drone]
        self.assertEqual(shot["not_alive_by_frame"], 5194)
        for scenario in shot["damage"]["scenarios"]:
            for case in scenario["resistance_cases"]:
                self.assertFalse(any(u["instance"] == sword for u in case["receiver_updates"]))

    def test_relative_display_windows_use_last_death_in_each_jump(self):
        rows = [
            dict(before=0, after=1, pts=[9, 10]),
            dict(before=1, after=3, pts=[17, 18]),
            dict(before=3, after=4, pts=[19, 20]),
        ]
        meta = dict(video_sha256="same", time_base="1/30")
        timed = [dict(**r, estimated_logic_frames=[0, 20]) for r in rows]
        for i, elapsed in ((1, [7, 9]), (2, [0, 3])):
            timed[i]["since_previous_display"] = dict(
                previous_after=rows[i-1]["after"], previous_pts=rows[i-1]["pts"],
                elapsed_logic_frames=elapsed)
        obs = with_post_cap_clock(dict(**meta, observed_rows=rows), dict(**meta, counter=timed))
        finishes = [dict(first_possible_frame=f, finished_by_frame=f) for f in (10, 12, 18, 18)]
        life = dict(through_frame=20, unresolved=[], finishes=finishes, exits=[])
        _, jump, same = compare(life, obs)["observations"]
        self.assertEqual(jump["since_previous_display"]["model_elapsed_frames"], [8, 8])
        self.assertEqual(jump["since_previous_display"]["comparison"], "within_elapsed_window")
        self.assertEqual(same["since_previous_display"]["comparison"], "same_model_tick_across_distinct_displays")
        timed[1]["since_previous_display"]["previous_pts"] = [8, 10]
        with self.assertRaises(ValueError):
            with_post_cap_clock(dict(**meta, observed_rows=rows), dict(**meta, counter=timed))


if __name__ == "__main__":
    unittest.main()
