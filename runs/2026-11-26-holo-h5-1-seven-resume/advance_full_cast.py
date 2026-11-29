"""Finish the full chant before the second shot, with deployment on the first visible wind-up."""
from rolling import *
from experiment_rows import run_rows
from tools.run_caster_seeds import trial_seeds
from respond_cannon import react
cache=OrderedDict()

def opening(q,p):
    end,full,man,where,ey,cut=p
    outlist=[]
    for a in q['actions']:
        f,u=a['frame'],a['operator_id']
        if u==B and f in (2485,2576,2856):continue
        if u==B and f==2365:a=cast(end,B)
        if u==B and f==2455:a=cast(full,B)
        if u==T and f==2219:a=cast(man,T)
        if u==E and f==2899:a=put(f if where else ey,E,'D9','l')
        if u==E and f==2953:a=out(cut,E)
        outlist.append(a)
    return plan(dict(q,actions=outlist))

def play(job):
    i,p,war,nav=job
    if (war,nav) not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=war,map_random_seed=nav)
        if len(cache)>=4:cache.popitem(last=False)
        cache[war,nav]=q,Checkpoint(q,2018)
    q,cp=cache[war,nav];v=opening(q,p) if i else q
    if cp.playable:
        b=cp.node(v['actions'],end=4600)
        if i and p[3]:react(b,(('D9','l'),False,None,None))
        d=b.run()
    else:b=cp.prefix;d=cp.prefix_report
    es=d['events'];g='w0-f0-a9-n0';s='w0-f4-a0-n0';dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=war,map=nav,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                sponsor=dead.get(s),cannon=dead.get(g),logo=L in b.operators,
                hits=[e['frame'] for e in es if e.get('target')==g and e['kind']=='marcil_blast'],
                shell=[(e['frame'],e['target']) for e in es if e['kind']=='artillery_mark' and e.get('source')==g])

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);r=random.Random(tag);opts=[()]
    for stop in (2265,2285,2305,2325,2345,2365):
        for offset in (78,86,95,112):
            for reactive in (False,True):
                opts.append((stop,stop+offset,2219,reactive,2899,2953))
    while len(opts)<68:
        m=r.choice((2160,2190,2219,2227,2260))
        s=r.randrange(max(m+32,2240),2390,7)
        opts.append((s,s+r.choice((82,90,100)),m,r.choice((True,False)),r.choice((2820,2870,2899)),2953))
    seeds=list(trial_seeds(n,tag))
    run_rows(here/f'advance-full-{tag}.jsonl',play,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
