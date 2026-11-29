import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine.caster_skill_animations import skill_animation_evidence
from arkengine.opening_scene import PinnedTables


class SkillAnimations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()

    def test_disabled_begin_key_is_not_a_start_delay(self):
        data = skill_animation_evidence(self.tables, "char_297_hamoni", 2)
        self.assertEqual(data["controller_begin_status"], "controller_begin_disabled")
        begin, = [ref for ref in data["references"] if ref["role"] == "controller_begin"]
        self.assertEqual((begin["key"], begin["enabled"]), ("Skill_2", False))

    def test_empty_controller_key_has_separate_chant(self):
        data = skill_animation_evidence(self.tables, "char_4141_marcil", 3)
        self.assertEqual(data["controller_begin_status"], "begin_enabled_empty_key")
        refs = {r["role"]:r["key"] for r in data["references"] if r["role"].startswith("chant_")}
        self.assertEqual(refs, dict(chant_begin="Skill_3_Begin", chant_loop="Skill_3_Chant"))
        for view in ("front", "back"):
            self.assertAlmostEqual(data["tracks"][refs["chant_begin"]][view]["duration"], 1/3)
            self.assertEqual(data["tracks"][refs["chant_loop"]][view]["duration"], 2)

    def test_explicit_begin_track_has_front_and_back(self):
        data = skill_animation_evidence(self.tables, "char_4080_lin", 3)
        begin = data["controller"]["begin_key"]
        self.assertTrue(data["controller"]["play_begin"])
        self.assertEqual({t["status"] for t in data["tracks"][begin].values()}, {"bound"})


if __name__ == "__main__":
    unittest.main()
