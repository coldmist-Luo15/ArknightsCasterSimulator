"""Check the south decoy's protection elapsed before the cannon reselects at release."""
import json
import sys

from checkpoint import Checkpoint
from observed_timeline import L,M,T,W,cast,here,price,ready,run_caster_stage,same_inputs,tables,valid_win
from replay_southern_policy import SOUTH
from study import out,plan,put


CASES=('625787789-453227734','589476853-1527080212','1407735752-1982040983','1557471014-612883695',
       '628155088-196929602','917981655-1482109289','953944070-1426910160','551317787-2086239378')


def play(seed,trace=False):
    q=json.loads((here/f'logos-response-front-30-{seed}.json').read_bytes())['request']
    changed=plan(q,drop=[5754],add=[out(5702,L)])
    cp=Checkpoint(changed,9360)
    assert cp.playable
    for f in ((0,) if trace else (0,9379,9390,9400,9408,9413,9418,9423,9428,9433,9438,9443)):
        v=changed
        if f:
            drop=[a['frame'] for a in q['actions'] if a['frame']>=9360 and (a['operator_id']==L or a['operator_id']==M and a.get('kind')=='withdraw')]
            v=plan(v,drop=drop,add=[put(f,L,'C6','r')])
        b=cp.node(v['actions'])
        tick=b.hostile.coroutines
        pressed=set()

        def turn():
            tick()
            if b.life==0:
                return
            step=b.frame
            gun=b.live.get(SOUTH)
            if trace and step in (9376,9390,9400,9410,9415,9420,9425,9430,9435,9440,9445,9450,9455,9460,9465,9475):
                clock=b.hostile.states.get(SOUTH)
                if gun and clock:
                    print(seed,step,round(gun.row,3),round(gun.col,3),round(gun.hp/2**32),clock.release,clock.ready,
                          bool(b.mantra and b.mantra.can_interrupt(gun)),L in b.operators,b.dp,flush=True)
            if not f or step<9500:
                return
            logo=b.operators.get(L)
            if logo and L not in pressed and ready(logo,step) and b.targets(logo,logo.handler.skill_cells):
                b.actions[step].append(cast(step,L))
                pressed.add(L)
            wolf=b.operators.get(W)
            if step>=11250 and wolf and W not in pressed and ready(wolf,step) and b.live:
                b.actions[step].append(cast(step,W))
                pressed.add(W)
        b.hostile.coroutines=turn
        r=b.run()
        target=next(((x['target'],round(x['hp'])) for x in r['events'] if x['kind']=='enemy_escaped'),None)
        marks=[(x['frame'],x['target'].split('_')[-1]) for x in r['events'] if x['kind']=='artillery_mark' and x['source']==SOUTH and 9370<=x['frame']<=10000]
        print(seed,'screen',f,r['kills'],r['through_frame'],target,marks,flush=True)
        if (r['kills']>=62 and f and not any((here/f'protected-screen-{seed}-{other}.json').exists() for other in (9379,9390,9400,9408,9413,9418,9423,9428,9433,9438,9443))) or valid_win(r):
            pending=[a for t,row in b.actions.items() if t>r['through_frame'] for a in row]
            proof=plan(v,drop=[a['frame'] for a in v['actions']],add=same_inputs(r)+pending)
            assert run_caster_stage(tables,proof)==r
            (here/f'protected-screen-{seed}-{f}.json').write_text(json.dumps({'request':proof,'result':r}),encoding='utf8')


if __name__=='__main__':
    from pinned_inputs import warm
    warm()
    args=[x for x in sys.argv[1:] if x!='trace']
    for seed in args or CASES:
        play(seed,'trace' in sys.argv[1:])
