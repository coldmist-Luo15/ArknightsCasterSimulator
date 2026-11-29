"""Leave the initial Mantra field running and recover Eyja's cost after a visible lock."""
from rolling import *
from experiment_rows import run_rows
from tools.run_caster_seeds import trial_seeds
cache=OrderedDict()
gun='w0-f0-a9-n0'
sponsor='w0-f4-a0-n0'

def setup(q,p):
    drop,tend,eend,tile,first,second,hold,skill=p
    v=deepcopy(q);moves=[]
    for a in v['actions']:
        f,u,k=a['frame'],a['operator_id'],a.get('kind','put')
        if u==E and f==2899:a=put(drop,E,tile,'l')
        if u==E and f==2953:a=out(eend,E)
        if u==T and f==2700:a=out(tend,T)
        if u==L and f==2743:a=cast(skill,L)
        if u==B and f==2455:a=cast(first,B)
        if u==B and f==2856:a=cast(second,B)
        if u==B and f==3054:a=out(hold,B)
        moves.append(a)
    return plan(dict(v,actions=moves))

def execute(job):
    i,p,war,nav=job
    if (war,nav) not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=war,map_random_seed=nav)
        if len(cache)>=3:cache.popitem(last=False)
        cache[war,nav]=q,Checkpoint(q,2150)
    q,cp=cache[war,nav];v=setup(q,p) if i else q
    b=cp.node(v['actions'],end=4510)
    if i and p[2]!=2953:
        step=b.hostile.coroutines;decided=False
        def watch():
            nonlocal decided
            step();f=b.frame
            if decided or E not in b.operators or not 2650<=f<3160:return
            if any(s.id==gun and center==(b.operators[E].row,b.operators[E].col) and end-f<=82 for end,s,center,_,_ in b.hostile.shells):
                b.actions[f].append(out(f,E));decided=True
        b.hostile.coroutines=watch
    d=b.run();es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=war,map=nav,k=d['kills'],f=d['through_frame'],stop=d['stop'],gun=dead.get(gun),sponsor=dead.get(sponsor),
                alive=[u for u in (L,M,W) if u in b.operators],hp=round(b.enemies[sponsor].hp/2**32) if sponsor in b.enemies else None)

if __name__=='__main__':
    w,tag,n,sets=map(int,sys.argv[1:]);rg=random.Random(tag)
    opts=[()]
    for t in (2700,2875,3030):
        for e in (2680,2730,2785,2845,2899):
            opts.append((e,t,3090,'D9',2455,2856,3054,2743))
    while len(opts)<sets:
        p=(rg.choice((2690,2725,2760,2810,2860,2899)),rg.choice((2700,2825,2950,3020,3080,3140)),
           rg.choice((2953,3050,3120)),rg.choice(('D9','D9','E9','F11')),
           rg.choice((2430,2455,2475)),rg.choice((2790,2810,2835,2856,2880)),
           rg.choice((3010,3054,3080,3110)),rg.choice((2680,2715,2743,2770)))
        if p not in opts:opts.append(p)
    seeds=list(trial_seeds(n,tag))
    run_rows(here/f'visible-bait-{tag}.jsonl',execute,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
