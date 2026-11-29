from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine.opening_cards import resolve_card, tile_permits_card
from arkengine.opening_scene import PinnedTables


class OpeningCardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()

    def card(self, key, **overrides):
        config = dict(elite=2, level=60, potential=6, skill=1, module=None, module_level=None)
        return resolve_card(self.tables, key, **{**config, **overrides})

    def test_unknown_potential_remains_a_set(self):
        for op, name, module, base in (("char_4046_ebnhlz", "黑键", "MSC-Y", 25),
                                        ("char_4080_lin", "林", "PLX-X", 24)):
            with self.subTest(op=op):
                historical = self.card(op, skill=3, potential=None, level=None, module=module)
                self.assertEqual((historical["name"], historical["cost"]), (name, None))
                self.assertEqual(historical["cost_options"], [base - 2, base - 1, base])
                maximum = self.card(op, level=90, skill=3, module=module, module_level=3)
                self.assertEqual((maximum["cost"], maximum["slots"], maximum["initial_cost_bonus"]), (base - 2, 1, 0))
                self.assertTrue(maximum["needs_direction"])
                for kind, allowed in (("NONE", False), ("MELEE", False), ("RANGED", True), ("ALL", True)):
                    self.assertEqual(tile_permits_card(maximum, {"buildableType": kind, "playerSideMask": "ALL"}), allowed)

    def test_squad_dp_and_personal_first_deployment_are_independent(self):
        op = "char_102_texas"
        for elite, expected in [(0, 0), (1, 1), (2, 2)]:
            card = self.card(op, elite=elite, level=1, skill=None)
            self.assertEqual(card["initial_cost_bonus"], expected)
        unmodified = self.card(op, potential=1)
        reduced = self.card(op, potential=1, module="SOL-Y", module_level=3)
        self.assertEqual((unmodified["cost"], reduced["cost"], reduced["initial_cost_bonus"]), (13, 9, 2))
        self.assertTrue(tile_permits_card(reduced, {"buildableType": "MELEE", "playerSideMask": "ALL"}))
        unknown = self.card(op, potential=None, level=None, module="unknown")
        self.assertEqual(unknown["cost_options"], [7, 8, 9, 11, 12, 13])
        self.assertEqual(unknown["initial_cost_bonus"], 2)

    def test_other_stages_and_professions_use_the_same_rules(self):
        fang = self.card("char_123_fang", elite=1, level=55)
        self.assertEqual((fang["base_cost"], fang["cost"], fang["initial_cost_bonus"]), (11, 8, 0))
        medic = self.card("char_212_ansel", elite=1, level=55)
        self.assertEqual((medic["position"], medic["cost"], medic["slots"]), ("RANGED", 15, 1))

    def test_illegal_choices_and_unimplemented_rules(self):
        for overrides in ({"elite": 0, "level": 1, "skill": 3}, {"module": "MSC-Y"},
                          {"level": 59, "module": "PLX-X"}, {"module_level": 3},
                          {"potential": 0}, {"potential": True}, {"level": 91}):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                self.card("char_4080_lin", **overrides)
        with self.assertRaisesRegex(ValueError, "尚未核对"):
            self.card("char_222_bpipe")


if __name__ == "__main__":
    unittest.main()
