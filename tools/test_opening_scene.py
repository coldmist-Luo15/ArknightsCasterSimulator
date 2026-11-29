"""Stage-independent loading, real map orientation, and source integrity checks."""

from collections import Counter
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine.opening_scene import DEFAULT_SNAPSHOT, PinnedTables, load_opening_scene


class OpeningSceneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()
        cls.scene = load_opening_scene(stage_id="act28side_ex07", tables=cls.tables)

    def test_normal_scene_and_difficulty_selection(self):
        scene = self.scene
        opts = scene.level["options"]
        self.assertEqual(scene.stage["code"], "CV-EX-7")
        self.assertEqual([opts[k] for k in ("initialCost", "maxCost", "costIncreaseTime",
                                            "characterLimit", "maxLifePoint")], [10, 99, 1, 8, 3])
        self.assertEqual(len(scene.level["predefines"]["tokenInsts"]), 5)
        self.assertEqual(list(scene.predefine_slot_costs.values()), [0, 0, 0])
        prefab = scene.source["official_prefabs"]["trap_124_eradio"]
        self.assertEqual(prefab["component_path_id"], -7838627302991765619)
        self.assertEqual([u["position"] for u in scene.predefines],
                         [dict(row=5, col=8), dict(row=4, col=9), dict(row=3, col=9)])
        for unit in scene.predefines:
            self.assertEqual((unit["direction"], unit["mainSkillLvl"]), ("LEFT", 2))
            skill = scene.device_skills[unit["alias"]]
            self.assertEqual((skill["spData"]["initSp"], skill["spData"]["spCost"]), (0, 50))
        with self.assertRaisesRegex(ValueError, "普通难度"):
            load_opening_scene(stage_id="act28side_ex07#f#", tables=self.tables)

    def test_coordinates_at_route_landmarks(self):
        scene = self.scene
        route = scene.level["routes"][0]
        self.assertEqual(scene.tile(**route["startPosition"])["tileKey"], "tile_start")
        self.assertEqual(scene.tile(**route["endPosition"])["tileKey"], "tile_end")
        self.assertEqual(scene.tile(**route["checkpoints"][0]["position"])["tileKey"], "tile_telin")
        self.assertEqual(scene.tile(**route["checkpoints"][3]["position"])["tileKey"], "tile_telout")
        for point in ((-1, 0), (0, -1), (0, 12), (8, 0)):
            with self.assertRaises(ValueError):
                scene.tile(*point)

    def test_resolved_dependencies(self):
        scene = self.scene
        totals = Counter()
        for wave in scene.level["waves"]:
            for fragment in wave["fragments"]:
                for action in fragment["actions"]:
                    if action["actionType"] == "SPAWN":
                        totals[action["key"]] += action["count"]
        self.assertEqual(set(totals), set(scene.enemies))
        self.assertEqual(sum(totals.values()), 40)
        self.assertEqual(Counter(r["motionMode"] for r in scene.level["routes"]), {"WALK": 22, "FLY": 3})
        self.assertEqual(scene.enemies["enemy_1353_esabr_2"]["attributes"]["maxHp"],
                         {"m_defined": True, "m_value": 6000})

    def test_same_loader_on_other_stages(self):
        ex5 = load_opening_scene(stage_id="act28side_ex05", tables=self.tables)
        self.assertEqual(len(ex5.device_skills), 4)
        self.assertTrue(all(s["spData"]["initSp"] == 25 for s in ex5.device_skills.values()))
        chapter_one = load_opening_scene(stage_id="main_01-07", tables=self.tables)
        self.assertEqual(chapter_one.stage["code"], "1-7")
        self.assertEqual(chapter_one.predefines[0]["inst"]["characterKey"], "trap_002_emp")
        self.assertEqual(chapter_one.level["options"]["maxLifePoint"], 10)
        self.assertEqual(set(chapter_one.source["official_prefabs"]), {"trap_002_emp"})
        self.assertEqual(set(ex5.source["official_prefabs"]), {"trap_124_eradio"})
        replay = load_opening_scene(stage_id=self.scene.stage["stageId"], tables=self.tables)
        self.assertEqual(replay.source, self.scene.source)

    def test_rejects_modified_table_and_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for filename in ("manifest.json", "files.jsonl"):
                shutil.copyfile(DEFAULT_SNAPSHOT / filename, root / filename)
            tables = PinnedTables(root)
            rel = "levels/activities/act28side/level_act28side_ex07.json"
            stage = root / "zh_CN/gamedata" / rel
            stage.parent.mkdir(parents=True)
            original = (DEFAULT_SNAPSHOT / "zh_CN/gamedata" / rel).read_bytes()
            stage.write_bytes(b" " + original[1:])
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                tables.read(rel)
            (root / "files.jsonl").write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "哈希索引"):
                PinnedTables(root)


if __name__ == "__main__":
    unittest.main()
