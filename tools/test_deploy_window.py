import json
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tools'))
from arkengine.deploy_window import search_deployments
from check_eyja_crossbow import replay

class DeployWindows(unittest.TestCase):
    def run_case(self,**kw):
        return search_deployments(json.loads((ROOT/'examples/deploy-window.json').read_bytes()) | kw)

    def test_compare_all_known_single_shot_replays(self):
        for path,steps in (('stationary',[[1,[1.08,0,0]]]),('retreating',[[1,[1.08,0,0]],[2,[1.5,0,0]]])):
            for read in (2,3,4):
                for outcome in ('lethal','cancelled','nonlethal'):
                    expected=replay(path,outcome,read)['enemy_permission'];res=self.run_case(legal_commit_range=[0,0],gate_frame=read,target_steps=steps,first_move_lags=[1],on_hit=outcome)
                    self.assertEqual(res['details'][0]['status']=='blocks_for_all_lags',expected=='OWNER_DEAD')

    def test_window_exact_tie_and_one_frame_late(self):
        r=self.run_case(target_steps=[[0,[1.08,0,0]]]);self.assertEqual([(w['first'],w['last'],w['status']) for w in r['windows']],[(0,7,'blocks_for_all_lags'),(8,8,'depends_on_lag'),(9,12,'cannot_block')])
        edge=r['details'][8]['by_lag'];self.assertEqual((edge[0]['reach_by_gate'],edge[1]['result']),(12,'gate_passes'))

    def test_moving_target_changes_commit_window(self):
        r=self.run_case();self.assertEqual([(w['first'],w['last'],w['status']) for w in r['windows']],[(0,5,'blocks_for_all_lags'),(6,6,'depends_on_lag'),(7,12,'cannot_block')]);self.assertIsNone(r['stage_clear'])

    def test_unknown_timing_and_damage_do_not_become_success(self):
        for k in (dict(first_move_lags=None),dict(on_hit=None),dict(target_steps=[])):
            self.assertEqual(self.run_case(**k)['details'][0]['status'],'unresolved')
        self.assertEqual(self.run_case(legal_commit_range=[13,16],first_move_lags=None)['windows'][0]['status'],'cannot_block')

    def test_refuses_other_profiles_and_unsorted_samples(self):
        for k in (dict(profile='eyja_s3'),dict(first_move_lags=[-1]),dict(legal_commit_range=[0,500]),dict(target_steps=[[2,[0,0,0]],[1,[0,0,0]]])):
            with self.assertRaises(ValueError):self.run_case(**k)

if __name__=='__main__':unittest.main()
