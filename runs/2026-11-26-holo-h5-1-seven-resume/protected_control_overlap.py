"""Keep the southern cannon outside splash range until Truth's second field is up."""
import json
import sys

from checkpoint import Checkpoint
from observed_timeline import E,L,M,S,T,W,cast,here,price,ready,run_caster_stage,same_inputs,tables,valid_win
from replay_southern_policy import MID,NORTH_GUN,SOUTH,WING
from study import out,plan,put


CASES=('625787789-453227734','589476853-1527080212','1407735752-1982040983','1557471014-612883695')


def play(seed):
    q=json.loads((here/f'logos-response-front-30-{seed}.json').read_bytes())['request']
    cp=Checkpoint(q,7300)
    if not cp.playable:
        return
    planned=[]
    for a in q['actions']:
        f=a['frame']; uid=a['operator_id']; k=a.get('kind')
        if uid==L and f>=9300 or uid==E and k=='skill' and f>=8500 or uid==T and k=='skill' and f>=7300 or uid==M and f>=8500:
            planned.append(f)
    for first,slow in ((7340,8656),(7370,8656),(7400,8656),(7440,8656),(7480,8656),
                       (7480,8750),(7480,8780),(7480,8810),(7480,8840),(7480,8870),(7440,8780),(7440,8810)):
        for replace in (False,True):
            req=plan(q,drop=planned,add=[cast(first,T),cast(slow,M)])
            b=cp.node(req['actions'])
            tick=b.hostile.coroutines
            flags=set()
            decisions=[]

            def act(key,a):
                flags.add(key)
                decisions.append((a['frame'],str(key)))
                b.actions[a['frame']].append(a)

            def turn():
                tick()
                f=b.frame
                if b.life<=0 or f<8580:
                    return
                eye=b.operators.get(E)
                t=b.operators.get(T)
                if eye and 'eye' not in flags and f<=9020 and ready(eye,f):
                    targets={a.id for a in b.targets(eye,eye.handler.skill_cells)}
                    if targets & WING and (MID in targets or f>=8708) and (t and t.handler.active or f>=8708):
                        act('eye',cast(f,E))
                if t and 'truth' not in flags and 9280<=f<=9990 and ready(t,f):
                    if {a.id for a in b.targets(t,t.handler.wide)} & ({SOUTH,NORTH_GUN}|WING) or f>=9800:
                        act('truth',cast(f,T))
                if 9576<=f<=10320 and 'logos' not in flags and L not in b.operators and b.ready_at[L]<=f:
                    if replace:
                        m=b.operators.get(M)
                        if m and (m.handler.active and SOUTH in b.live) and f<9800:
                            return
                        if m and (m.row,m.col)==(4,8):
                            gain=min(int(m.card['panel_attributes']['cost']),m.paid//2)
                            if b.dp+gain<price(b,L):
                                return
                            act('mostima-out',out(f,M))
                        if not m and (4,8) in b.occupied():
                            return
                        act('logos',put(f,L,'E9','u'))
                    elif b.dp>=price(b,L) and (2,5) not in b.occupied() and f>=9680:
                        act('logos',put(f,L,'C6','r'))
                for uid in (L,W):
                    actor=b.operators.get(uid)
                    if actor and uid not in flags and (uid==L or f>=11250) and ready(actor,f) and b.live:
                        if uid!=L or b.targets(actor,actor.handler.skill_cells):
                            act(uid,cast(f,uid))
            b.hostile.coroutines=turn
            r=b.run()
            leak=next(((x['target'],round(x['hp'])) for x in r['events'] if x['kind']=='enemy_escaped'),None)
            shots=[(x['frame'],x['target'].split('_')[-1]) for x in r['events'] if x['kind']=='artillery_mark' and x['source']==SOUTH and x['frame']>=9200]
            print(seed,first,slow,replace,r['kills'],r['through_frame'],leak,shots,decisions,flush=True)
            if r['kills']>=62:
                pending=[a for f,rows in b.actions.items() if f>r['through_frame'] for a in rows]
                replay=plan(req,drop=[a['frame'] for a in req['actions']],add=same_inputs(r)+pending)
                assert run_caster_stage(tables,replay)==r
                (here/f'protected-overlap-{seed}-{first}-{slow}-{int(replace)}.json').write_text(json.dumps({'request':replay,'result':r}),encoding='utf8')


if __name__=='__main__':
    from pinned_inputs import warm
    warm()
    for name in sys.argv[1:] or CASES:
        play(name)
