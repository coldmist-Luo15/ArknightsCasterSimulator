from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine.caster_catalog import caster_catalog, caster_loadout_options, pick_caster, resolve_caster_loadout
from arkengine.caster_model import run_caster
from arkengine.caster_stage import run_caster_stage
from arkengine.opening_replay import run_opening
from arkengine.opening_scene import PinnedTables


class CasterCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()

    def test_all_target_skill_and_module_selections(self):
        rows = caster_catalog(self.tables)["operators"]
        self.assertEqual(len(rows), 27)
        self.assertEqual(sum(len(row["skills"]) for row in rows), 63)
        self.assertEqual(sum(len(row["modules"]) for row in rows), 40)
        self.assertEqual(sum(m["special"] for row in rows for m in row["modules"]), 0)
        for row in rows:
            for skill in row["skills"]:
                for m in row["modules"]:
                    selected = resolve_caster_loadout(self.tables, row["id"], skill["slot"], m and m["id"])
                    self.assertIsNotNone(selected["module"])
                    self.assertEqual((selected["skill_id"], selected["skill_level"]), (skill["id"], skill["max_level"]))
                    self.assertEqual(selected["module_level"], max(m["levels"]) if m else None)
                    self.assertEqual(selected["module_ids"], [m["id"]] if m else [])
                    self.assertEqual(selected["panel_attributes"] is None, bool(m and m["special"]))

    def test_pick_from_operator_menu(self):
        options = caster_loadout_options(self.tables)
        uid = "char_4229_aphris"
        self.assertEqual(list(options[uid]["modules"]), ["BLA-Y"])
        self.assertEqual(pick_caster(options, uid, 3, branch="BLA-Y")["module"], "uniequip_002_aphris")
        self.assertEqual(pick_caster(options, uid, 3)["module_level"], 3)
        with self.assertRaisesRegex(ValueError, "CCR-X.*CCR-Y"):
            pick_caster(options, "char_180_amgoat", 3)
        with self.assertRaisesRegex(ValueError, "BLA-Y"):
            pick_caster(options, uid, 3, branch="BLA-X")
        self.assertEqual(pick_caster(options, "char_501_durin", None, branch=None),
                         {"operator_id": "char_501_durin", "skill": None})

    def test_special_modules_are_outside_the_requested_roster(self):
        for name, module in (("霍尔海雅", "ISW-A"), ("夕", "uniequip_004_dusk"), ("异客", "RA-A")):
            with self.assertRaises(ValueError):
                resolve_caster_loadout(self.tables, name, 3, module)

    def test_ebnhlz_branches_and_lower_ranks(self):
        resolve = lambda mod, **args: resolve_caster_loadout(self.tables, "黑键", "S3", mod, **args)
        base = resolve(None)
        for label, num in (("MSC-X", "002"), ("Y", "003"), ("Δ", "004")):
            for level in (1, 2, 3):
                card = resolve(label, module_level=level, skill_level=7)
                self.assertEqual(card["module"], f"uniequip_{num}_ebnhlz")
                self.assertEqual(card["module_phase"]["equipLevel"], level)
                self.assertEqual(card["base_attributes"], base["base_attributes"])
                module_atk, = [x["value"] for x in card["module_phase"]["attributeBlackboard"] if x["key"] == "atk"]
                self.assertEqual(card["panel_attributes"]["atk"], base["panel_attributes"]["atk"] + module_atk)
                self.assertEqual(card["skill_level"], 7)
        for args in (("PLX-X", {}), (None, {"module_level": 1}), ("X", {"module_level": 0}), ("Y", {"skill_level": 11})):
            with self.assertRaises(ValueError):
                resolve(args[0], **args[1])

    def test_removed_slots_are_rejected_by_public_entries(self):
        cases = {"char_4046_ebnhlz": [3], "char_4080_lin": [1, 2, 3], "char_134_ifrit": [2, 3],
                 "char_180_amgoat": [2, 3], "char_472_pasngr": [2, 3], "char_4027_heyak": [2, 3],
                 "char_4204_mantra": [2, 3], "char_466_qanik": [2]}
        rows = {row["id"]: row for row in caster_catalog(self.tables)["operators"]}
        units = self.tables.read("excel/character_table.json")
        skills = self.tables.read("excel/skill_table.json")
        for uid, slots in cases.items():
            self.assertEqual([row["slot"] for row in rows[uid]["skills"]], slots)
            for slot, binding in enumerate(units[uid]["skills"], 1):
                if slot in slots:
                    continue
                with self.subTest(operator=uid, slot=slot):
                    sid = binding["skillId"]
                    for alias in (slot, f"S{slot}", sid, skills[sid]["levels"][0]["name"]):
                        shortcut = dict(operator=rows[uid]["name"], skill=alias, module=None)
                        with self.assertRaises(ValueError):
                            run_caster(self.tables, dict(loadout=shortcut, events=[]))
                    for pick in (shortcut, dict(operator_id=uid, skill=slot)):
                        request = dict(stage_id="main_01-09", squad=[pick], end_frame=1, actions=[])
                        with self.assertRaisesRegex(ValueError, "技能|移除"):
                            run_opening(request, tables=self.tables)
                        with self.assertRaisesRegex(ValueError, "技能|移除"):
                            run_caster_stage(self.tables, dict(request, scene_model="caster_combat"))

    def test_explicit_display_range(self):
        skill = resolve_caster_loadout(self.tables, "蜜蜡", 1, "不带模组")
        self.assertEqual((skill["base_range"]["id"], skill["skill_range"]["id"]), ("x-1", "x-2"))
        skill = resolve_caster_loadout(self.tables, "澄闪", 3, None)
        self.assertIsNone(skill["skill_range"])


if __name__ == "__main__":
    unittest.main()
