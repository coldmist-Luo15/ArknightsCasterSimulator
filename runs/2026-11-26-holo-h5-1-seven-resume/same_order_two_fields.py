"""Charge both Mantra windows without changing the order in which enemy casters acquire allies."""
from rolling import *
from experiment_rows import run_rows
cache=OrderedDict()

def schedule(q,p):
    first,second,most,wolf,swap,lock,fire,boost=p
    res=[]
    for a in q['actions']:
        u,f,k=a['operator_id'],a['frame'],a.get('kind','put')
        if u==T and f==7480:a=cast(first,T)
        if u==T and f==9550:a=cast(second,T)
        if u==M and f==8656:a=cast(most,M)
        if u==W and f==9031:a=cast(wolf,W)
        if f==9576:a=dict(a,frame=swap)
        if f==9876 and u==L:a=cast(lock,L)
        if f==8708 and u==E:a=cast(fire,E)
        res.append(a)
    for start,u in [(second,T),(lock,L),(fire,E),(wolf,W)]:
        if u not in (T,L) and not boost:continue
        res.extend(cast(f,u) for f in range(start+6,start+240,6))
    return plan(dict(q,actions=res))

def sim(job):
    i,p,war,nav=job
    if (war,nav) not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=war,map_random_seed=nav)
        if len(cache)>=4:cache.popitem(last=False)
        cache[war,nav]=q,Checkpoint(q,7208)
    q,cp=cache[war,nav];v=schedule(q,p) if i else q
    if cp.playable:b=cp.node(v['actions']);d=b.run()
    else:d=cp.prefix_report
    es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None)
    return dict(i=i,params=p,battle=war,map=nav,k=d['kills'],f=d['through_frame'],stop=d['stop'],loss=loss,
                gun=dead.get('w0-f9-a1-n0'),south=dead.get('w0-f11-a6-n0'),
                ready=[e['frame'] for e in es if e['kind']=='skill_pressed' and e.get('operator_id')==T and e['frame']>7200])

if __name__=='__main__':
    w,tag,n,sets=map(int,sys.argv[1:]);rng=random.Random(tag);opts=[()]
    for first in (7218,7260,7300,7340,7380,7410,7440,7460,7480):
        for boost in (False,True):
            opts.append((first,first+2000,8656,9031,9576,9876,8708,boost))
    while len(opts)<sets:
        first=rng.randrange(7218,7481,3)
        swap=rng.choice((9445,9480,9510,9540,9576,9600))
        opts.append((first,first+rng.choice((1970,2000,2050,2090)),rng.choice((8340,8450,8580,8656,8740,8990,9240,9340)),
                     rng.choice((8930,8960,9010,9031,9070)),swap,swap+rng.choice((218,236,290,355)),rng.choice((8650,8670,8708,8750)),True))
    data=[json.loads(l) for l in (here/'pairs-271330.jsonl').read_bytes().splitlines()]
    valid=[(v['battle'],v['map']) for v in data if v['route']=='nov27-bait-clear-tail' and v['k']>=36]
    rng.shuffle(valid);seeds=list(dict.fromkeys([(304125712,365853692),(58213563,1221901548),(551317787,2086239378),*valid[:n]]))
    run_rows(here/f'two-fields-{tag}.jsonl',sim,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
