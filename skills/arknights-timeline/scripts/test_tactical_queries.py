"""路线穿格、传送断点，以及混队和溅射回放的归属检查。"""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from route_coverage import route_tiles, segment_cells
from stage_brief import lookup
from summarize_replay_damage import main as summarize_damage


class RouteTests(unittest.TestCase):
    def test_diagonal_crosses_centers_without_touching_corner_neighbors(self):
        self.assertEqual(list(segment_cells((2, 2), (0, 0))), [(2, 2), (1, 1), (0, 0)])
        self.assertEqual(list(segment_cells((0, 1), (0, 1))), [(0, 1)])

    def test_teleport_does_not_cover_the_space_between_entrances(self):
        route = dict(motionMode="FLY", startPosition=dict(row=1, col=0), endPosition=dict(row=1, col=6),
                     checkpoints=[dict(type="MOVE", position=dict(row=1, col=1)),
                                  dict(type="DISAPPEAR"), dict(type="WAIT_FOR_SECONDS"),
                                  dict(type="APPEAR_AT_POS", position=dict(row=1, col=5))])
        self.assertEqual(route_tiles(route, None), {(1, 0), (1, 1), (1, 5), (1, 6)})

    def test_walk_follows_a_bend_around_a_wall(self):
        class Navigation:
            def get_map(self, goal, diagonal):
                return {}, {(0, 0): (1, 0), (1, 0): (1, 2), (1, 2): goal}

        route = dict(motionMode="WALK", startPosition=dict(row=0, col=0), endPosition=dict(row=0, col=2),
                     allowDiagonalMove=False)
        self.assertEqual(route_tiles(route, Navigation()), {(0, 0), (1, 0), (1, 1), (1, 2), (0, 2)})
        route["checkpoints"] = [dict(type="CUSTOM")]
        with self.assertRaisesRegex(ValueError, "CUSTOM"):
            route_tiles(route, Navigation())


class HitTests(unittest.TestCase):
    def test_actual_splash_receiver_zero_damage_missing_source_and_deadline(self):
        base = dict(frame=6, kind="splash", target="boss", operator_id="caster")
        events = [dict(base, receiver="slime", damage=3.5), dict(base, receiver="boss", damage=0),
                  dict(base, receiver="slime", damage=4, operator_id="other"),
                  dict(frame=7, kind="splash", receiver="boss", damage=5),
                  dict(base, frame=8, receiver="boss", damage=9)]
        with TemporaryDirectory() as directory:
            path = Path(directory) / "replay.json"
            path.write_text(json.dumps(dict(through_frame=10, events=events)), encoding="utf-8")
            args = ["summarize", str(path), "--start", "5", "--end", "8", "--by-target",
                    "--damage-unit", "hp", "--source", "operator_id=caster"]
            with patch.object(sys, "argv", args), redirect_stdout(StringIO()) as out:
                summarize_damage()
        result = json.loads(out.getvalue())
        group = result["groups"]["splash"]
        self.assertEqual((group["hits"], group["amount"]), (2, 3.5))
        self.assertEqual(group["receivers"]["slime"]["amount"], 3.5)
        self.assertEqual(group["receivers"]["boss"]["positive_hits"], 0)
        self.assertEqual(group["receivers"]["boss"]["last_frame"], 6)
        self.assertEqual(result["packets_without_source_field"], {"splash": 1})


class StagePlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from arkengine.v080_tables import V080Tables
        cls.tables = V080Tables()

    def plan(self, stage, limits, squad):
        from stage_plans import plan_stage
        self.tables.begin_scene()
        return plan_stage(self.tables, *lookup(self.tables, stage)[0], limits, squad)

    def test_three_entrances_share_a_legal_summon_cell_and_split_uses_two_distinct_operators(self):
        from stage_plans import default_picks
        plan = self.plan("main_01-09", {"max_life_loss": 0}, default_picks(True))
        by_kind = {p["kind"]: p for p in plan["plans"]}
        hold, split, sleep = by_kind["hold_junction"], by_kind["split_lanes"], by_kind["sleep_lane"]
        self.assertEqual((plan["routed_spawns"], plan["native_fragment_start_frame"]), (35, 0))
        self.assertEqual((hold["focus"], len(hold["entries"]), len(hold["inspect_instances"])), ((1, 7), 3, 3))
        self.assertIn(hold["focus"], hold["assignments"][0]["summonable_in_base"])
        self.assertEqual(len({s["operator_id"] for s in split["assignments"]}), 2)
        self.assertEqual(len({(s["row"], s["col"]) for s in split["assignments"]}), 2)
        handoff = split["summon_handoff"]
        self.assertEqual((handoff["setup_target"]["name"], handoff["block_target"]["name"]), ("猎狗", "拾荒者"))
        self.assertEqual(handoff["kill_tile"], hold["focus"])
        self.assertEqual(handoff["partner_early_attack_cells"], [])
        self.assertIn((2, 7), handoff["owner_early_attack_cells"])
        self.assertEqual((sleep["assignments"][0]["skill"], sleep["objective"]), (2, "nightmare_on_route"))
        self.assertTrue(all(not plan["morpheus_innate_resistance"][e]["sleep_immune"] for e in sleep["enemies"]))
        gate = by_kind["entry_crossfire"]
        self.assertEqual(gate["shared_route_cells"][0], gate["focus"])
        self.assertEqual(gate["inspect_instances"], [gate["target"]["instance"]])
        self.assertEqual(len({s["operator_id"] for s in gate["assignments"]}), 2)
        self.assertEqual(len({(s["row"], s["col"]) for s in gate["assignments"]}), 2)

    def test_single_person_limit_and_map_delay_are_independent_of_the_input_axis(self):
        from stage_plans import default_picks
        plan = self.plan("wk_armor_3", {"max_operators": 1, "clock": {"fragment_start_frame": 950}},
                         default_picks(True))
        self.assertEqual(plan["native_fragment_start_frame"], 150)
        self.assertTrue(all(len(p["assignments"]) == 1 for p in plan["plans"]))
        self.assertIn("intercept_lane", [p["kind"] for p in plan["plans"]])

    def test_replay_proves_first_summon_and_block_even_when_the_other_placement_leaks(self):
        from stage_plans import verify_plans
        root = Path.cwd()
        request = json.loads((root / "examples/1-9-morphs-s3.json").read_bytes())
        plan = self.plan(request["stage_id"], dict(request, max_life_loss=0), request["squad"])
        verify_plans(self.tables, plan, request)
        hold, front = [p["trial"] for p in plan["plans"]]
        self.assertEqual((hold["verified_clear"], hold["first_summon_held_focus"], hold["remaining_life"]), (True, True, 8))
        self.assertFalse(front["verified_clear"])
        self.assertEqual(front["first_escape"]["frame"], 750)
        self.assertEqual((request["clock"]["fragment_start_frame"], plan["verification_clock"]["fragment_start_frame"]), (950, 0))

    def test_airborne_route_never_predicts_a_kalton_block_or_sleep_on_an_immune_enemy(self):
        from collections import Counter
        from stage_plans import choose_plans, Site, SpawnRoute
        from arkengine.caster_catalog import MORPHEUS
        site = Site(dict(operator_id=MORPHEUS, name="莫菲丝", skill=2, module=None, elite=2, level=90,
                         potential=6, skill_level=10, module_level=None),
                    (1, 1), "DOWN", {(0, 1)}, {(0, 1)}, {(0, 1)}, 19, 1)
        route = SpawnRoute("routes/0", (0, 0), (0, 2), {(0, 0), (0, 1), (0, 2)}, set(), False,
                           Counter(drone=4), {0}, "w0-f0-a0-n0", {"w0-f0-a0": "drone"})
        plans = choose_plans([route], [site], 1, 1, {"drone"}, set())
        self.assertEqual([p["objective"] for p in plans], ["cover_routes"])

    def test_handoff_needs_a_prior_kill_and_a_target_within_unstacked_capacity(self):
        from types import SimpleNamespace
        from stage_plans import PlannedSpawn, summon_handoff
        path = ((0, 0), (0, 1), (0, 2))
        route = SimpleNamespace(name="routes/0", path=path, entry=path[0], goal=path[-1], ground=True)
        keeper = SimpleNamespace(base={path[1]}, summon_block=1)
        unit = dict(name="步兵", hp=100, level="NORMAL", life_cost=1, required_block=1)
        first = PlannedSpawn("w0-f0-a0-n0", "a", (0, 0, 0))
        for offset, hp, required_block, eligible in [(0, 100, 1, False), (3, 80, 1, False),
                                                       (3, 200, 2, False), (3, 100, 1, True)]:
            with self.subTest(offset=offset, hp=hp, required_block=required_block):
                route.spawns = (first, PlannedSpawn("w0-f0-a1-n0", "b", (0, 0, offset)))
                profiles = {"a": unit, "b": dict(unit, hp=hp, required_block=required_block)}
                result = summon_handoff([route], keeper, path[1], profiles, set())
                self.assertEqual(result is not None, eligible)


if __name__ == "__main__":
    unittest.main()
