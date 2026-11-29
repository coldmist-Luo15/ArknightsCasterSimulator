"""Conditional receiver traces. No coordinates, clock, or real attachment assumed."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from arkengine.energy_receive import TriggerLookup, receive_energy


def eligible(**changes):
    state=dict(target_present=True, marked=True, overloaded=False, add_ability_present=True,
               ability_board_present=True, existing_energy=19., incoming_add=1.,
               trigger_lookup=TriggerLookup.ENERGY)
    return receive_energy(**(state | changes))


class EnergyReceive(unittest.TestCase):
    def test_null_and_missing_mark_do_not_probe_overload(self):
        for args, reason in ((dict(target_present=False),'null_target'), (dict(target_present=True,marked=False),'missing_mark')):
            r=receive_energy(**args)
            self.assertEqual((r.executed,r.reason,r.actions_result),(('check_mark',),reason,False))
            self.assertIsNone(r.stored_before_update); self.assertIs(r.update_called,False)

    def test_existing_overload_stops_instead_of_skipping_ifnot(self):
        r=eligible(overloaded=True)
        self.assertEqual(r.executed,('check_mark','check_overload'));self.assertEqual(r.reason,'already_overloaded')
        self.assertIsNone(r.stored_before_update);self.assertIs(r.actions_result,False)

    def test_unknown_guard_is_not_absence(self):
        for r in (eligible(marked=None),eligible(overloaded=None),receive_energy()):
            self.assertIsNone(r.actions_result);self.assertIsNone(r.update_called);self.assertNotIn('add_blackboard',r.executed)

    def test_entering_add_is_not_a_write(self):
        for r,reason in ((eligible(add_ability_present=False),'missing_add_ability'),(eligible(ability_board_present=False),'missing_ability_board')):
            self.assertEqual((r.executed[-1],r.reason,r.stored_before_update,r.actions_result),('add_blackboard',reason,None,False))
            self.assertIs(r.update_called,False)

    def test_unknown_blackboard_not_replaced_with_table_default(self):
        for r in (eligible(existing_energy=None),eligible(incoming_add=None),eligible(ability_board_present=None)):
            self.assertEqual((r.reason,r.stored_before_update,r.actions_result),('write_inputs_unresolved',None,None))

    def test_failed_second_lookup_does_not_undo_write(self):
        r=eligible(trigger_lookup=TriggerLookup.MISSING)
        self.assertEqual((r.stored_before_update,r.update_called,r.actions_result),(20.,False,False))
        r=eligible(trigger_lookup=None)
        self.assertEqual((r.stored_before_update,r.update_called,r.actions_result),(20.,None,None))

    def test_action_success_does_not_imply_update(self):
        r=eligible(trigger_lookup=TriggerLookup.NOT_ENERGY)
        self.assertEqual((r.executed[-1],r.stored_before_update,r.update_called,r.actions_result),('trigger_specified_ability',20.,False,True))

    def test_existing_entry_uses_f32_no_max_clamp_in_add(self):
        self.assertEqual(eligible(existing_energy=20).stored_before_update,21.)
        self.assertEqual(eligible(existing_energy=2**24).stored_before_update,2**24)
        self.assertEqual(eligible(existing_energy=1.5,incoming_add=.25).stored_before_update,1.75)
        self.assertIs(eligible().update_called,True)
        self.assertEqual(eligible().executed,('check_mark','check_overload','if_not','add_blackboard','trigger_specified_ability'))

    def test_invalid_test_inputs_are_rejected(self):
        for kw in (dict(marked=1),dict(trigger_lookup='found'),dict(existing_energy=float('inf')),dict(incoming_add=float('nan'))):
            with self.assertRaises(ValueError): eligible(**kw)


if __name__=='__main__': unittest.main()
