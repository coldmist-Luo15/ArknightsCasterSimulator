import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine.mystic_storage import charge_limits, redistribute_charges, spend_on_target, target_level_masks
from arkengine.opening_scene import PinnedTables


class ChargeTransferTests(unittest.TestCase):
    def test_main_attack_and_extra_projectile_have_separate_target_checks(self):
        rules = target_level_masks(PinnedTables(), "char_4046_ebnhlz")["modes"]
        self.assertEqual(spend_on_target(3, 1, "NORMAL", rules["Default"]), (3, 0))
        for level in ("ELITE", "BOSS"):
            self.assertEqual(spend_on_target(3, 1, level, rules["Default"]), (3, 1))
            self.assertEqual(spend_on_target(0, 4, level, rules["S3"]), (0, 4))
        with self.assertRaises(ValueError):
            spend_on_target(0, 4, "NORMAL", rules["S3"])

    def test_existing_extra_is_preserved_on_restoring_default(self):
        self.assertEqual(redistribute_charges(0, 1, normal_limit=3, extra_limit=1), (0, 1))
        self.assertEqual(redistribute_charges(0, 2, normal_limit=3, extra_limit=1), (1, 1))

    def test_reassign_only_overflow_and_clip_to_capacity(self):
        for normal, extra, regular_cap, extra_cap, expected in [
            (2, 1, 0, 4, (0, 3)), (3, 0, 3, 1, (3, 0)), (5, 2, 3, 1, (3, 1)),
            (0, 0, 3, 1, (0, 0)), (3, 0, 0, 0, (0, 0)),
        ]:
            self.assertEqual(redistribute_charges(normal, extra, normal_limit=regular_cap,
                                                  extra_limit=extra_cap), expected)

    def test_reject_unresolved_counts(self):
        for bad in (-1, None, 1.5, True, 1 << 31):
            with self.assertRaises(ValueError):
                redistribute_charges(0, bad, normal_limit=3, extra_limit=1)

    def test_s3_capacities_from_the_selected_configuration(self):
        card = dict(operator_id="char_4046_ebnhlz", skill_id="skchr_ebnhlz_3", elite=2,
                    level=90, potential=6, module_ids=["uniequip_003_ebnhlz"], module="MSC-Y", module_level=3)
        tables = PinnedTables()
        result = charge_limits(tables, card)
        self.assertEqual(result["modes"]["Default"], dict(normal_limit=3, extra_limit=1, force_ex_charge=False))
        self.assertEqual(result["modes"]["S3"], dict(normal_limit=0, extra_limit=4, force_ex_charge=True))
        self.assertEqual(charge_limits(tables, dict(card, module="unknown", module_level=None))["status"], "unresolved")
