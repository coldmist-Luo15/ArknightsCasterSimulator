"""Bring forward Marcille's full volley while retaining Mantra's early overflow."""
from rolling import *
from experiment_rows import run_rows
from tools.run_caster_seeds import trial_seeds
prefixes=OrderedDict()

def build(q,p):
    plead,first,end,next_start,next_end,mantra,withdraw,land,catch,layout=p
    moves=[]
    for a in q['actions']:
        u,f,k=a['operator_id'],a['frame'],a.get('kind','deploy')
        if u==L and f==1238:a=cast(plead,L)
        if u==B and f<3000 and k=='skill':continue
        if u==T and f==2219:a=cast(mantra,T)
        if u==T and f==2700:a=out(withdraw,T)
        if u==E and f==2899:a=put(land,E,'D9','l')
        if u==E and f==2953:a=out(catch,E)
        if k=='deploy' and f==1662 and layout: a=put(f,B,'F7','r')
        if k=='deploy' and f==936 and layout: a=put(f,L,'F5','r')
        moves.append(a)
    moves+= [cast(first,B),cast(end,B),cast(next_start,B)]
    if next_end:moves.append(cast(next_end,B))
    return plan(dict(q,actions=moves))

def play(job):
    i,p,war,terrain=job
    cut=900
    if (war,terrain) not in prefixes:
        q=load('nov27-bait-clear-tail')
        q.update(battle_random_seed=war,map_random_seed=terrain)
        if len(prefixes)>=3:prefixes.popitem(last=False)
        prefixes[war,terrain]=q,Checkpoint(q,cut)
    q,cp=prefixes[war,terrain];v=build(q,p) if i else q
    if cp.playable:b=cp.node(v['actions'],end=4650);d=b.run()
    else:b=cp.prefix;d=cp.prefix_report
    es=d['events'];g='w0-f0-a9-n0';s='w0-f4-a0-n0'
    kills={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=war,map=terrain,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                sponsor=kills.get(s),gun=kills.get(g),logo=L in b.operators,
                hp=round(b.enemies[g].hp/2**32) if g in b.enemies else None,
                shells=[(e['frame'],e['target']) for e in es if e['kind']=='artillery_mark' and e['source']==g],
                overflow=sum(e['kind']=='elemental_hp' and e.get('source')=='mantra_s_3_overflow' for e in es))

def options():
    opts=[()]
    for layout in (False,True):
        for mantra in (2195,2219,2290):
            end=mantra+48
            for next_start,next_end in [(end+84,0),(end+94,end+430),(end+106,end+425)]:
                opts.append((1238,1970,end,next_start,next_end,mantra,2700,2844,2950,layout))
    for stop in (2285,2305,2325,2365):
        for second in (2375,2400,2430,2455):
            if second>=stop+82:opts.append((1238,2020,stop,second,0,2219,2700,2899,2953,False))
    rng=random.Random(271360)
    while len(opts)<61:
        t=rng.randrange(2150,2300,7);end=t+rng.choice((23,40,50,75,95,120))
        p=(rng.choice((1235,1238,1238,1248)),rng.choice((1850,1930,1980,2020)),end,end+rng.choice((83,90,100,122)),
           0,t,rng.choice((2700,2770,2860,2960)),rng.choice((2760,2840,2885,2899)),rng.choice((2900,2920,2953,2980)),False)
        if p not in opts:opts.append(p)
    return opts

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);seeds=list(trial_seeds(n,tag))
    run_rows(here/f'opening-overflow-{tag}.jsonl',play,[(i,p,a,b) for a,b in seeds for i,p in enumerate(options())],w)
