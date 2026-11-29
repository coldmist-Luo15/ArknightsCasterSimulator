"""Real stage bindings, rejection of ambiguous scheduler inputs, and no time invention."""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
from verify_cv_shooters import spawn_rows, collect


class CVShooters(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.cv,cls.ex=collect()['stages']

    def test_count_is_spawns_not_actions_or_prefab_names(self):
        self.assertEqual([a['action']['routeIndex'] for a in self.cv['waves']['spawns']],[0,5,11])
        self.assertEqual(self.cv['waves']['count'],3);self.assertEqual([x['action_type'] for x in self.cv['waves']['non_spawns']],['DISPLAY_ENEMY_INFO'])
        self.assertEqual((len(self.ex['waves']['spawns']),self.ex['waves']['count']),(8,12))
        self.assertTrue(all(s['absolute_spawn_frames'] is None for s in (self.cv,self.ex)))

    def test_route_controls_not_silent_straight_line(self):
        first=self.cv['waves']['spawns'][0]['route']; self.assertEqual(first['startPosition'],dict(row=3,col=8))
        self.assertEqual([(c['type'],c['time']) for c in first['checkpoints']],[('WAIT_FOR_SECONDS',60)])
        for action in self.ex['waves']['spawns']:
            steps=[c['type'] for c in action['route']['checkpoints']];i=steps.index('DISAPPEAR')
            self.assertEqual(steps[i:i+3],['DISAPPEAR','WAIT_FOR_SECONDS','APPEAR_AT_POS'])

    def test_device_rows_and_skill_not_ordinary_attack(self):
        for stage,num,init,atk in ((self.cv,1,25,200),(self.ex,5,0,250)):
            self.assertEqual(len(stage['devices']),num);self.assertEqual(stage['base_attributes']['atk'],atk)
            self.assertTrue(all(d['skill_row']['spData']['initSp']==init for d in stage['devices']))
            ab=stage['abilities'];self.assertNotEqual(ab['skill_component'],ab['attack']['m_PathID'])
            self.assertIsNone(ab['confirmed_recipient_ids']);self.assertEqual(ab['area_action']['_targetOptions']['targetSide'],'ALLY')
            self.assertEqual(ab['on_receive'][0]['_buffKeys'],[ab['receiver_marker']])

    def test_unsupported_condition_or_override_is_rejected(self):
        uid=self.cv['enemy_id']; row=self.cv['waves']['spawns'][0]; act=row['action']; ref=self.cv['waves']['ref']
        def level():return copy.deepcopy(dict(waves=[dict(preDelay=0,fragments=[dict(preDelay=0,actions=[act])])],enemyDbRefs=[ref],routes=[row['route']]))
        for key,value in [('routeIndex',-1),('randomType','RANDOM'),('randomSpawnGroupKey','pack'),('actionType','OTHER'),('count',0)]:
            d=level();d['waves'][0]['fragments'][0]['actions'][0][key]=value
            with self.assertRaises(ValueError):spawn_rows(d,uid)
        d=level();d['enemyDbRefs'][0]['overwrittenData']={'atk':1}
        with self.assertRaises(ValueError):spawn_rows(d,uid)


if __name__=='__main__':unittest.main()
