"""Use the SP and slow aura from the opening instead of relying on an early Mantra chain."""
from rolling import *
from experiment_rows import run_rows
from tools.run_caster_seeds import trial_seeds
cache=OrderedDict()

def build(q,p):
    site,face0,at,mcast,bcut,bfull,l2,l3,ep,ew,tp,tcast,phase=p
    moves=[]
    for a in q['actions']:
        u,f,k=a['operator_id'],a['frame'],a.get('kind','deploy')
        if u==T and f in (1938,2219,2700):continue
        if u==M and f==3296:a=put(at,M,site,face0)
        if u==M and f==4900:a=cast(mcast,M)
        if u==T and f==7020:a=put(tp,T,'E9' if site=='D9' else 'D9','l')
        if u==T and f==7480:a=cast(tcast,T)
        if u==B and f in (2485,2576,2856):continue
        if u==B and f==2365:a=cast(bcut,B)
        if u==B and f==2455:a=cast(bfull,B)
        if u==L and f==2743:a=cast(l2,L)
        if u==L and f==3988:a=cast(l3,L)
        if u==E and f==2899:a=put(ep,E,'E9' if site=='D9' else 'D9','l')
        if u==E and f==2953:a=out(ew,E)
        if u==E and f==8473 and site=='C6':a=put(f,E,'E9','l')
        if u==J and f==5415 and site=='E5':a=put(f,J,'C6','l')
        if u==L and f==9576:
            a=put(f,L,site if site!='E5' else 'E9','u')
        moves.append(a)
    for f,u in ((mcast,M),(l2,L),(l3,L),(3404,W),(phase,M),(tcast,T)):
        moves.extend(cast(f+d,u) for d in (0,11,23,45,63,81,114,145,180))
    return plan(dict(q,actions=moves))

def play(job):
    i,p,a,b=job;key=a,b
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=a,map_random_seed=b)
        if len(cache)>=3:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,1860)
    q,cp=cache[key];v=build(q,p) if i else q
    if cp.playable:
        state=cp.node(v['actions'],end=5800);d=state.run()
    else:state=cp.prefix;d=cp.prefix_report
    es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                drop=dead.get('w0-f4-a0-n0'),gun=dead.get('w0-f0-a9-n0'),most=M in state.operators,
                loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None))

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);rng=random.Random(tag);opts=[()]
    for site,face0 in [('E5','l'),('D9','l'),('C6','l'),('C6','r'),('E9','l')]:
        for mcast in (2780,2870,3010,3570):
            opts.append((site,face0,2090,mcast,2365,2455,2630,3940,2899,2953,7020,7480,8500))
    while len(opts)<68:
        site=rng.choice(('E5','E5','E9','D9','C6','C6'))
        bcut=rng.choice((2250,2290,2325,2365));l2=rng.choice((2420,2520,2610,2690,2743))
        opts.append((site,rng.choice('lldru'),rng.choice((2090,2140,2210,2290)),rng.choice((2700,2800,2940,3090,3310)),
                     bcut,bcut+rng.choice((84,99,122)),l2,rng.choice((3850,3940,3990,4060)),rng.choice((2820,2875,2899,3000)),
                     rng.choice((2953,3020,3060)),7020,7480,8500))
    seeds=list(trial_seeds(n,tag))
    run_rows(here/f'open-mostima-{tag}.jsonl',play,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
