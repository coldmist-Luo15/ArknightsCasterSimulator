"""Attack event routing, wait budget and ordered partial battle traces."""
from itertools import product
from pathlib import Path
import struct
import sys
import unittest

TOOLS=Path(__file__).resolve().parent
sys.path[:0]=[str(TOOLS.parent),str(TOOLS)]
from arkengine.attack_events import BakedAttackKey, OrdinaryAttackWait, WaitResult, live_attack_event
from arkengine.spell_start import SpellGate
from check_crossbow_window import collect


class AttackDelivery(unittest.TestCase):
    def test_live_and_baked_are_not_duplicate_attacks(self):
        for name,active,baked in product(('OnAttack','OnAttackFinished','Other'),(False,True),(False,True)):
            self.assertEqual(live_attack_event(name,active=active,bake_valid=baked),active and not baked and name=='OnAttack')

    def test_baked_strict_boundary_and_latch_order(self):
        f=lambda i:struct.unpack('>f',struct.pack('>I',i))[0]
        key=f(0x3f088889);state=BakedAttackKey();seen=[]
        def emit(): seen.append(state.fired)
        for bits in (0x3f088888,0x3f088889,0x3f08888a,0x3f08888b):
            state.scan(name='OnAttack',key_time=key,sampled_time=f(bits),emit=emit)
            self.assertEqual(state.fired,bits>0x3f088889)
        self.assertEqual(seen,[False]);s=BakedAttackKey();s.scan(name='OnAttackFinished',key_time=0,sampled_time=1,emit=emit)
        self.assertFalse(s.fired);self.assertEqual(seen,[False])

    def test_event_and_timeout_release_distinctly(self):
        for budget in (1,2,7):
            for event in (None,1,budget):
                w=OrdinaryAttackWait(budget)
                for i in range(1,budget+1):
                    if i==event:w.on_event()
                    got=w.poll()
                    if i==event:self.assertIs(got,WaitResult.EVENT);break
                    self.assertIs(got,WaitResult.TIMEOUT if i==budget else WaitResult.WAIT)
                w.on_event();self.assertFalse(w.received)
                with self.assertRaises(RuntimeError):w.poll()
        for bad in (-1,0,1.5,True):
            with self.assertRaises(ValueError): OrdinaryAttackWait(bad)

    def test_conditional_frame_windows(self):
        rows=collect()['samples'];self.assertEqual(len(rows),21)
        for row in rows:
            early=(row['change_frame']<2 or row['change_frame']==2 and row['change_phase']=='OBJECTS')
            deny={'lethal':SpellGate.OWNER_DEAD,'palsy':SpellGate.PALSY}.get(row['effect']) if early else None
            self.assertEqual(row['permission'],(deny or SpellGate.PASS).value)
            self.assertIs(row['this_shot_created'],False if deny is not None else None)
            self.assertEqual(row['hp_loss_from_this_shot'],0 if deny else None)
            polls=[e['outcome'] for e in row['trace'] if e['kind']=='wait_poll']
            self.assertEqual(polls,['yield_again','event_observed' if row['event_supplied'] else 'budget_exhausted'])


if __name__=='__main__':unittest.main()
