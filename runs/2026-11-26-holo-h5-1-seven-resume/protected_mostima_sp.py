"""Check whether Mostima X buys Truth's second field before the southern shell."""
import json
import sys

from checkpoint import Checkpoint
from observed_timeline import E,J,L,M,S,T,W,cast,here,price,ready,run_caster_stage,same_inputs,tables,valid_win
from replay_southern_policy import MID,SOUTH,WING
from study import out,plan,put


CASES=('625787789-453227734','589476853-1527080212','1557471014-612883695','1407735752-1982040983')
FIRST_SET={f'w0-f{g}-a0-n{i}' for g in (5,6) for i in range(3)}


def play(seed):
    q=json.loads((here/f'logos-response-front-30-{seed}.json').read_bytes())['request']
    q=plan(q,squad={M:{'operator_id':M,'skill':3,'module':'X','module_level':3}})
    cp=Checkpoint(q,3280)
    assert cp.playable
    late=[a['frame'] for a in q['actions'] if a['frame']>=8450 and (a['operator_id']==L or a['operator_id']==M or a['operator_id']==T or a['operator_id']==E and a.get('kind')=='skill')]
    for jam in (5140,5250,5350,5415):
        for first in (4620,4730,4900):
            candidate=plan(q,drop=late+[4900,5415],add=[put(jam,J,'E5','l')])
            b=cp.node(candidate['actions'])
            tick=b.hostile.coroutines
            used=set()
            decisions=[]

            def act(key,a):
                used.add(key)
                decisions.append((a['frame'],key))
                b.actions[a['frame']].append(a)

            def follow():
                tick()
                f=b.frame
                if b.life<=0 or f<first:
                    return
                key=b.operators.get(M)
                if key and ('mostima-first' not in used and f<=5000 or 'mostima-late' not in used and 8400<=f<=8900) and ready(key,f):
                    targets={e.id for e in b.targets(key,key.handler.ranges[True])}
                    if f<5000 and targets & FIRST_SET:
                        act('mostima-first',cast(f,M))
                    elif f>=8400 and targets & ({MID,SOUTH}|WING):
                        act('mostima-late',cast(f,M))
                eye=b.operators.get(E)
                if eye and 'eye' not in used and 8560<=f<=8920 and ready(eye,f):
                    if {e.id for e in b.targets(eye,eye.handler.skill_cells)} & ({MID,SOUTH}|WING):
                        act('eye',cast(f,E))
                truth=b.operators.get(T)
                if truth and 'truth' not in used and 9000<=f<=9840 and ready(truth,f):
                    targets={e.id for e in b.targets(truth,truth.handler.wide)}
                    if targets & ({SOUTH}|WING):
                        act('truth',cast(f,T))
                if f>=9576 and 'logo' not in used and L not in b.operators and b.ready_at[L]<=f and b.dp>=price(b,L):
                    if key and f<9730 and SOUTH in b.live:
                        return
                    if key:
                        act('out',out(f,M))
                    act('logo',put(f,L,'E9','u'))
                if L in b.operators and 'logo-skill' not in used and ready(b.operators[L],f) and b.targets(b.operators[L],b.operators[L].handler.skill_cells):
                    if f>=9870:
                        act('logo-skill',cast(f,L))
                if f>=11000 and W in b.operators and 'wolf' not in used and b.live and ready(b.operators[W],f):
                    act('wolf',cast(f,W))
            b.hostile.coroutines=follow
            r=b.run()
            leak=next(((e['target'],round(e['hp'])) for e in r['events'] if e['kind']=='enemy_escaped'),None)
            print(seed,jam,first,r['kills'],r['through_frame'],leak,decisions,flush=True)
            if r['kills']>=62:
                pending=[a for f,row in b.actions.items() if f>r['through_frame'] for a in row]
                replay=plan(candidate,drop=[a['frame'] for a in candidate['actions']],add=same_inputs(r)+pending)
                assert run_caster_stage(tables,replay)==r
                (here/f'protected-sp-{seed}-{jam}-{first}.json').write_text(json.dumps({'request':replay,'result':r}),encoding='utf8')


if __name__=='__main__':
    from pinned_inputs import warm
    warm()
    for seed in sys.argv[1:] or CASES:
        play(seed)
