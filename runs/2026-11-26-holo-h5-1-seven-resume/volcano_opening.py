"""Replace the opening Mantra cycle with a Volcano that can target the stationary cannon."""
from rolling import *
from experiment_rows import run_rows
from tools.run_caster_seeds import trial_seeds
cache=OrderedDict()

def axes(q,p):
    land,tile,face0,volcano,pretreat,chant_stop,second,mantra2 = p
    outlist=[]
    opening_t=(1938,2219,2700)
    for a in q['actions']:
        f,u=a['frame'],a['operator_id']
        if u==T and f in opening_t:continue
        if u==E and f==2899:a=put(land,E,tile,face0)
        if u==E and f==2953:a=out(pretreat,E)
        if u==T and f==7020:a=put(mantra2,T,'D9','l')
        if u==B and f==2365:a=cast(chant_stop,B)
        if u==B and f==2455:a=cast(second,B)
        if u==B and f in (2485,2576,2856):continue
        outlist.append(a)
    outlist.extend(cast(f,E) for f in range(volcano,volcano+325,10) if f<pretreat)
    for f,u in ((3404,W),(3988,L),(4900,M),(5736,S),(6642,W),(8708,E)):
        outlist.extend(cast(f+dt,u) for dt in (12,24,48,72,108))
    return plan(dict(q,actions=outlist))

def sim(job):
    i,p,war,terrain=job
    if (war,terrain) not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=war,map_random_seed=terrain)
        if len(cache)>=3:cache.popitem(last=False)
        cache[war,terrain]=q,Checkpoint(q,1710)
    q,cp=cache[war,terrain];v=axes(q,p) if i else q
    if cp.playable:
        b=cp.node(v['actions'],end=4640);d=b.run()
    else:b=cp.prefix;d=cp.prefix_report
    es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'};g='w0-f0-a9-n0';s='w0-f4-a0-n0'
    return dict(i=i,params=p,battle=war,map=terrain,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                sponsor=dead.get(s),gun=dead.get(g),hp=round(b.enemies[g].hp/2**32),
                volcano=[e['frame'] for e in es if e['kind']=='volcano_mode' and e['frame']<3400],
                loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None))

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);r=random.Random(tag);opts=[()]
    for tile in ('D9','E9','F11','C6'):
        for time in (1938,2015,2120,2210):
            for dr in ('l','d'):
                opts.append((time,tile,dr,time+245,3050,2365,2455,6940))
    while len(opts)<61:
        t=r.randrange(1920,2230,13);stop=r.choice((2250,2310,2365,2410))
        opts.append((t,r.choice(('D9','E9','F11','C6')),r.choice('ldur'),t+r.choice((240,270,315,360,410)),
                     r.choice((2820,2925,3020,3125)),stop,stop+r.choice((86,100,120)),r.choice((6800,6920,7020))))
    seeds=list(trial_seeds(n,tag))
    run_rows(here/f'volcano-opening-{tag}.jsonl',sim,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
