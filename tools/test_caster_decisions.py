import unittest

from arkengine.caster_model import run_caster
from arkengine.opening_scene import PinnedTables


class DecisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables=PinnedTables()

    def choice(self,name,slot,module,sp,moment="input",owner_state="idle",**state):
        req=dict(frame=100,moment=moment,squad_state=[dict(loadout=dict(operator=name,skill=slot,module=module),
            state=dict(sp=sp,owner_state=owner_state,triggerable=True,**state))])
        return run_caster(self.tables,req)["operators"][0]

    def test_only_the_player_can_hold_a_manual_skill(self):
        self.assertEqual(self.choice("林",3,"Y",50)["player_actions"],["activate_skill"])
        self.assertEqual(self.choice("林",3,"Y",49)["player_actions"],[])
        self.assertEqual(self.choice("澄闪",2,"X",70)["player_actions"],[])
        r=self.choice("澄闪",2,"X",70,"owner_skill_tick")
        self.assertEqual((r["player_actions"],r["automatic_events"]),([],["activate_skill"]))

    def test_target_dependent_manual_and_automatic(self):
        self.assertEqual(self.choice("异客",3,"Y",30)["needs"],["trigger_search_passed"])
        self.assertFalse(self.choice("异客",3,"Y",30,trigger_search_passed=False)["player_actions"])
        self.assertTrue(self.choice("异客",3,"Y",30,trigger_search_passed=True)["player_actions"])
        self.assertEqual(self.choice("艾雅法拉",2,"X",8,"before_attack",current_replacement=False)["automatic_events"],
                         ["register_attack_replacement"])
        self.assertEqual(self.choice("艾雅法拉",2,"X",0,"before_attack",current_replacement=True)["automatic_events"],
                         ["consume_registered_replacement"])

    def test_birth_and_repeated_input(self):
        self.assertFalse(self.choice("玛露西尔",3,"Y",80,owner_state="born")["player_actions"])
        self.assertTrue(self.choice("玛露西尔",3,"Y",80)["player_actions"])
        self.assertEqual(self.choice("玛露西尔",3,"Y",80,owner_state="skill",chant_stage="extra")["player_actions"],
                         ["finish_extra_chant"])
        self.assertEqual(self.choice("圣聆初雪",2,"Y",0,owner_state="skill",discardable=True)["player_actions"],
                         ["discard_active_skill"])
        self.assertFalse(self.choice("林",3,"Y",50,owner_state="dead")["player_actions"])
