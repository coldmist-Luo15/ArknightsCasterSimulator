"""Check the tactical evidence exposed by single runs and paired-axis reports."""
import unittest

from arkengine.caster_catalog import MORPHEUS
from arkengine.replay_scope import combat_scope, scope_counts
from arkengine.v080_tables import V080Tables


EYJA = "char_180_amgoat"
ENEMY = "w0-f0-a0-n0"


class CombatScopeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = V080Tables()

    def test_external_packets_and_enemy_attacks_are_not_credited_to_position_only_ally(self):
        request = dict(stage_id="main_01-09", squad=[dict(operator="莫菲斯", skill=3), dict(operator_id=EYJA, skill=3)],
                       actions=[dict(frame=0, operator_id=MORPHEUS), dict(frame=1, operator_id=EYJA)],
                       ally_arts_hits=[dict(frame=12, target=ENEMY)])
        rule = dict(kind="rule_applied", frame=1, target=EYJA, action="deploy",
                    rule="ally_uses_stage_receivers_and_supplied_combat_events")
        report = dict(operator_id=MORPHEUS, through_frame=40, stop="stage_victory_projected", applied_rules=[rule],
                      events=[rule, dict(kind="kalton_spawn", servant="kalton#1", frame=5, position=[1, 7]),
                              dict(kind="register_block", holder="kalton#1", target=ENEMY, frame=10),
                              dict(kind="ally_arts_impact", source=EYJA, target=ENEMY, damage_q32=20, frame=12),
                              dict(kind="hit", source=ENEMY, target=MORPHEUS, damage=4, frame=13),
                              dict(kind="impact", receiver=ENEMY, source="kalton#1", damage=2, frame=15)])
        scope = combat_scope(self.tables, request, report)
        main, ally = scope["operators"]
        self.assertEqual(scope["status"], "partial_team")
        self.assertEqual(scope["scenario_inputs"], ["ally_arts_hits"])
        self.assertEqual((main["positive_hits"], main["blocked"], main["summons"]), (1, 1, 1))
        self.assertEqual((ally["positive_hits"], ally["participation"]), (0, "support_only"))
        self.assertEqual((scope["enemies"][0]["instance"], scope["applied_rules"][0]["count"]), (ENEMY, 1))
        self.assertEqual(ally["limited_inputs"], [dict(frame=1, action="deploy")])

    def test_nonzero_native_fragment_anchor_and_scenario_wins_are_distinct(self):
        q = dict(stage_id="wk_armor_3", squad=[dict(operator_id=MORPHEUS, skill=3)],
                 actions=[dict(frame=10, operator_id=MORPHEUS)])
        result = dict(operator_id=MORPHEUS, through_frame=400, stop="stage_victory_projected",
                      events=[dict(kind="morphs_skill_start", frame=80)])
        observed = combat_scope(self.tables, q, result)
        custom = combat_scope(self.tables, dict(q, clock=dict(fragment_start_frame=950)), result)
        self.assertEqual((observed["status"], observed["fragment_start_frame"]), ("observed", 150))
        self.assertEqual(custom["status"], "scenario_inputs")
        buckets = scope_counts([dict(outcome="win", combat_scope=s) for s in (observed, custom)])
        self.assertEqual(buckets["wins_by_scope"], {"observed": 1, "scenario_inputs": 1})
        partial = combat_scope(self.tables, q, dict(result, stop="requested_frame"))
        self.assertEqual(partial["status"], "unsettled")


if __name__ == "__main__":
    unittest.main()
