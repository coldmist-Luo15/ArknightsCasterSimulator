"""Controlled CN 78.0 crossbow countershot through a supplied final HP modifier.

Not an observed battle. Factory success, phase-stamped caster lethal result,
source reference, sampled ATK and final modifier are independent inputs.
"""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from arkengine.fixed import ONE
from arkengine.frames import FrameLoop, Phase
from arkengine.hit_actions import DamageRoute, OrdinaryDamageNode, ordinary_nonlethal_hp_store
from arkengine.projectiles import ProjectileStopState, stop_on_source_check
from arkengine.spell_start import CROSSBOW_DEFAULT_ATTACK_FAMILY, EnemySpellSample, SpellGate
from arkengine.trace_motion import ordinary_trace_step
from arkengine.attack_events import OrdinaryAttackWait, WaitResult


CASES=('before_permission','dead_ref_present','dead_ref_null','null_and_resampled','receiver_cancelled','no_final_modifier')


def simulate(case):
    if case not in CASES:raise ValueError('Unknown scenario')
    loop=FrameLoop();wait=OrdinaryAttackWait(2);node=OrdinaryDamageNode();stop=ProjectileStopState()
    issued=None; alive=True; source_atk_raw=125*ONE; pos=(0,0,0); route=None; hp_loss=None; first_move=None; hit_frame=None; hp_written=None

    def lethal(l):
        nonlocal alive
        alive=False;l.emit('supplied_lethal_caster_result',shooter_alive=False)

    def objects(l):
        nonlocal pos,first_move,hit_frame,hp_loss,hp_written,route
        if l.frame==2:
            wait.on_event();l.emit('enemy_attack_event_received',event_id=19)
            if case=='before_permission':lethal(l)
        if issued is None or stop.stopped:return
        if case=='null_and_resampled' and l.frame==4:
            # An independent registration of the same node while its owner is still alive.
            # A later effect in the late phase removes the source in this fixture.
            node.preprocess(150*ONE);l.emit('supplied_node_resample',atk_raw=node.cached_atk_raw)
        src=source_atk_raw  # independent Unity-null/source-ATK input, not derived from alive
        if stop_on_source_check(stop_when_source_invalid=False,source_valid=lambda:src is not None,extra_check_to_finish=lambda:True):
            raise AssertionError('Unexpected stop on source check for this profile')
        step=ordinary_trace_step(pos,(1.08,0,0),effective_dt=143165440/2**32,round_position=True)
        if first_move is None:first_move=l.frame
        pos=step.position;l.emit('arrow_normal_move',position=pos)
        if not step.reached:return
        l.emit('arrow_spatial_reach')
        def hit():
            nonlocal route,hit_frame,hp_loss,hp_written
            hit_frame=l.frame;l.emit('arrow_forced_hit_attempt')
            result=node.select_input(target_present=True,source_atk_raw=src);route=result.route.value
            l.emit('physical_formula_input',route=route,attack_raw=result.attack_raw)
            if result.route not in (DamageRoute.SOURCE,DamageRoute.CACHE):raise AssertionError('Unexpected formula refusal')
            if case=='no_final_modifier':
                l.emit('missing_final_modifier');return
            # The actual HP modifier is a fixture input, NOT computed from result.attack_raw.
            delta=-25*ONE;l.emit('supplied_final_delta',raw=delta)
            hp_written=ordinary_nonlethal_hp_store(hp_raw=100*ONE,max_hp_raw=100*ONE,final_delta_raw=delta,
                          alive_at_apply=True,cancelled=case=='receiver_cancelled',alive_at_store=True)
            hp_loss=0 if hp_written is None else (100*ONE-hp_written)//ONE
            if hp_written is not None:l.emit('operator_hp_write',raw=hp_written)
            else:l.emit('modifier_cancelled')
        stop.stop(eliminated=False,hit_trace_at_end=True,reach_at_end=False,trace_target_valid=lambda:True,
                  deal_forced_hit=hit,on_reach=lambda:l.emit('unexpected_reach_at_end'),finish_stop=lambda:l.emit('arrow_stop_finished'))

    def spell(l):
        nonlocal issued,hp_loss
        if wait.finished or wait.poll() is WaitResult.WAIT:return
        gate=EnemySpellSample(True,alive,False,True,False,CROSSBOW_DEFAULT_ATTACK_FAMILY,False).check();l.emit('enemy_permission',result=gate.value)
        if gate is not SpellGate.PASS:
            hp_loss=0;return
        l.emit('supplied_valid_target_and_successful_factory')
        issued=l.frame;node.preprocess(120*ONE);l.emit('arrow_initialization',atk_raw=node.cached_atk_raw)
        l.emit('arrow_born_and_registered_input')  # both true before the next collection

    def late(l):
        nonlocal source_atk_raw
        if case!='before_permission' and l.frame==(4 if case=='null_and_resampled' else 2):
            lethal(l)
            if case!='dead_ref_present':source_atk_raw=None
            l.emit('supplied_source_reference',unity_null=source_atk_raw is None)

    loop.register(Phase.OBJECTS,objects);loop.register(Phase.COROUTINES,spell);loop.register(Phase.LATE_OBJECTS,late);loop.advance(5)
    return dict(case=case,created=issued is not None,creation_frame=issued,first_normal_move_frame=first_move,
                hit_attempt_frame=hit_frame,formula_route=route,operator_hp_written_raw=hp_written,operator_hp_loss=hp_loss,trace=loop.events)


def collect():
    return dict(scope='synthetic CN 78.0 countershot, not a measured battle or ATK-to-damage formula',inputs='Frame 2 deterministic coroutine read, registration/Born by next snapshot, unchanged target mount, scale 1, active movers, no expiry or elimination, no effective delay after reach. Nonlethal HP path, mode permits, no ES, no extra protections. A late lethal effect and any reference/cache change are separate inputs.',samples=[simulate(k) for k in CASES])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--out',type=Path);g.add_argument('--compare',type=Path);a=p.parse_args();data=(json.dumps(collect(),indent=2)+'\n').encode()
    if a.out:
        with a.out.open('xb') as f:f.write(data)
    elif a.compare.read_bytes()!=data:raise ValueError('Issued projectile replay differs')
    print('PASS: six conditional countershots from permission to hit/refusal or HP store')
