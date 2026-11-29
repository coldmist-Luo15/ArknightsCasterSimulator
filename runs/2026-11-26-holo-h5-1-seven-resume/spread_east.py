"""Separate Mantra from Mostima while preserving the proven opening and E5 device."""
from itertools import permutations
from early_logos_cycle import *
memory=OrderedDict()

def spread(q,p):
    spots,dirs,order,tf,ef,jump=p
    moves={op:(spot,direction) for op,spot,direction in zip((S,B,T,E),spots,dirs)}
    times=dict(zip(order,(5448,6426,7020)))
    req=[]
    for a in q['actions']:
        u,f,k=a['operator_id'],a['frame'],a.get('kind','put')
        if k=='put' and u in moves and 5400<f<9400:
            t,dir_=moves[u]
            a=put(times.get(u,ef),u,t,dir_)
        if k=='withdraw' and u==L and f==5754 and moves[order[0]][0]=='F7':
            a=out(5420,L)
        if u==T and k=='skill' and f==7480:a=cast(tf,u)
        if u==S and k=='skill' and f==5736 and times[S]>5448:a=cast(times[S]+290,u)
        req.append(a)
    if jump:
        for a in tuple(req):
            u,f=a['operator_id'],a['frame']
            if a.get('kind')=='skill' and u in (T,E,M,S,W,L) and f>7000:
                req.extend(cast(f+d,u) for d in range(10,181,10))
    return plan(dict(q,actions=req))

def sim(job):
    i,p,war,nav=job
    if (war,nav) not in memory:
        q=load('nov27-bait-clear-tail')
        q.update(battle_random_seed=war,map_random_seed=nav)
        if len(memory)>=3:memory.popitem(last=False)
        memory[war,nav]=q,Checkpoint(q,5416)
    q,cp=memory[war,nav];v=spread(q,p) if i else q
    if cp.playable:
        b=cp.node(v['actions']);d=b.run()
    else:d=cp.prefix_report
    es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    fall={e['operator_id']:e['frame'] for e in es if e['kind']=='operator_defeated' and e['frame']>5415}
    return dict(i=i,params=p,battle=war,map=nav,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                gun=dead.get('w0-f9-a1-n0'),south=dead.get('w0-f11-a6-n0'),T=fall.get(T),M=fall.get(M),E=fall.get(E),J=fall.get(J))

if __name__=='__main__':
    w,tag,n,sets=map(int,sys.argv[1:]);rng=random.Random(tag)
    spots0=('F5','F7','D9','C6')
    headings={'F5':'r','F7':'l','D9':'l','C6':'r'}
    opts=[()]
    for layout in permutations(spots0):
        opts.append((layout,tuple(headings[t] for t in layout),(S,B,T),7480,8473,True))
    while len(opts)<sets:
        layout=rng.sample(spots0,4)
        dirs=[rng.choice({'F5':'rrrd','F7':'llld','D9':'llld','C6':'rrrul'}[t]) for t in layout]
        order=rng.choice(((S,B,T),(S,B,T),(S,T,B),(S,T,B),(B,S,T),(T,S,B)))
        # Earliest card returns permit Snow after F5340, Marcille after F6410, Mantra after F6050.
        if order[0]!=S:continue
        opts.append((layout,dirs,order,rng.choice((7300,7420,7480,7550)),rng.choice((7850,8100,8280,8473,8670)),True))
    data=[json.loads(l) for l in (here/'pairs-271330.jsonl').read_bytes().splitlines()]
    valid=[(v['battle'],v['map']) for v in data if v['route']=='nov27-bait-clear-tail' and v['k']>=36]
    rng.shuffle(valid);seeds=list(dict.fromkeys([(304125712,365853692),(58213563,1221901548),(551317787,2086239378),*valid[:n]]))
    run_rows(here/f'spread-east-{tag}.jsonl',sim,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
