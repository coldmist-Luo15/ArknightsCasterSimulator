import json
import sys
import unittest
from copy import deepcopy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine.opening_scene import PinnedTables, load_opening_scene
from arkengine.routes import compile_route


class RouteCompilerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tables = PinnedTables()
        cls.cv = load_opening_scene(stage_id="act28side_ex07", tables=tables)
        cls.chapter = load_opening_scene(stage_id="main_02-02", tables=tables)

    def test_vanishing_wait_and_reappearance(self):
        plan = compile_route(self.cv, 0, "enemy_1353_esabr_2")
        self.assertEqual((plan["start"], plan["base_move_speed"], plan["level_move_multiplier"]),
                         ({"row": 6, "col": 2}, 0.9, 0.5))
        cmds = plan["commands"]
        self.assertEqual([c["kind"] for c in cmds], ["MOVE", "DISAPPEAR", "WAIT_FOR_SECONDS",
                                                     "APPEAR_AT_POS", "END"])
        self.assertEqual([c.get("target") for c in cmds], [
            {"row": 1, "col": 2}, None, None, {"row": 7, "col": 6}, {"row": 1, "col": 6}])
        self.assertEqual(cmds[2]["seconds"], 1)
        self.assertEqual(cmds[3]["source"], "/routes/0/checkpoints/3")
        self.assertEqual(json.loads(json.dumps(plan)), plan)

    def test_other_stage_and_random_origin(self):
        plan = compile_route(self.chapter, 0, "enemy_1006_shield")
        self.assertEqual(plan["base_move_speed"], 0.75)
        self.assertEqual(plan["commands"][0]["target"], {"row": 3, "col": 4})
        self.assertEqual(plan["commands"][1]["seconds"], 25)
        plan = compile_route(self.chapter, 2, "enemy_1000_gopro")
        self.assertEqual(plan["spawn_random_range"], {"x": 0.3, "y": 0.3})

    def test_unknown_timing_and_clock_distinctions(self):
        scene = deepcopy(self.cv)
        cps = scene.level["routes"][0]["checkpoints"]
        cps[0]["time"] = 1
        cps[2]["type"] = "WAIT_CURRENT_FRAGMENT_TIME"
        plan = compile_route(scene, 0, "enemy_1353_esabr_2")
        self.assertEqual(plan["commands"][2]["kind"], "WAIT_CURRENT_FRAGMENT_TIME")
        self.assertEqual(plan["commands"][0],
                         dict(kind="UNSUPPORTED", source="/routes/0/checkpoints/0", raw=cps[0]))

    def test_invalid_refs_and_undefined_speed(self):
        with self.assertRaises(ValueError):
            compile_route(self.cv, -1, "enemy_1353_esabr_2")
        with self.assertRaises(ValueError):
            compile_route(self.cv, 0, "unknown")
        scene = deepcopy(self.cv)
        speed = scene.enemies["enemy_1353_esabr_2"]["attributes"]["moveSpeed"]
        speed["m_defined"] = False
        self.assertIsNone(compile_route(scene, 0, "enemy_1353_esabr_2")["base_move_speed"])


if __name__ == "__main__":
    unittest.main()
