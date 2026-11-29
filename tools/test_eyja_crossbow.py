"""Component parity with the frozen movement fixtures; ordered hit/gate boundaries."""
import json
from pathlib import Path
import sys
import unittest

TOOLS=Path(__file__).resolve().parent
sys.path[:0]=[str(TOOLS.parent),str(TOOLS)]
from arkengine.fixed import ONE
from arkengine.hit_actions import DamageInput, DamageRoute, OrdinaryDamageNode
from arkengine.spell_start import SpellGate
from arkengine.trace_motion import ordinary_trace_step
from check_eyja_crossbow import collect


class EyjaCrossbow(unittest.TestCase):
    def test_moves_match_independent_float32_trajectories(self):
        ref=json.loads((TOOLS.parent/'runs/2026-11-18-projectiles/motion-crossbow/evidence.json').read_bytes())['python']
        for case in ref['fixtures']:
            p=(0,0,0)
            for tick in case['ticks']:
                step=ordinary_trace_step(p,tick['target'],effective_dt=ref['delta_seconds'],round_position=case['deterministic'])
                self.assertEqual(step.position,tuple(tick['position_at_check']));self.assertEqual(step.reached,tick['reached'])
                p=step.position

    def test_paired_motion_vs_permission(self):
        for row in collect()['samples']:
            reach=3 if row['target_path']=='stationary' else 5
            self.assertEqual(row['caster_first_reach_frame'],reach)
            denied=row['resolved_caster_effect_input']=='lethal' and reach<=row['enemy_read_frame']
            self.assertEqual(row['enemy_permission'],(SpellGate.OWNER_DEAD if denied else SpellGate.PASS).value)
            self.assertIs(row['enemy_shot_created'],False if denied else None)
            self.assertEqual(row['operator_hp_loss_from_this_shot'],0 if denied else None)
            hits=[e['frame'] for e in row['trace'] if e['kind']=='caster_forced_hit_attempt']
            self.assertEqual(hits,[reach]); self.assertNotIn('unexpected_reach_at_end',[e['kind'] for e in row['trace']])

    def test_issued_arrows_reference_the_same_damage_node(self):
        n=OrdinaryDamageNode(); arrow1=n
        select=lambda source: arrow1.select_input(target_present=True,source_atk_raw=source)
        self.assertEqual(select(None),DamageInput(DamageRoute.NO_ATTACK))
        n.preprocess(120*ONE);self.assertEqual(select(None),DamageInput(DamageRoute.CACHE,120*ONE))
        n.preprocess(None);self.assertEqual(select(121*ONE),DamageInput(DamageRoute.SOURCE,121*ONE))
        arrow2=n;arrow2.preprocess(180*ONE);self.assertEqual(select(None),DamageInput(DamageRoute.CACHE,180*ONE))
        n.preprocess(0);self.assertEqual(select(None),DamageInput(DamageRoute.CACHE,0))
        self.assertEqual(n.select_input(target_present=False,source_atk_raw=1),DamageInput(DamageRoute.NO_TARGET))

    def test_countershot_creation_and_hp_write_are_separate_events(self):
        from check_issued_arrow import collect as countershots
        for row in countershots()['samples']:
            case=row['case'];self.assertEqual(row['created'],case!='before_permission')
            if not row['created']:
                self.assertIsNone(row['hit_attempt_frame']);self.assertEqual(row['operator_hp_loss'],0);continue
            self.assertEqual((row['creation_frame'],row['first_normal_move_frame'],row['hit_attempt_frame']),(2,3,5))
            formula,=[e for e in row['trace'] if e['kind']=='physical_formula_input']
            self.assertEqual(formula['attack_raw'],ONE*{'dead_ref_present':125,'null_and_resampled':150}.get(case,120))
            self.assertEqual(formula['route'],(DamageRoute.SOURCE if case=='dead_ref_present' else DamageRoute.CACHE).value)
            loss={'no_final_modifier':None,'receiver_cancelled':0}.get(case,25)
            self.assertEqual(row['operator_hp_loss'],loss)
            self.assertEqual(row['operator_hp_written_raw'],75*ONE if loss==25 else None)

    def test_hp_store_requires_nonlethal_resolved_path(self):
        from arkengine.hit_actions import ordinary_nonlethal_hp_store
        args=dict(hp_raw=100*ONE,max_hp_raw=100*ONE,alive_at_apply=True,cancelled=False,alive_at_store=True)
        for k,v in [('alive_at_apply',False),('alive_at_store',False),('cancelled',True)]:
            self.assertIsNone(ordinary_nonlethal_hp_store(**(args|{k:v}),final_delta_raw=-ONE))
        for delta in (-100*ONE,ONE):
            with self.assertRaises(ValueError):ordinary_nonlethal_hp_store(**args,final_delta_raw=delta)
        self.assertEqual(ordinary_nonlethal_hp_store(**args,final_delta_raw=-ONE//2),99*ONE+ONE//2)

    def test_unsupported_inputs_do_not_silently_pass(self):
        for pos,dt,mode in [((0,0),.03,True),((0,0,0),0,True),((float('nan'),0,0),.03,True),((0,0,0),.03,None)]:
            with self.assertRaises(ValueError):ordinary_trace_step(pos,(1,0,0),effective_dt=dt,round_position=mode)
        n=OrdinaryDamageNode()
        for bad in (True,1.5,1<<63):
            with self.assertRaises(ValueError):n.preprocess(bad)
        with self.assertRaises(ValueError):n.select_input(target_present=None,source_atk_raw=None)


if __name__=='__main__': unittest.main()
