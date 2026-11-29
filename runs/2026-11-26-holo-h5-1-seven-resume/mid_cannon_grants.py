"""Try overlapping Truth's field and Volcano at the dense central cannon wave."""
import json
from time import perf_counter

from checkpoint import Checkpoint
from observed_timeline import E,L,M,NORTH_GUN,S,T,W,cast,here,ready,run_caster_stage,same_inputs,tables,valid_win
from replay_southern_policy import MID,SOUTH,WING
from study import plan,put


CASES=((1351463237,1922164518),(175956880,1527050396),(1091827621,1273982307),(1737143971,634056010),
       (1647136387,1171050375),(1635790069,1910092764),(625787789,453227734),(917981655,1482109289))


def setup(q):
    yield 'base',q,False
    existing=[a['frame'] for a in q['actions'] if a['operator_id']==E and a.get('kind')=='skill' and 8300<=a['frame']<=9010]
    for t in (7480,7525,7560,7580,7605,7630,7680,7750):
        yield f'field-{t}',plan(q,drop=[7480,9550]+existing,add=[cast(t,T)]),True
    for t in (6840,6900,6960):
        yield f'deploy-{t}',plan(q,drop=[7020,9550]+existing,add=[put(t,T,'D9','l')]),True


def run(path):
    q=json.loads(path.read_bytes())['request']
    cp=Checkpoint(q,6800)
    assert cp.playable
    best=58
    for label,c,tune in setup(q):
        start=perf_counter()
        b=cp.node(c['actions'])
        tick=b.hostile.coroutines
        pressed=set()
        stat={}

        def cover():
            tick()
            f=b.frame
            if f in (8410,8660,8760,8940,9350):
                stat[str(f)]={e: round(b.live[e].hp/2**32) if e in b.live else 0 for e in (MID,SOUTH,*sorted(WING))}
            if not tune or b.life<=0:
                return
            actor=b.operators.get(E)
            truth=b.operators.get(T)
            if 8590<=f<=9030 and actor and E not in pressed and ready(actor,f):
                targets={a.id for a in b.targets(actor,actor.handler.skill_cells)}
                sharing=truth and truth.handler.active and (actor.row,actor.col) in truth.handler.wide
                if MID in targets and sharing and (targets & WING or f>=8708) or f>=8708 and targets&({MID,SOUTH}|WING):
                    pressed.add(E)
                    stat['eye']=f
                    b.actions[f].append(cast(f,E))
            if 9550<=f<=9900 and truth and T not in pressed and ready(truth,f):
                if {a.id for a in b.targets(truth,truth.handler.wide)} & (WING|{SOUTH,NORTH_GUN}) or f>=9750:
                    pressed.add(T)
                    stat['truth']=f
                    b.actions[f].append(cast(f,T))
            wolf=b.operators.get(W)
            if f>=11250 and wolf and W not in pressed and ready(wolf,f) and any(not e.cursor.hidden for e in b.live.values()):
                pressed.add(W)
                b.actions[f].append(cast(f,W))
        b.hostile.coroutines=cover
        r=b.run()
        leak=next(((e['target'],round(e['hp'])) for e in r['events'] if e['kind']=='enemy_escaped'),None)
        record=dict(name=label,seed=q['battle_random_seed'],kills=r['kills'],leak=leak,at=r['through_frame'],stat=stat,t=round(perf_counter()-start,3))
        print(json.dumps(record),flush=True)
        if r['kills']>best:
            best=r['kills']
            pending=[a for f,row in b.actions.items() if f>r['through_frame'] for a in row]
            replay=plan(c,drop=[a['frame'] for a in c['actions']],add=same_inputs(r)+pending)
            assert run_caster_stage(tables,replay)==r
            (here/f'mid-grant-{label}-{q["battle_random_seed"]}.json').write_text(json.dumps({'request':replay,'result':r}),encoding='utf8')


if __name__=='__main__':
    import sys
    from pinned_inputs import warm
    warm()
    for seed,terrain in CASES:
        if len(sys.argv)>1 and str(seed) not in sys.argv[1:]:
            continue
        path=here/f'logos-response-normal-snow-inbound-seven-{seed}-{terrain}.json'
        if path.exists():
            run(path)
