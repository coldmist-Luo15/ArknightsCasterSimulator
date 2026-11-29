"""Aim the initial cruise-wolf spread and vary the two occupied eastern high tiles."""
from rolling import *
from tools.run_caster_seeds import trial_seeds
from experiment_rows import run_rows
cache=OrderedDict()

def arrange(q,p):
    wt,wd,mt,md,tt,td,lt,ld,first,two,three=p
    moves=[]
    for a in q['actions']:
        u,f,k=a['operator_id'],a['frame'],a.get('kind','put')
        if u==W and f==3152:a=put(f,W,wt,wd)
        if u==M and f==3296:a=put(f,M,mt,md)
        if u==T and f==7020:a=put(f,T,tt,td)
        if u==W and f==3404:a=cast(first,W)
        if u==W and f==6642:a=cast(two,W)
        if u==W and f==9031:a=cast(three,W)
        if f==9576:
            if k=='withdraw':
                if lt==wt:continue
                a=out(f,M if lt==mt else T)
            else:a=put(f,L,lt,ld)
        moves.append(a)
    for f,u in ((first,W),(two,W),(three,W),(8708,E)):
        moves.extend(cast(at,u) for at in range(f+10,f+221,10))
    return plan(dict(q,actions=moves))

def sim(job):
    i,p,war,nav=job
    if (war,nav) not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=war,map_random_seed=nav)
        if len(cache)>=4:cache.popitem(last=False)
        cache[war,nav]=q,Checkpoint(q,3149)
    q,cp=cache[war,nav];v=arrange(q,p) if i else q
    if cp.playable:b=cp.node(v['actions']);d=b.run()
    else:d=cp.prefix_report
    es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=war,map=nav,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                drop=dead.get('w0-f4-a0-n0'),gun=dead.get('w0-f9-a1-n0'),south=dead.get('w0-f11-a6-n0'),
                loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None))

if __name__=='__main__':
    w,tag,n,settings=map(int,sys.argv[1:]);r=random.Random(tag);opts=[()]
    from itertools import permutations
    for wt,mt,tt in permutations(('F11','E9','D9')):
        for wd in ('u','d','l','r'):
            opts.append((wt,wd,mt,'l',tt,'l',mt,'u',3404,6642,9031))
    while len(opts)<settings:
        wt,mt,tt=r.sample(('F11','E9','D9'),3);two=r.choice((6390,6530,6642,6700))
        opts.append((wt,r.choice('ludr'),mt,r.choice('lld'),tt,r.choice('lllud'),r.choice((mt,tt)),r.choice('ulu'),r.choice((3300,3375,3404,3480,3540)),two,two+r.choice((2350,2390,2450))))
    rows=[json.loads(l) for l in (here/'pairs-271330.jsonl').read_bytes().splitlines()]
    pool=[(v['battle'],v['map']) for v in rows if v['route']=='nov27-bait-clear-tail' and v['k']>=36]
    r.shuffle(pool);seeds=list(dict.fromkeys([(304125712,365853692),(58213563,1221901548),(551317787,2086239378),*pool[:n]]))
    run_rows(here/f'wolf-origin-{tag}.jsonl',sim,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
