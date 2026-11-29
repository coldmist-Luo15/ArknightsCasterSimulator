"""Check whether the initial cannon can be destroyed before its second release."""
import json
from math import hypot
from time import perf_counter

from checkpoint import Checkpoint
from observed_timeline import B,E,FIRST_GUN,L,SPONSOR,cast,here,out,price,put
from study import plan


PAIRS=((1283021025,1192836086),(338834029,808196347),(577475341,1623893665),
       (1557471014,612883695),(953944070,1426910160))


def probe(q,cp,name,inputs):
    b=cp.node(inputs,end=4950)
    tick=b.hostile.coroutines
    action=False
    evac=False
    recorded=[]

    def early():
        nonlocal action,evac
        tick()
        f=b.frame
        if action and not evac and E in b.operators:
            eye=b.operators[E]
            if any(src.id==FIRST_GUN and center==(eye.row,eye.col) for _,src,center,_,_ in b.hostile.shells):
                item=out(f,E)
                b.actions[f].append(item)
                recorded.append(item)
                evac=True
        if action or f<2750 or f>3230:
            return
        gun=b.live.get(FIRST_GUN)
        clock=b.hostile.states.get(FIRST_GUN)
        if not gun or not clock or not clock.release or not 1<=clock.release-f<=4 or not clock.targets:
            return
        if b.disarmed(gun) or b.dp<price(b,E):
            return
        for r,c,t in ((3,8,'D9'),(4,8,'E9')):
            if (r,c) not in b.occupied() and hypot(gun.row-r,gun.col-c)<=2.18:
                item=put(f,E,t,'l')
                b.actions[f].append(item)
                recorded.append(item)
                action=True
                break
    b.hostile.coroutines=early
    d=b.run()
    kills={x['target']:x['frame'] for x in d['events'] if x['kind']=='enemy_killed'}
    marks=[(x['frame'],x['target'].split('_')[-1]) for x in d['events'] if x['kind']=='artillery_mark' and x['source']==FIRST_GUN]
    lost=next((x['frame'] for x in d['events'] if x['kind']=='operator_defeated' and x['operator_id']==L),None)
    result=dict(name=name,battle=q['battle_random_seed'],k=d['kills'],gun=kills.get(FIRST_GUN),sponsor=kills.get(SPONSOR),logos_lost=lost,marks=marks)
    print(json.dumps(result),flush=True)
    if kills.get(SPONSOR):
        proof=plan(q,drop=[a['frame'] for a in q['actions']],add=inputs+recorded)
        (here/f'marcille-opening-{name}-{q["battle_random_seed"]}.json').write_text(json.dumps(proof),encoding='utf8')


def run():
    ref=here/'logos-response-intercept-late-1283021025-1192836086.json'
    source=json.loads(ref.read_bytes())['request']
    for seed,terrain in PAIRS:
        q=dict(source,battle_random_seed=seed,map_random_seed=terrain)
        q=plan(q,drop=[a['frame'] for a in q['actions'] if a['operator_id']==E and a['frame']<3230])
        cp=Checkpoint(q,2000)
        probe(q,cp,'base',q['actions'])
        for full,logo in ((2420,2743),(2395,2743),(2440,2743),(2470,2743),(2455,2698),(2455,2715),(2455,2760),(2455,2775),
                          (2420,2698),(2420,2715),(2420,2760),(2395,2715),(2440,2715),(2440,2760),(2470,2715)):
            changed=plan(q,drop=[2455,2485,2576,2743,2856],add=[cast(full,B),cast(logo,L)])
            probe(q,cp,f'cast-{full}-logos-{logo}',changed['actions'])


if __name__=='__main__':
    from pinned_inputs import warm
    warm()
    run()
