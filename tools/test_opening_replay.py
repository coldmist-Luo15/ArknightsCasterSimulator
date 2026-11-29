import json
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.opening_scene import PinnedTables
from arkengine.opening_replay import run_opening

SAMPLE = ROOT / "runs/2026-11-18-cv-ex7-opening"


class OpeningReplayTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()
        cls.chapter = json.loads((ROOT / "examples/opening.json").read_bytes())
        cls.boundary = json.loads((SAMPLE / "boundary-request.json").read_bytes())
        cls.boundary["clock"]["cost_input_order"] = "cost_before_input"

    def run_case(self, req):
        return run_opening(req, tables=self.tables)

    def test_cross_stage_runs_and_history(self):
        cv = self.run_case(self.boundary)
        chapter = self.run_case(self.chapter)
        self.assertEqual(cv, self.run_case(self.boundary))
        for report, expected in [(cv, [(359, 23, 23), (391, 25, 1)]),
                                 (chapter, [(29, 12, 12), (31, 13, 0)])]:
            self.assertEqual(report["status"], "conditional_projection")
            events = [e for e in report["events"] if e["kind"] in ("deploy_rejected", "deployed")]
            self.assertEqual([e["kind"] for e in events], ["deploy_rejected", "deployed"])
            self.assertEqual([(e["frame"], e["cost_before"], e["cost_after"]) for e in events], expected)
        obs = json.loads((SAMPLE / "reference-observations.json").read_bytes())["first_deployment"]
        paid = next(e for e in cv["events"] if e["kind"] == "deployed")
        self.assertEqual((paid["cost_before"], paid["cost_after"], paid["slots_after"]),
                         (obs["dp_before"], obs["dp_after"], obs["remaining_slots_after"]))
        self.assertIsNone(obs["logic_frame"])
        births = [e for e in cv["events"] if e["kind"] == "spawn"]
        self.assertEqual([(e["frame"], e["route_index"]) for e in births],
                         [(90, 0), (390, 1), (450, 0), (600, 2)])
        self.assertNotEqual(chapter["initial"]["enemy_types"], cv["initial"]["enemy_types"])

    def test_two_deployments_pay_once_and_keep_independent_gauges(self):
        p = ROOT / "runs/2026-11-19-mode-replay/two-operators-request.json"
        req = json.loads(p.read_bytes())
        req["clock"]["cost_model"] = "uniform_frames"  # Historical F390/F1050 input.
        for key in ("movement", "track_damage", "track_ordinary_attack", "track_attack_range"):
            req.pop(key)
        lin = req["actions"][-1]
        req["actions"] += [dict(lin, frame=1051), dict(lin, operator_id="char_102_texas", frame=1052)]
        r = self.run_case(req)
        placements = r["final"]["deployments"]
        self.assertEqual([p["frame"] for p in placements], [390, 1050])
        self.assertEqual([p["continuously_affordable_since_frame"] for p in placements], [360, 1050])
        paid = [e for e in r["events"] if e["kind"] == "deployed"]
        self.assertEqual([(e["cost_before"],e["cost_after"],e["slots_after"]) for e in paid], [(25,1,7),(23,0,6)])
        self.assertEqual([e["reason"] for e in r["events"] if e["kind"] == "deploy_rejected"],
                         ["already_deployed", "tile_occupied"])
        gauges = r["skill_points_by_operator"]
        self.assertEqual(gauges["char_4046_ebnhlz"]["deployment_frame"], 390)
        self.assertEqual(gauges["char_4080_lin"]["initial_sp"], 30)
        self.assertEqual(gauges["char_4080_lin"]["final"]["sp"], 31)
        black = dict(req["actions"][0], when="first_affordable")
        del black["frame"]
        req["actions"] = [dict(lin, frame=330), black]
        rerun = self.run_case(req)
        self.assertEqual([p["frame"] for p in rerun["final"]["deployments"]], [330, 1050])

    def test_same_frame_alternatives(self):
        req = deepcopy(self.chapter)
        action = req["actions"][0]
        action["frame"] = 30
        req["actions"] = [action]
        req["end_frame"] = 30
        held = self.run_case(req)
        self.assertEqual((held["last_frame"], held["stop"]["frame"]), (29, 30))
        for order, result, cost in [("cost_before_input", "deployed", 0),
                                    ("input_before_cost", "deploy_rejected", 13)]:
            req["clock"]["cost_input_order"] = order
            report = self.run_case(req)
            self.assertTrue(any(e["kind"] == result for e in report["events"]))
            self.assertEqual(report["final"]["cost"], cost)

    def test_frame_zero_and_invalid_tile(self):
        req = deepcopy(self.chapter)
        req["end_frame"] = 0
        action = dict(req["actions"][0], row=3, col=2, frame=0)
        req["actions"] = [action]
        report = self.run_case(req)
        event, = report["events"]
        self.assertEqual((event["frame"], event["phase"], event["reason"]), (0, "INPUT", "illegal_tile"))
        self.assertEqual(report["initial"]["cost"], report["final"]["cost"])

    def test_unanchored_and_unknown_potential(self):
        req = json.loads((SAMPLE / "request.json").read_bytes())
        report = self.run_case(req)
        self.assertEqual(report["status"], "relative_only")
        self.assertTrue(all(e["frame"] is None for e in report["relative_schedule"]))
        self.assertEqual(report["initial"]["cards"]["char_4046_ebnhlz"]["cost_options"], [23, 24, 25])
        req.update(clock=self.boundary["clock"], actions=self.boundary["actions"][1:], end_frame=391)
        self.assertEqual(self.run_case(req)["stop"]["reason"], "unknown_card_cost")

    def test_motion_clocks_and_distinct_births(self):
        req = dict(stage_id="act28side_ex07", squad=[], movement={})
        relative = self.run_case(req)
        motion = relative["movement"]
        labels = list(motion["instance_profiles"].values())
        self.assertEqual((len(labels), len(set(labels))), (4, 3))
        self.assertEqual(motion["unresolved_profiles"], [])
        self.assertIsNone(motion["first_move_delay_frames"])
        self.assertIn("enemy_1353_esabr_2", relative["source"]["official_prefabs"])
        first = next(e for e in relative["relative_schedule"] if e["kind"] == "spawn")
        profile = motion["profiles"][motion["instance_profiles"][first["instance_id"]]]["projection"]
        # Synthetic anchor deliberately independent of the historical recording.
        delay = 12
        req.update(clock=self.boundary["clock"], end_frame=450,
                   movement={"first_move_delay_frames": delay})
        result = self.run_case(req)
        samples = [e for e in result["events"] if e["kind"] == "free_motion_sample"
                   and e["instance_id"] == first["instance_id"]]
        self.assertEqual(samples[0]["frame"], 90)
        self.assertEqual(samples[-1]["frame"], 90 + delay + profile["arrival_ticks"] - 1)
        self.assertEqual(samples[-1]["row"], profile["samples"][-1]["row"])

    def test_born_and_portal_with_independent_instance_clocks(self):
        req = dict(stage_id="act28side_ex07", squad=[], clock=self.boundary["clock"],
                   end_frame=900, movement={"first_born_tick_delay_frames": 1})
        result = self.run_case(req)
        births = [e for e in result["events"] if e["kind"] == "spawn" and e["route_index"] == 0]
        for birth in births:
            trace = [e for e in result["events"] if e.get("instance_id") == birth["instance_id"]]
            transitions = [(e["frame"] - birth["frame"], e["command"], e["disappeared"])
                           for e in trace if e["kind"] == "checkpoint_begin"]
            self.assertEqual(transitions, [(334, "DISAPPEAR", True), (335, "WAIT_FOR_SECONDS", True),
                                           (365, "APPEAR_AT_POS", False)])
            self.assertEqual(next(e["frame"] for e in trace if e["kind"] == "born_default_requested"),
                             birth["frame"] + 1)
            first_step = next(e for e in trace if e.get("active_ticks") == 1)
            self.assertEqual(first_step["frame"], birth["frame"] + 2)
            self.assertAlmostEqual(first_step["row"], 5.996)
            outlet = next(e for e in trace if e.get("command") == "APPEAR_AT_POS")
            self.assertEqual(outlet["position"], dict(row=7, col=6))
            wake, = [e for e in trace if e["kind"] == "disappear_default_requested"]
            self.assertEqual((wake["frame"], wake["position"]), (outlet["frame"] + 1, outlet["position"]))
            self.assertLess(trace.index(wake), next(i for i, e in enumerate(trace)
                if e["kind"] == "checkpoint_reached" and e["command"] == "APPEAR_AT_POS"))
        self.assertEqual(len(births), 2)
        gate, = [e for e in result["events"] if e["kind"] == "route_end_in_range"]
        self.assertEqual((gate["instance_id"], gate["frame"], gate["target"]),
                         (births[0]["instance_id"], 856, dict(row=1, col=6)))
        key = births[0]["enemy_key"]
        sources = result["source"]
        self.assertEqual(result["movement"]["pending_route_ends"], {})
        portal = [e for e in result["events"] if e.get("instance_id") == "w0-f0-a1-n0"
                  and e["kind"] == "checkpoint_begin" and e["frame"] >= 802]
        self.assertEqual([(e["frame"], e["command"]) for e in portal],
                         [(802, "DISAPPEAR"), (803, "WAIT_FOR_SECONDS"), (833, "APPEAR_AT_POS")])
        self.assertNotEqual(sources["official_prefabs"][key]["component_path_id"],
                            sources["enemy_birth_prefabs"][key]["component_path_id"])
        req["end_frame"] = births[0]["frame"] + 364
        self.assertFalse(any(e.get("command") == "APPEAR_AT_POS" for e in self.run_case(req)["events"]))

    def test_born_anchor_excludes_other_clock(self):
        req = dict(stage_id="main_02-02", squad=[], movement={"first_born_tick_delay_frames": 0})
        with self.assertRaisesRegex(ValueError, "时钟"):
            self.run_case(req)
        req.update(clock=self.chapter["clock"], end_frame=0)
        req["movement"]["first_move_delay_frames"] = 0
        with self.assertRaisesRegex(ValueError, "锚点"):
            self.run_case(req)

    def test_cost_clock_replays_recorded_deployment(self):
        run = ROOT / "runs/2026-11-19-route-timing"
        req = json.loads((run / "reference-clock-request.json").read_bytes())
        req["clock"]["cost_model"] = "uniform_frames"  # Compare the original HUD calibration.
        observation = json.loads((ROOT / "runs/2026-11-19-first-affordable/recording-balances.json").read_bytes())
        by_pts = {e["pts"]: e for e in observation["observations"]}
        req["cost_sample_frames"] = sorted({e["cost_clock_frame"] for e in by_pts.values()})
        result = self.run_case(req)
        self.assertEqual(result["initial"]["cost"], by_pts[156960]["dp"])
        self.assertEqual(result["clock"]["first_cost_frame"], 30)
        deployment, = [e for e in result["events"] if e["kind"] == "deployed"]
        self.assertEqual((deployment["frame"], deployment["cost_before"], deployment["cost_after"]),
                         (by_pts[294688]["cost_clock_frame"], by_pts[294160]["dp"], by_pts[294688]["dp"]))
        actual = result["final"]["first_deployment"]
        self.assertEqual((actual["first_affordable_frame"], actual["frames_after_first_affordable"]), (360, 30))
        samples = {s["frame"]: s["cost_units"] for s in result["cost_samples"]}
        for e in by_pts.values():
            if e["cost_clock_frame"] == actual["frame"] and e["spent"] == 0:
                self.assertEqual(deployment["cost_units_before"], e["cost_units"])
            else:
                self.assertEqual(samples[e["cost_clock_frame"]], e["cost_units"])

    def test_full_potential_on_first_affordable_frame(self):
        req = json.loads((ROOT / "runs/2026-11-19-first-affordable/request.json").read_bytes())
        result = self.run_case(req)
        key = req["actions"][1]["operator_id"]
        self.assertEqual((result["initial"]["cost"], result["initial"]["cards"][key]["cost"]), (10, 23))
        events = [e for e in result["events"] if e["kind"] in ("deployed", "deploy_rejected")]
        self.assertEqual([(e["kind"], e["frame"], e["cost_before"], e["cost_after"]) for e in events],
                         [("deploy_rejected", 389, 22, 22), ("deployed", 391, 23, 0)])
        self.assertEqual(events[0]["reason"], "insufficient_cost")
        first = result["final"]["first_deployment"]
        self.assertEqual((first["first_affordable_frame"], first["frames_after_first_affordable"]), (391, 0))
        self.assertEqual(result["clock"]["cost_units_per_point"], 30)
        self.assertEqual([(s["frame"], s["cost_units"]) for s in result["cost_samples"]],
                         [(0, 300), (389, 689), (390, 690), (391, 1), (392, 2),
                          (405, 15), (419, 29), (420, 30)])
        req.pop("cost_sample_frames")
        req["end_frame"] = 389
        self.assertIsNone(self.run_case(req)["final"]["first_deployment"])

    def test_integer_deployment_keeps_nonzero_remainder(self):
        req = json.loads((ROOT / "runs/2026-11-19-first-affordable/request.json").read_bytes())
        action = req["actions"][1]
        del action["when"]
        action["frame"] = 391
        req.update(actions=[action], cost_sample_frames=list(range(390, 421)))
        report = self.run_case(req)
        paid, = [e for e in report["events"] if e["kind"] == "deployed"]
        self.assertEqual((paid["cost_units_before"], paid["cost_units_after"]), (691, 1))
        self.assertEqual([s["cost_units"] for s in report["cost_samples"]], [690, *range(1, 31)])

    def test_cost_precision_after_shifted_anchor_or_time_at_cap(self):
        req = deepcopy(self.chapter)
        req["clock"].update(first_cost_frame=5, cost_input_order="cost_before_input")
        req.update(actions=[], end_frame=6, cost_sample_frames=[0, 4, 5, 6])
        result = self.run_case(req)
        self.assertEqual([s["cost_units"] for s in result["cost_samples"]], [None, None, 390, 391])
        cap = result["initial"]["cost_cap"]
        first_capped = (cap - result["initial"]["cost"]) * 30 + 1
        req["clock"]["first_cost_frame"] = 30
        action = dict(self.chapter["actions"][0], frame=first_capped + 2)
        req.update(actions=[action], end_frame=first_capped + 2,
                   cost_sample_frames=[first_capped - 1, first_capped, first_capped + 1, first_capped + 2])
        result = self.run_case(req)
        self.assertEqual([s["cost"] for s in result["cost_samples"]], [cap-1, cap, cap, cap-13])
        self.assertEqual([s["cost_units"] for s in result["cost_samples"]],
                         [cap * 30, cap * 30, cap * 30, (cap-13)*30 + 1])
        self.assertEqual(result["cost_samples"][-1]["cost_bar"]["frame_in_cycle"], 0)

    def test_first_affordable_follows_clock_and_respects_tile_and_card_cost(self):
        req = deepcopy(self.chapter)
        action = req["actions"][0]
        del action["frame"]
        action["when"] = "first_affordable"
        req["actions"] = [action]
        req["clock"]["first_cost_frame"] = 7
        result = self.run_case(req)
        self.assertEqual(result["final"]["first_deployment"]["frame"], 7)
        req["clock"]["cost_input_order"] = "input_before_cost"
        result = self.run_case(req)
        rejection, = [e for e in result["events"] if e["kind"] == "deploy_rejected"]
        self.assertEqual((rejection["frame"], rejection["reason"]), (7, "insufficient_cost"))
        self.assertIsNone(result["final"]["first_deployment"])
        req["clock"]["cost_input_order"] = "cost_before_input"
        action.update(row=3, col=2)
        result = self.run_case(req)
        rejection, = [e for e in result["events"] if e["kind"] == "deploy_rejected"]
        self.assertEqual((rejection["frame"], rejection["reason"]), (7, "illegal_tile"))
        req["squad"][0]["potential"] = None
        with self.assertRaisesRegex(ValueError, "候选值"):
            self.run_case(req)

    def test_first_affordable_at_opening(self):
        req = deepcopy(self.chapter)
        req["squad"][0]["potential"] = 6
        action = req["actions"][0]
        del action["frame"]
        action["when"] = "first_affordable"
        req.update(actions=[action], end_frame=0)
        result = self.run_case(req)
        self.assertEqual(result["final"]["first_deployment"]["frame"], 0)

    def test_stage_wait_starts_at_route_entry_or_after_move(self):
        for stage, profile_key, origin, ticks in [
                ("act28side_04", "enemy_1356_egun/route/0", "first_route_command_begins", 1800),
                ("main_02-02", "enemy_1006_shield/route/0", "first_move_checkpoint_accepted", 750)]:
            report = self.run_case(dict(stage_id=stage, squad=[], movement={}))
            seq = report["movement"]["profiles"][profile_key]["checkpoints"]
            self.assertEqual((seq["origin"], seq["next_offset"]), (origin, ticks))
            self.assertEqual([e["event"] for e in seq["events"]],
                             ["checkpoint_begin", "checkpoint_reached"])
            self.assertTrue(all(not e["disappeared"] for e in seq["events"]))


if __name__ == "__main__":
    unittest.main()
