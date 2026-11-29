"""Move the first Mantra field towards the handoff between the two wolf packs."""
from same_order_two_fields import *
from itertools import product

def future(q,p):
    w2,w3,man,short,done,first,fire,m2,extra=p
    actions=[]
    for a in q['actions']:
        uid,f=a['operator_id'],a['frame']
        if uid==T and f==7480:a=cast(man,T)
        if uid==T and f==9550:a=cast(man+2040,T)
        if uid==W and f==6642:a=cast(w2,W)
        if uid==W and f==9031:a=cast(w3,W)
        if uid==M and f==8656:a=cast(m2,M)
        if uid==B and f==7902:a=cast(short,B)
        if uid==B and f==8271:a=cast(done,B)
        if uid==E and f==8473:a=put(first,E,'C6','l')
        if uid==E and f==8708:a=cast(fire,E)
        actions.append(a)
    for u,start in ((W,w2),(W,w3),(W,w3+2300),(T,man+2040),(E,fire)):
        actions.extend(cast(t,u) for t in range(start+7,start+240,7))
    if extra:actions.extend(cast(t,E) for t in range(fire+2110,fire+2650,20))
    return plan(dict(q,actions=actions))

def play(job):
    i,p,war,nav=job
    if (war,nav) not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=war,map_random_seed=nav)
        if len(cache)>=3:cache.popitem(last=False)
        cache[war,nav]=q,Checkpoint(q,6190)
    q,cp=cache[war,nav];v=future(q,p) if i else q
    if cp.playable:b=cp.node(v['actions']);d=b.run()
    else:d=cp.prefix_report
    es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=war,map=nav,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                gun=dead.get('w0-f9-a1-n0'),south=dead.get('w0-f11-a6-n0'),
                loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None))

if __name__=='__main__':
    w,tag,n,sets=map(int,sys.argv[1:]);r=random.Random(tag);options=[()]
    for w2,man in product((6500,6642,6810),(7690,7790,7900,8020,8150,8280)):
        options.append((w2,w2+2388,man,7902,8271,8473,8708,8656,False))
    while len(options)<sets:
        w2=r.choice((6330,6430,6510,6610,6700,6790,6890));man=r.randrange(7580,8380,12)
        short=r.randrange(7780,8200,12);first=r.choice((7610,7740,7890,8120,8370,8473))
        options.append((w2,w2+r.choice((2280,2375,2460)),man,short,short+r.choice((165,245,355,404)),
                        first,first+r.choice((220,320,460,600)),r.choice((8360,8520,8656,8760,8880,9030)),True))
    data=[json.loads(l) for l in (here/'pairs-271330.jsonl').read_bytes().splitlines()]
    valid=[(v['battle'],v['map']) for v in data if v['route']=='nov27-bait-clear-tail' and v['k']>=36]
    r.shuffle(valid);seeds=list(dict.fromkeys([(304125712,365853692),(58213563,1221901548),(551317787,2086239378),*valid[:n]]))
    run_rows(here/f'late-first-field-{tag}.jsonl',play,[(i,p,a,b) for a,b in seeds for i,p in enumerate(options)],w)
