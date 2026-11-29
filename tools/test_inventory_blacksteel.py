"""Configuration inventory checks, not combat or in-game tests."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from inventory_blacksteel import inventory, load_table, strings


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.enemies = {"enemies": [{"Key": "enemy_test", "Value": [
            {"level": 0, "enemyData": {"name": {"m_defined": True, "m_value": "匪帮混混"},
                                       "skills": None}},
            {"level": 1, "enemyData": {"name": {"m_defined": False, "m_value": None},
                                       "attributes": {"atk": {"m_defined": False, "m_value": 0}}}},
        ]}, {"Key": "unrelated", "Value": [
            {"level": 0, "enemyData": {"name": {"m_defined": True, "m_value": "匪帮欢乐船"}}}
        ]}]}
        self.characters = {"trap_124_eradio": {"skills": [{"skillId": "device_skill"}],
                                             "phases": [{"rangeId": "line"}]}}
        self.skills = {"device_skill": {"levels": [{"rangeId": "skill_range"}]}}
        self.ranges = {"line": {}, "skill_range": {}}
        self.buffs = {"enemy_esabr_test": {"next": ["other", "missing_runtime_mark"]},
                      "other": {"cycle": "enemy_esabr_test"}, "unrelated": {}}

    def build(self):
        return inventory(self.enemies, self.characters, self.skills, self.ranges, self.buffs)

    def test_exact_category_names_not_fuzzy_match(self):
        self.assertEqual([e["id"] for e in self.build()["enemies"]], ["enemy_test"])

    def test_raw_inherited_level_stays_undefined(self):
        before = copy.deepcopy(self.enemies)
        levels = self.build()["enemies"][0]["levels"]
        self.assertEqual([v["level"] for v in levels], [0, 1])
        self.assertEqual(levels[1]["enemyData"]["attributes"]["atk"],
                         {"m_defined": False, "m_value": 0})
        self.assertEqual(self.enemies, before)

    def test_null_skills_not_interpreted_as_no_abilities(self):
        self.assertIsNone(self.build()["enemies"][0]["levels"][0]["enemyData"]["skills"])
        self.assertFalse(self.build()["inventory_complete"])
        self.assertFalse(self.build()["strict_battle_ready"])

    def test_missing_skill_explicitly_reported(self):
        self.skills = {}
        self.assertIn({"kind": "skill", "id": "device_skill"}, self.build()["missing_explicit_references"])

    def test_missing_range_reported_without_default(self):
        self.ranges = {}
        self.assertEqual(len(self.build()["missing_explicit_references"]), 2)

    def test_missing_device_explicitly_reported(self):
        self.characters = {}
        self.assertIn({"kind": "character", "id": "trap_124_eradio"}, self.build()["missing_explicit_references"])

    def test_lexical_reference_cycles_terminate(self):
        result = self.build()["buff_candidates"]
        self.assertEqual(set(result["templates"]), {"enemy_esabr_test", "other"})
        self.assertEqual(len(result["string_match_edges"]), 2)
        self.assertNotIn("missing_runtime_mark", result["templates"])

    def test_json_pointer_escaping(self):
        self.assertEqual(list(strings({"a/b~": ["x"]})), [("/a~1b~0/0", "x")])

    def fixture(self, path):
        content = b'{"test":1}'
        commit = "a" * 40
        manifest = {"status": "retrieved_not_simulated", "commit": commit,
                    "sources": [{"file": "enemy.json", "bytes": len(content),
                                 "sha256": hashlib.sha256(content).hexdigest(),
                                 "url": f"https://example.com/{commit}/enemy.json"}]}
        (path / "enemy.json").write_bytes(content)
        (path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        return manifest

    def test_hash_checked(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            self.fixture(path)
            self.assertEqual(load_table(path, "enemy")[0], {"test": 1})
            (path / "enemy.json").write_bytes(b'{"test":2}')
            with self.assertRaisesRegex(ValueError, "hash or size"):
                load_table(path, "enemy")

    def test_failed_snapshot_and_wrong_commit_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            manifest = self.fixture(path)
            manifest["status"] = "failed"
            (path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                load_table(path, "enemy")
            manifest["status"] = "retrieved_not_simulated"
            manifest["commit"] = "b" * 40
            (path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "bind commit"):
                load_table(path, "enemy")


if __name__ == "__main__":
    unittest.main(verbosity=2)
