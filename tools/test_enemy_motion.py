import sys
import unittest
from copy import deepcopy
from math import hypot
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine.enemy_motion import coast_during_wait, project_exit_leg, project_first_leg, project_route_tail
from arkengine.frames import FPS
from arkengine.opening_scene import PinnedTables, load_opening_scene
from arkengine.route_timing import checkpoint_sequence
from arkengine.routes import compile_route


class EnemyMotionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tables = PinnedTables()
        cls.cv = load_opening_scene(stage_id="act28side_ex07", tables=tables)
        cls.cv_route = compile_route(cls.cv, 0, "enemy_1353_esabr_2")
        cls.steering = tables.enemy_steering("enemy_1353_esabr_2")
        cls.chapter = load_opening_scene(stage_id="main_02-02", tables=tables)
        cls.shield = compile_route(cls.chapter, 0, "enemy_1006_shield")
        cls.shield_steering = tables.enemy_steering("enemy_1006_shield")

    def test_vertical_route_closed_form(self):
        p = project_first_leg(self.cv, self.cv_route, self.steering)
        # The native getter returns binary32 after Q32.32 multiplication.
        cap = 0.44999998807907104
        self.assertEqual((p["speed_cap"], p["speed_bound_min_ticks"], p["arrival_ticks"]),
                         (cap, 331, 333))
        # For this prefab the force cap never binds; summing the geometric series
        # is an independent check on every retained position and the crossing tick.
        decay = 1 - 8 / FPS
        def covered(n):
            return cap / FPS * (n - decay * (1 - decay ** n) / (1 - decay))
        for sample in p["samples"]:
            self.assertAlmostEqual(sample["row"], 6 - covered(sample["active_ticks"]))
            self.assertEqual(sample["col"], 2)
        self.assertGreater(5 - covered(332), p["reach_distance"])
        self.assertLessEqual(5 - covered(333), p["reach_distance"])
        self.assertEqual(p["next_command"]["kind"], "DISAPPEAR")
        self.assertEqual(p["arrival_rule"], "reach_radius")

    def test_zero_direction_wait_coasts_along_incoming_velocity(self):
        params = {"_steeringFactor": 8.0, "_maxSteeringForce": 10.0}
        for ticks in (0, 1, 8, 151, 601):
            with self.subTest(ticks=ticks):
                trace = coast_during_wait({"row": 5., "col": 9.}, (0., -.3), ticks, params, 1/30,
                                          sample_period=30)
                decay = 1 - 8/30
                expected = .3/30 * decay * (1-decay**ticks)/(1-decay)
                self.assertAlmostEqual(trace["position"]["col"], 9-expected, places=5)
                self.assertEqual(trace["position"]["row"], 5.)
                self.assertAlmostEqual(trace["velocity"][1], -.3*decay**ticks, places=7)
                self.assertEqual(trace["samples"][-1]["active_ticks"], ticks)
        limited = coast_during_wait({"row": 0., "col": 0.}, (1., 0.), 1,
                                    dict(params, _maxSteeringForce=1.), 1/32, round_position=True)
        self.assertEqual(limited["velocity"], [.96875, 0.])
        self.assertAlmostEqual(limited["position"]["row"], .0303)

    def test_ground_wait_samples_enter_operator_radius_before_wait_ends(self):
        from arkengine.blacksteel_threats import BOMBER
        from arkengine.opening_replay import _instance_motion_events, _motion_profiles

        spawn = dict(kind="spawn", enemy_key=BOMBER, route_index=10, instance_id="bombardier")
        motion = _motion_profiles(self.cv, PinnedTables(), [spawn], True, native_portals=True, round_position=True)
        profile, = motion["profiles"].values()
        events = list(_instance_motion_events(profile, 2556, None, 1))
        wait = dict((f, row) for f, kind, row in events if kind == "free_motion_sample"
                    and row.get("leg_source") == "/routes/10/checkpoints/1")
        self.assertEqual([min(wait), max(wait)], [2756, 3356])
        first_overlap = min(f for f, row in wait.items() if hypot(row["row"]-3, row["col"]-7) < 2.85)
        self.assertEqual((first_overlap, wait[first_overlap]["active_ticks"]), (2759, 4))
        self.assertEqual([kind for f, kind, _ in events if f == max(wait)],
                         ["free_motion_sample", "checkpoint_reached", "post_wait_motion_sample"])
        after, = [row for f, kind, row in events if f == max(wait) and kind == "post_wait_motion_sample"]
        self.assertEqual(after["velocity"], wait[max(wait)]["velocity"])

    def test_horizontal_route_and_wait(self):
        p = project_first_leg(self.chapter, self.shield, self.shield_steering)
        self.assertEqual((p["speed_bound_min_ticks"], p["arrival_ticks"]), (76, 79))
        self.assertEqual([t["active_ticks"] for t in p["samples"]], [0, 1, 30, 60, 79])
        self.assertEqual(p["next_command"]["seconds"], 25)
        self.assertAlmostEqual(p["samples"][-1]["col"], 3.953125)

    def test_high_speed_snap_and_force_cap(self):
        route = dict(self.shield, base_move_speed=10)
        p = project_first_leg(self.chapter, route, self.shield_steering)
        self.assertEqual((p["arrival_ticks"], p["arrival_rule"]), (13, "snap"))
        self.assertEqual(p["samples"][-1]["col"], 4)
        uncapped = project_first_leg(self.chapter, route, dict(self.shield_steering, _maxSteeringForce=100))
        self.assertLess(uncapped["arrival_ticks"], p["arrival_ticks"])

    def test_unknown_conditions_retain_no_arrival(self):
        for route, steering, expected in [
            (dict(self.shield, spawn_random_range={"x": 0.3, "y": 0.3}), self.shield_steering,
             "noncentral_or_random_spawn"),
            (self.shield, None, "missing_motion_parameters"),
            (dict(self.shield, motion_mode="FLY"), self.shield_steering, "unsupported_motion_mode"),
        ]:
            self.assertEqual(project_first_leg(self.chapter, route, steering),
                             dict(status="unresolved", reason=expected))
        route = deepcopy(self.cv_route)
        route["commands"][0]["target"] = {"row": 6, "col": 7}
        self.assertEqual(project_first_leg(self.cv, route, self.steering)["reason"], "obstacle_or_unmodeled_tile")

    def test_straight_exit_and_checkpoint_free_route(self):
        route = deepcopy(self.cv_route)
        leg = project_exit_leg(self.cv, route, self.steering)
        self.assertEqual((leg["arrival_ticks"], leg["next_command"]), (400, None))
        self.assertLessEqual(leg["samples"][-1]["row"] - 1, leg["reach_distance"])
        direct = dict(route, start=route["commands"][-2]["target"], commands=route["commands"][-1:])
        self.assertEqual(project_first_leg(self.cv, direct, self.steering), leg)
        route["commands"][-2]["reach_offset"]["x"] = 0.1
        self.assertEqual(project_exit_leg(self.cv, route, self.steering)["status"], "unresolved")
        route["commands"][-2]["reach_offset"]["x"] = 0
        route["commands"][-2]["target"]["col"] = 5
        self.assertEqual(project_exit_leg(self.cv, route, self.steering)["reason"],
                         "requires_other_path_geometry")

    def test_turn_keeps_velocity_and_stops_at_unreviewed_geometry(self):
        route = compile_route(self.cv, 1, "enemy_1353_esabr_2")
        cmd = route["commands"][7]
        incoming = dict(next_command=cmd, samples=[dict(row=7.0, col=5.0),
                        dict(row=6.0362544, col=5.0, speed=.45)])
        tail = project_route_tail(self.cv, route, self.steering, incoming, None, .03333330154418945, 1)
        self.assertIsNone(tail["pending"])
        corner = tail["parts"][0]["leg"]
        self.assertEqual(corner["arrival_ticks"], 67)
        first = corner["samples"][0]
        self.assertLess(first["row"], 6.03)  # still moving down while starting left
        self.assertLess(first["col"], 5)
        route["commands"][8]["target"] = dict(row=2, col=5)
        partial = project_route_tail(self.cv, route, self.steering, incoming, None, .03333330154418945, 1)
        self.assertEqual(partial["pending"]["reason"], "requires_other_path_geometry")
        self.assertEqual(len(partial["parts"]), 1)

    def test_hidden_wait_preserves_incoming_velocity_and_binary32_boundary(self):
        route = self.cv_route
        incoming = project_first_leg(self.cv, route, self.steering)
        last = incoming["samples"][-1]
        sequence = checkpoint_sequence(route["commands"], 1, dict(row=last["row"], col=last["col"]))
        for rounded, expected in [(False, 161), (True, 160)]:
            leg = project_exit_leg(self.cv, route, self.steering, incoming=incoming, sequence=sequence,
                                   timestep=.03333330154418945, round_position=rounded, sample_period=1)
            self.assertAlmostEqual(leg["initial_velocity"][0], -.45)
            self.assertAlmostEqual(leg["samples"][1]["speed"], .45)
            self.assertAlmostEqual(leg["samples"][1]["row"], 6.985, places=5)
            entry = next(s for s in leg["samples"] if s["row"] <= 4.6)
            self.assertEqual(entry["active_ticks"], expected)
        incomplete = dict(sequence, events=sequence["events"][2:])
        leg = project_exit_leg(self.cv, route, self.steering, incoming=incoming, sequence=incomplete,
                               timestep=.03333330154418945)
        self.assertEqual(leg["reason"], "unverified_velocity_at_portal")


if __name__ == "__main__":
    unittest.main()
