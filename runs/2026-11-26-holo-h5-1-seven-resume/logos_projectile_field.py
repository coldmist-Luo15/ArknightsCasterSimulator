"""Replace Logos's lock with an expanded field that can intercept the final caster flights."""
from rolling import *
from experiment_rows import run_rows
from tools.run_caster_seeds import trial_seeds
cache=OrderedDict()

def plan_field(q,p):
    lfirst,ld,wland,wfire,t_leave,e1,eout,b0,b1,m0,lf=p
    a=[]
    for op in q['actions']:
        u,f=op['operator_id'],op['frame']
        if u==L and f==936:op=put(f,L,'F7',ld)
        if u==L and f==1238:op=cast(lfirst,L)
        if u==L and f==2743:continue
        if u==L and f==3988:op=cast(lf,L)
        if u==L and f==9876:op=cast(9918,L)
        if u==M and f==3296:op=put(m0,M,'E9','l')
        if u==W and f==3152:op=put(wland,W,'F11','l')
        if u==W and f==3404:op=cast(wfire,W)
        if u==W and f==6642:op=cast(min(6642,wfire+2400),W)
        if u==T and f==2700:op=out(t_leave,T)
        if u==E and f==2899:op=put(e1,E,'D9','l')
        if u==E and f==2953:op=out(eout,E)
        if u==B and f==2365:op=cast(b0,B)
        if u==B and f==2455:op=cast(b1,B)
        if u==B and f in (2485,2576,2856):continue
        a.append(op)
    for at,u in ((lfirst,L),(wfire,W),(lf,L),(9918,L)):
        a.extend(cast(f,u) for f in range(at+12,at+157,12))
    return plan(dict(q,actions=a))

def play(job):
    i,p,a,b=job;key=a,b,bool(i)
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=a,map_random_seed=b)
        if i:q=plan(q,squad={L:{'operator_id':L,'skill':3,'module':'D'}})
        if len(cache)>=3:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,923)
    q,cp=cache[key];v=plan_field(q,p) if i else q
    if cp.playable:d=cp.node(v['actions'],end=6500).run()
    else:d=cp.prefix_report
    es=d['events'];killed={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                drop=killed.get('w0-f4-a0-n0'),gun=killed.get('w0-f0-a9-n0'),
                loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None))

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);r=random.Random(tag);opts=[()]
    for l in (1400,1580,1790,2140,2280,2420,2520):
        for w_at in (2760,2870,3152):
            opts.append((l,'r',w_at,w_at+480,2600,2899,2953,2365,2455,3296,4200))
    while len(opts)<64:
        l=r.choice((1410,1560,1770,2010,2140,2290,2450));w0=r.choice((2650,2730,2830,3030,3152));b0=r.choice((2325,2340,2365))
        opts.append((l,r.choice('rrrd'),w0,w0+r.choice((440,480,510,560)),r.choice((2470,2530,2630,2700)),r.choice((2850,2899,2940)),
                     r.choice((2940,2953,2990,3060)),b0,b0+r.choice((85,94,100)),r.choice((3180,3296,3370)),r.choice((3960,4090,4240,4380))))
    seeds=list(trial_seeds(n,tag))
    run_rows(here/f'logos-field-{tag}.jsonl',play,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
