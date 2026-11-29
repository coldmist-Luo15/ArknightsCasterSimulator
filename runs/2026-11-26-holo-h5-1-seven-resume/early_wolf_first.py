"""Deploy the global damage dealer before the artillery bait so her first pack arrives earlier."""
from rolling import *
from tools.run_caster_seeds import trial_seeds
from experiment_rows import run_rows
cache=OrderedDict()

def edit(q,p):
    wc,ws,md,ld,ey,ret,td,wdirection,mt,bt=p
    actions=[]
    for a in q['actions']:
        u,f=a['operator_id'],a['frame']
        if u==W and f==3152:a=put(wc,W,'F11',wdirection)
        if u==W and f==3404:a=cast(ws,W)
        if u==M and f==3296:a=put(md,M,'E9','l')
        if u==L and f==2743:a=cast(ld,L)
        if u==E and f==2899:a=put(ey,E,'D9','l')
        if u==E and f==2953:a=out(ret,E)
        if u==T and f==2700:a=out(td,T)
        if u==M and f==4900:a=cast(mt,M)
        if u==B and f==3054:a=out(bt,B)
        actions.append(a)
    for start,uid in ((ws,W),(ld,L),(3988,L),(mt,M)):
        actions.extend(cast(f,uid) for f in range(start+9,start+220,9))
    return plan(dict(q,actions=actions))

def sim(job):
    i,p,war,nav=job
    if (war,nav) not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=war,map_random_seed=nav)
        if len(cache)>=3:cache.popitem(last=False)
        cache[war,nav]=q,Checkpoint(q,2565)
    q,cp=cache[war,nav];v=edit(q,p) if i else q
    if cp.playable:b=cp.node(v['actions'],end=5200);d=b.run()
    else:d=cp.prefix_report;b=cp.prefix
    es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'};sp='w0-f4-a0-n0';gun='w0-f0-a9-n0'
    return dict(i=i,params=p,battle=war,map=nav,k=d['kills'],f=d['through_frame'],stop=d['stop'],sponsor=dead.get(sp),
                hp=round(b.enemies[sp].hp/2**32) if sp in b.enemies else None,gun=dead.get(gun),
                alive=[u for u in (L,M,W) if u in b.operators],
                misses=[(e['frame'],e['operator_id'],e['reason']) for e in es if e['kind']=='deploy_rejected'])

if __name__=='__main__':
    w,tag,n,sets=map(int,sys.argv[1:]);r=random.Random(tag);opts=[()]
    for wd in (2650,2702,2750,2820,2880):
        for skill in (3070,3160,3240,3340):
            opts.append((wd,skill,3296,2743,2899,2953,2649,'l',4900,3054))
    while len(opts)<sets:
        wind=r.choice((2620,2675,2704,2770,2800,2845,2900))
        opts.append((wind,wind+r.choice((275,345,420,510,625)),r.choice((3070,3150,3240,3296,3380,3460)),r.choice((2660,2720,2743,2780)),
                     r.choice((2770,2800,2850,2880,2899,2925)),r.choice((2925,2953,2990,3050)),r.choice((2580,2640,2700,2750)),r.choice('llld'),
                     r.choice((4140,4500,4750,4900)),r.choice((3020,3054,3080))))
    seeds=list(trial_seeds(n,tag))
    run_rows(here/f'early-wolf-first-{tag}.jsonl',sim,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
