"""Separate DB definitions, prefab references, and the state actually visible on receipt."""
from pathlib import Path
import sys
import unittest

TOOLS=Path(__file__).resolve().parent
sys.path.insert(0,str(TOOLS))
from verify_cv_buff_data import definition, resources, STACK
from arkengine.energy_receive import BuffEntry, MARK_KEY, OVERLOAD_KEY, receive_from_container


class BuffDataBindings(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.config=resources()

    def test_actual_rows_not_empty_templates(self):
        stack,over=(self.config['definitions'][k] for k in (STACK,OVERLOAD_KEY))
        self.assertEqual((stack['overrideType'],stack['maxStackCnt'],stack['lifeTimeType']),('STACK',1,'INFINITY'))
        self.assertEqual((over['lifeTimeType'],over['durationKey']),('LIMITED','duration'))
        def mods(row): return [(m['attributeType'],m['formulaItem'],m['value'],m['loadFromBlackboard']) for m in row['attributes']['attributeModifiers']]
        self.assertEqual(mods(stack),[('ATK','MULTIPLIER',.1,False),('DEF','MULTIPLIER',.2,False)])
        self.assertEqual(mods(over),[('ATTACK_SPEED','ADDITION',0,True),('DEF','FINAL_SCALER',0,True),('MAGIC_RESISTANCE','ADDITION',0,True)])

    def test_caps_and_duration_belong_to_each_enemy(self):
        variants={r['enemy']:r for r in self.config['variants']}
        self.assertEqual(set(variants),{'enemy_1353_esabr','enemy_1354_eghost','enemy_1356_egun','enemy_1356_egun_2'})
        for uid,cap,duration in (('enemy_1353_esabr',10,10),('enemy_1354_eghost',5,10),('enemy_1356_egun',20,20),('enemy_1356_egun_2',20,20)):
            v=variants[uid];bb=v['talent_blackboard'];self.assertEqual((bb['blacksteel_energy.max_stack_cnt'],bb['over_energy.duration']),(cap,duration))
            self.assertEqual((bb['over_energy.attack_speed'],bb['over_energy.def'],bb['over_energy.magic_resistance']),(120,2,30))
            self.assertEqual(v['marker']['buffKey'],MARK_KEY);self.assertIsNone(v['observed_mark_at_pulse'])

    def test_reference_template_or_unknown_merge_is_not_a_definition(self):
        ref=dict(buffKey=STACK,loadFromDB=1,blackboard=[]);rows=self.config['definitions']
        for fake in ({}, {STACK:ref}, {STACK:rows[OVERLOAD_KEY]}, {STACK:{'templateKey':'empty'}}):
            with self.assertRaises(ValueError):definition(ref,fake)
        with self.assertRaises(ValueError): definition(dict(ref,blackboard=[{'key':'duration','value':4}]),rows)


class ReceiverVisibility(unittest.TestCase):
    def receive(self,entries,complete=True):
        return receive_from_container(entries,complete=complete,target_present=True,add_ability_present=False)

    def test_only_enabled_matching_mark_counts(self):
        for e in ([],[None],[BuffEntry(MARK_KEY,False)],[BuffEntry(MARK_KEY.upper(),True)]):
            self.assertEqual(self.receive(e).reason,'missing_mark')
        self.assertEqual(self.receive([None,BuffEntry(MARK_KEY,False),BuffEntry(MARK_KEY,True)]).reason,'missing_add_ability')

    def test_disabled_overload_does_not_block(self):
        entries=[BuffEntry(MARK_KEY,True),BuffEntry(OVERLOAD_KEY,False)]
        self.assertEqual(self.receive(entries).executed[-1],'add_blackboard')
        entries.append(BuffEntry(OVERLOAD_KEY,True))
        self.assertEqual(self.receive(entries).reason,'already_overloaded')

    def test_partial_snapshot_never_invents_absence(self):
        self.assertEqual(self.receive([None],False).reason,'target_or_mark_unknown')
        self.assertEqual(self.receive([BuffEntry(MARK_KEY,True)],False).reason,'overload_unknown')
        self.assertEqual(self.receive([BuffEntry(MARK_KEY,True),BuffEntry(OVERLOAD_KEY,True)],False).reason,'already_overloaded')

    def test_ability_pointers_are_not_buff_entries(self):
        with self.assertRaises(ValueError):self.receive([5459356188587340952])
        with self.assertRaises(ValueError):BuffEntry(MARK_KEY,None)


if __name__=='__main__':unittest.main()
