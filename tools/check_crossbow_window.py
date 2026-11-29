"""Replay conditional spell-permission windows using the project's 30-Hz frame loop.

Synthetic inputs (not a measured battle): a previously subscribed and yielded wait,
known update phase for the caster effect, one fixed target, and the initialized Default._attack family.
No estimate or assumption of a successful projectile spawn after permission passes.
"""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from arkengine.attack_events import OrdinaryAttackWait, WaitResult
from arkengine.frames import FrameLoop, Phase
from arkengine.spell_start import CROSSBOW_DEFAULT_ATTACK_FAMILY, EnemySpellSample, SpellGate


def trace(effect, change_frame, change_phase, *, deliver=True):
    values={'none':{}, 'nonlethal':{'owner_alive':True}, 'lethal':{'owner_alive':False},
            'palsy':{'effective_palsy':True}, 'immune':{'effective_palsy':False}}
    if change_phase not in (Phase.OBJECTS,Phase.LATE_OBJECTS) or change_frame not in (1,2,3):
        raise ValueError('Outside controlled fixture')
    delta=values[effect];loop=FrameLoop();wait=OrdinaryAttackWait(2)
    sample=EnemySpellSample(owner_ref_valid=True,owner_alive=True,ignore_owner_dead=False,
                            ability_present=True,ignore_palsy_interrupt=False,
                            family_group=CROSSBOW_DEFAULT_ATTACK_FAMILY,effective_palsy=False)
    verdict=None
    def change(l):
        nonlocal sample
        if l.frame==change_frame and l.phase==change_phase and effect!='none':
            sample=replace(sample,**delta);l.emit('resolved_effect_input',effect=effect)
    def objects(l):
        if deliver and l.frame==2:
            wait.on_event();l.emit('entity_event_received',event_id=19)
        change(l)
    def resume(l):
        nonlocal verdict
        if wait.finished:return
        why=wait.poll();l.emit('wait_poll',outcome=why.value)
        if why is WaitResult.WAIT:return
        verdict=sample.check();l.emit('spell_permission',result=verdict.value)
    loop.register(Phase.OBJECTS,objects);loop.register(Phase.COROUTINES,resume);loop.register(Phase.LATE_OBJECTS,change)
    loop.advance(3)
    return {'effect':effect,'change_frame':change_frame,'change_phase':change_phase.name,'event_supplied':deliver,
            'trace':loop.events,'permission':verdict.value,
            # False only where the path was excluded; deliberately do not fill success on PASS.
            'this_shot_created':None if verdict is SpellGate.PASS else False,
            'this_shot_persisted':None if verdict is SpellGate.PASS else False,
            'this_shot_hit_processed':None if verdict is SpellGate.PASS else False,
            'hp_loss_from_this_shot':None if verdict is SpellGate.PASS else 0}


def collect():
    return {'scope':'CN 78.0 conditional fixture, not a time-aligned game, assumes an uncancelled/resumed waiter',
            'samples':[trace(effect,frame,phase) for effect in ('none','nonlethal','lethal','palsy','immune')
                       for frame,phase in [(1,Phase.OBJECTS),(2,Phase.OBJECTS),(2,Phase.LATE_OBJECTS),(3,Phase.OBJECTS)]]
                      +[trace('none',2,Phase.OBJECTS,deliver=False)]}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group();g.add_argument('--out',type=Path);g.add_argument('--compare',type=Path);args=p.parse_args()
    data=(json.dumps(collect(),indent=2)+'\n').encode()
    if args.out:
        with args.out.open('xb') as f:f.write(data)
    elif args.compare:
        if args.compare.read_bytes()!=data:raise ValueError('Replay differs')
        print('PASS: 21 conditional window traces')
    else: print(data.decode(),end='')
