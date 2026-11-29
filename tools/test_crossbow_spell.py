"""Test permission to proceed, never substitute it for a projectile or HP result."""
from dataclasses import replace
from itertools import product
from pathlib import Path
import struct
import sys
import unittest

TOOLS=Path(__file__).resolve().parent
sys.path[:0] = [str(TOOLS), str(TOOLS.parent)]
from arkengine.spell_start import (CROSSBOW_DEFAULT_ATTACK_FAMILY, EnemySpellSample, SpellGate,
                                   UnresolvedSpellOrder, single_change_window)
from verify_crossbow_family import collect as family_evidence
from verify_crossbow_spell import resources
from verify_egun_attack import Reader, clip


class SpellStart(unittest.TestCase):
    base = EnemySpellSample(owner_ref_valid=True, owner_alive=True, ignore_owner_dead=False,
                            ability_present=True, ignore_palsy_interrupt=False,
                            family_group=CROSSBOW_DEFAULT_ATTACK_FAMILY, effective_palsy=False)

    def test_default_attack_family_bound_to_initialization(self):
        evidence = family_evidence()
        self.assertEqual(self.base.family_group, evidence['initialized_family']['_attack'])
        self.assertNotEqual(self.base.family_group, evidence['initialized_family']['_combat'])
        self.assertEqual(replace(self.base, effective_palsy=True).check(), SpellGate.PALSY)

    def test_owner_gate_precedes_palsy(self):
        for valid, alive, ignore, palsy in product((False, True),repeat=4):
            s=replace(self.base,owner_ref_valid=valid,owner_alive=alive,ignore_owner_dead=ignore,effective_palsy=palsy)
            if not valid or not alive and not ignore: want=SpellGate.OWNER_DEAD
            else: want=SpellGate.PALSY if palsy else SpellGate.PASS
            self.assertEqual(s.check(),want)

    def test_enemy_override_only_for_matching_family_and_effective_condition(self):
        for group in range(32):
            for present,ignore,effective in product((False,True),repeat=3):
                s=replace(self.base,family_group=group,ability_present=present,ignore_palsy_interrupt=ignore,effective_palsy=effective)
                want=SpellGate.PALSY if group in (0,1) and present and not ignore and effective else SpellGate.PASS
                self.assertEqual(s.check(),want)

    def test_single_change_before_same_after_sample(self):
        for update,first in [({'owner_alive':False},SpellGate.OWNER_DEAD), ({'effective_palsy':True},SpellGate.PALSY),
                             ({'owner_alive':True},SpellGate.PASS), ({'effective_palsy':False},SpellGate.PASS)]:
            # Non-lethal hit leaves the alive predicate true; immunity means status never became effective.
            for frame,order,want in [(29,None,first),(30,True,first),(30,False,SpellGate.PASS),(31,None,SpellGate.PASS)]:
                self.assertEqual(single_change_window(self.base,change_frame=frame,check_frame=30,change_first=order,**update),want)
            if first is SpellGate.PASS:
                self.assertIs(single_change_window(self.base,change_frame=30,check_frame=30,**update),first)
            else:
                with self.assertRaises(UnresolvedSpellOrder):single_change_window(self.base,change_frame=30,check_frame=30,**update)

    def test_reject_invalid_windows_and_unspecified_changes(self):
        for args in [dict(change_frame=3,check_frame=4,change_first=True,owner_alive=False),dict(change_frame=1,check_frame=1),
                     dict(change_frame=3,check_frame=3,owner_alive=False,effective_palsy=True),
                     dict(change_frame=0.533,check_frame=1,owner_alive=False),dict(change_frame=-1,check_frame=0,effective_palsy=False)]:
            with self.assertRaises(ValueError): single_change_window(self.base,**args)

    def test_skeleton_and_variant_not_interchanged(self):
        row=resources();self.assertNotEqual(row['attack'],row['combat']);self.assertEqual(row['fields']['_ignoreIfOwnerDead'],0)
        self.assertAlmostEqual(row['clips']['Attack']['events'][0]['seconds'],16/30)
        self.assertAlmostEqual(row['clips']['Combat']['events'][0]['seconds'],15/30)

    def test_attachment_exception_not_global(self):
        payload=b'\x01\x00\x01\x00\x02'+struct.pack('>fBfB',1.,0,0.,0)+bytes(7)
        with self.assertRaisesRegex(ValueError,'Unordered'): clip(Reader(payload))
        with self.assertRaisesRegex(ValueError,'Unordered'): clip(Reader(payload),attachment_resets=((11,1.,0.),))
        self.assertEqual(clip(Reader(payload),attachment_resets=((10,1.,0.),))['events'],[])


if __name__=='__main__':unittest.main()
