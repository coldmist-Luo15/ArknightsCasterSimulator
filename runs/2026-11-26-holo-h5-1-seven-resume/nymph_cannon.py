"""Use Nymph's repeatable fear for the first artillery and Mantra's ally grants."""
from rolling import *
from experiment_rows import run_rows
from tools.run_caster_seeds import trial_seeds
cache=OrderedDict()
cannon='w0-f0-a9-n0'

def setup(q,p):
    land,tile,dr,leave,smove,tplace,td,tt,ti,cold,e0,cast_mode=p
    a=[]
    for x in q['actions']:
        u,f,k=x['operator_id'],x['frame'],x.get('kind','deploy')
        if u==B:continue
        if u==S and f==1670:x=out(smove,S)
        if u==S and f==5448:x=put(smove+3676,S,'F5','r')
        if u==S and f==5736:x=cast(smove+3945,S)
        if u==T and f==1938:x=put(tt,T,tplace,td)
        if u==T and f==2219:x=cast(ti,T)
        if u==E and f==2899:x=put(e0,E,'D9' if tile!='D9' else 'E9','l')
        a.append(x)
    a.append(put(land,N,tile,dr))
    if leave:a.append(out(leave,N))
    if cold:a.append(cast(cold,S))
    for u,f in [(W,3404),(L,3988),(M,4900),(S,smove+3945)]:
        a.extend(cast(t,u) for t in range(f+12,f+145,12))
    return plan(dict(q,actions=a))

def direct(b,p):
    old=b.hostile.coroutines;mode=p[-1];last=-500
    def watch():
        nonlocal last
        old();f=b.frame
        if f%4 or f<2020:return
        a=b.operators.get(N)
        if not a or f-last<42 or not ready(a,f):return
        rows=b.targets(a,a.handler.cells[0])
        if not rows:return
        target=rows[0]
        if mode=='cannon' and target.id!=cannon:return
        if mode=='unafraid' and getattr(target,'wolf_fear',None) and target.wolf_fear.buffs:return
        b.actions[f].append(cast(f,N));last=f
    b.hostile.coroutines=watch

def play(job):
    i,p,war,nav=job;key=war,nav,bool(i)
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=war,map_random_seed=nav)
        if i:q=plan(q,squad={B:{'operator_id':N,'skill':2,'module':'X'}})
        if len(cache)>=3:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,1590)
    q,cp=cache[key];v=setup(q,p) if i else q
    if cp.playable:
        b=cp.node(v['actions'],end=6000)
        if i:direct(b,p)
        d=b.run()
    else:d=cp.prefix_report
    es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=war,map=nav,k=d['kills'],f=d['through_frame'],stop=d['stop'],drop=dead.get('w0-f4-a0-n0'),
                cannon=dead.get(cannon),shells=[e['frame'] for e in es if e['kind']=='artillery_mark' and e['source']==cannon])

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);rng=random.Random(tag);opts=[()]
    for land,tile,dr in [(1655,'E9','r'),(1655,'E9','u'),(1655,'D9','u'),(1655,'F5','d'),(1655,'C6','l')]:
        for smove in (1670,2010,2590):
            for tplace,td in [('E5','l'),('F5','d'),('C6','u')]:
                if tplace==tile or tplace=='E5' and smove>=2020:continue
                opts.append((land,tile,dr,3030,smove,tplace,td,2020,2260,0,2899,'unafraid'))
    while len(opts)<58:
        tile,dr=rng.choice([('E9','r'),('E9','u'),('D9','u'),('F5','d'),('C6','l')])
        place,td=rng.choice([(x,d) for x,d in [('E5','l'),('F5','d'),('C6','u')] if x!=tile])
        s=rng.choice((1670,2010,2370,2650));t=rng.choice((1960,2030,2140,2220))
        opts.append((rng.choice((1600,1662,1690,1775)),tile,dr,rng.choice((0,3054,3110)),s,place,td,max(s+1,t) if place=='E5' else t,
                     t+rng.choice((180,240,265)),0,rng.choice((2830,2899,2940)),rng.choice(('unafraid','always','cannon'))))
    seeds=list(trial_seeds(n,tag))
    run_rows(here/f'nymph-cannon-{tag}.jsonl',play,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
