"""Conditional two-sided replay; supplied hit outcomes are not calculated damage."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from arkengine.attack_events import OrdinaryAttackWait, WaitResult
from arkengine.frames import FrameLoop, Phase
from arkengine.projectiles import ProjectileStopState
from arkengine.spell_start import CROSSBOW_DEFAULT_ATTACK_FAMILY, EnemySpellSample, SpellGate
from arkengine.trace_motion import ordinary_trace_step


# Effective Δt from the frozen TimeManager, moveScale=1. The first effective
# object tick is an INPUT, not derived from the animation time or birth frame.
DT = 143165440 / 2**32


def replay(path, outcome, read_frame):
    if path not in ('stationary', 'retreating') or outcome not in ('lethal','nonlethal','cancelled') or read_frame not in (2,3,4):
        raise ValueError('Outside this paired fixture')
    loop=FrameLoop(); wait=OrdinaryAttackWait(read_frame); stop=ProjectileStopState()
    owner=EnemySpellSample(True,True,False,True,False,CROSSBOW_DEFAULT_ATTACK_FAMILY,False)
    position=(0.,0.,0.); gate=None; first_reach=None

    def objects(l):
        nonlocal position,first_reach
        if l.frame==read_frame:
            wait.on_event(); l.emit('enemy_attack_event_received',event_id=19)
        if stop.stopped:return
        # Model an already airborne Default attack with a valid mount at each sample.
        target=(1.08 if path=='stationary' or l.frame==1 else 1.5,0.,0.)
        step=ordinary_trace_step(position,target,effective_dt=DT,round_position=True)
        position=step.position; l.emit('caster_projectile_move',position=position,target=target)
        if not step.reached:return
        first_reach=l.frame; l.emit('caster_projectile_spatial_reach')
        # No hit-on-reach, no effective post-reach delay, no prior hit, no
        # elimination, no callback mutating the target. Stop CAN force a hit.
        def forced_hit():
            nonlocal owner
            l.emit('caster_forced_hit_attempt')
            l.emit('resolver_input',outcome=outcome)  # successful/cancelled pipeline explicitly supplied
            if outcome=='lethal':
                owner=replace(owner,owner_alive=False);l.emit('enemy_alive_changed',alive=False)
        stop.stop(eliminated=False,hit_trace_at_end=True,reach_at_end=False,trace_target_valid=lambda:True,
                  deal_forced_hit=forced_hit,on_reach=lambda:l.emit('unexpected_reach_at_end'),
                  finish_stop=lambda:l.emit('caster_projectile_stop_finished'))

    def resume(l):
        nonlocal gate
        if wait.finished:return
        why=wait.poll();l.emit('enemy_wait_poll',result=why.value)
        if why is WaitResult.WAIT:return
        gate=owner.check();l.emit('enemy_permission',result=gate.value)

    loop.register(Phase.OBJECTS,objects); loop.register(Phase.COROUTINES,resume); loop.advance(5)
    assert first_reach is not None and gate is not None
    denied=gate is not SpellGate.PASS
    return dict(target_path=path,resolved_caster_effect_input=outcome,enemy_read_frame=read_frame,
                caster_first_reach_frame=first_reach,enemy_permission=gate.value,
                enemy_shot_created=False if denied else None,operator_hp_loss_from_this_shot=0 if denied else None,trace=loop.events)


def collect():
    return dict(version='CN 78.0 base implementations; synthetic game frames, not measured frames',
                inputs='Existing Eyja Default projectile; first effective move on game frame 1, valid mount, frozen dt, scale=1, deterministic rounding. Active object and normal stop, effective projectile_delay_time=0, callback does not alter flight. Hit outcome and its delivery within the object pass are stipulated, not a damage formula. Previously yielded, uncancelled enemy cast reads permission in the deterministic coroutine pass.',
                samples=[replay(p,o,f) for p in ('stationary','retreating') for o in ('lethal','nonlethal','cancelled') for f in (2,3,4)])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--out',type=Path);g.add_argument('--compare',type=Path);a=p.parse_args()
    data=(json.dumps(collect(),indent=2)+'\n').encode()
    if a.out:
        with a.out.open('xb') as f:f.write(data)
    elif a.compare.read_bytes()!=data:raise ValueError('Paired replay differs')
    print('PASS: 18 conditional Default projectile / crossbow spell traces')
