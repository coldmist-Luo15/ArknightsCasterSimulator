"""Test an earlier Mostima handoff funded by voluntary retreats after the first shell."""
import json
import sys
from math import hypot

from checkpoint import Checkpoint
from observed_timeline import B,E,FIRST_GUN,M,SPONSOR,W,cast,here,price,ready,run_caster_stage,same_inputs,tables,valid_win
from study import out,plan,put


SEEDS=('1407735752-1982040983','625787789-453227734','1557471014-612883695','589476853-1527080212')
FLYERS={f'w0-f{wave}-a0-n{k}' for wave in (5,6) for k in range(3)}


def run(seed):
    q=json.loads((here/f'logos-response-front-30-{seed}.json').read_bytes())['request']
    cp=Checkpoint(q,2900)
    if not cp.playable:
        return
    for lead,first_key,leave_book in ((0,False,False),(3010,False,False),(3054,False,False),(3090,False,False),(3130,False,False),(3190,False,False),
                                      (3010,True,False),(3054,True,False),(3100,True,False),(3190,True,False),(3040,True,True)):
        changed=plan(q,drop=[3296]+([4900] if first_key else [])+([3054] if leave_book else [])) if lead else q
        b=cp.node(changed['actions'])
        tick=b.hostile.coroutines
        steps=set()
        issued=[]

        def act(name,a):
            steps.add(name)
            issued.append(a)
            b.actions[a['frame']].append(a)

        def turn():
            tick()
            f=b.frame
            if not lead or b.life<=0:
                return
            if leave_book and 2960<=f<=3080 and B in b.operators and 'book' not in steps:
                if FIRST_GUN in b.enemies and FIRST_GUN not in b.live or f==3080:
                    act('book',out(f,B))
            if lead<=f<=3370 and 'enter' not in steps and b.dp>=price(b,M):
                shells=any(hypot(r-4,c-8)<=1.5 for _,_,(r,c),_,_ in b.hostile.shells)
                first=b.live.get(FIRST_GUN)
                safe=not shells and not (4,8) in b.occupied() and (not first or f>=3275)
                if safe:
                    act('enter',put(f,M,'E9','l'))
            m=b.operators.get(M)
            if first_key and 4530<=f<=4900 and m and 'key' not in steps and ready(m,f):
                targets=b.targets(m,m.handler.ranges[True])
                if any(e.id in FLYERS for e in targets) or f==4900:
                    act('key',cast(f,M))
        b.hostile.coroutines=turn
        r=b.run()
        leak=next(((e['target'],round(e['hp'])) for e in r['events'] if e['kind']=='enemy_escaped'),None)
        kills={e['target']:e['frame'] for e in r['events'] if e['kind']=='enemy_killed'}
        print(seed,lead,first_key,leave_book,r['kills'],r['through_frame'],leak,kills.get(SPONSOR),issued,flush=True)
        if lead and (r['kills']>=62 or valid_win(r)):
            pending=[a for f,steps_at in b.actions.items() if f>r['through_frame'] for a in steps_at]
            proof=plan(changed,drop=[a['frame'] for a in changed['actions']],add=same_inputs(r)+pending)
            assert run_caster_stage(tables,proof)==r
            (here/f'protected-refund-{seed}-{lead}-{int(first_key)}.json').write_text(json.dumps({'request':proof,'result':r}),encoding='utf8')


if __name__=='__main__':
    from pinned_inputs import warm
    warm()
    for seed in sys.argv[1:] or SEEDS:
        run(seed)
