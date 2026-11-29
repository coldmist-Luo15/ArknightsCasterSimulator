"""Use the same S3 magazine on the left approach and the cannon by withdrawing its first bend."""
from rolling import *
from experiment_rows import run_rows
from tools.run_caster_seeds import trial_seeds
cache=OrderedDict()

def opening(q,p):
    skill,start,bend,leave,ret,tpress,where,dr=p
    edits=[]
    for a in q['actions']:
        u,f=a['operator_id'],a['frame']
        if u==B:
            if f==1662:a=put(f,A,where,dr)
            elif f==3054:a=out(ret,A)
            elif f==6426:a=put(max(f,ret+3466),A,'F7','l')
            else:continue
        if u==T and f==2219:a=cast(tpress,T)
        edits.append(a)
    edits.extend((cast(start,A),cast(7455,A),cast(9035,A)))
    if skill==3 and bend:
        if where=='F5' and dr=='r':
            bends=[('F6','d'),('D6','l')]
        elif where=='C6' and dr=='u':
            bends=[('D6','r'),('D7','u')]
        else:bends=[]
        for i,(tile,d) in enumerate(bends):
            name='ab'[i]
            edits.append(relay(start+bend+i*18,name,tile,d))
        if bends:
            edits.append(dict(frame=leave,operator_id=A,kind='relay_withdraw',relay='a'))
            edits.append(dict(frame=leave+5,operator_id=A,kind='relay_withdraw',relay='b'))
    for s,u in [(3988,L),(3404,W),(7455,A),(9035,A),(8708,E)]:
        edits.extend(cast(f,u) for f in range(s+15,s+160,15))
    return plan(dict(q,actions=edits))

def play(job):
    i,p,a,b=job;key=a,b,p[0] if i else 0
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=a,map_random_seed=b)
        if i:q=plan(q,squad={B:{'operator_id':A,'skill':p[0],'module':'Y'}})
        if len(cache)>=4:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,1650)
    q,cp=cache[key];v=opening(q,p) if i else q
    if cp.playable:d=cp.node(v['actions'],end=6300).run()
    else:d=cp.prefix_report
    es=d['events'];kills={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                gun=kills.get('w0-f0-a9-n0'),drop=kills.get('w0-f4-a0-n0'),
                all_hit=sum(e['kind']=='beam_impact' for e in es),
                cannon_damage=round(sum(e.get('damage',0) for e in es if e.get('target')=='w0-f0-a9-n0' and 'beam_impact' in e['kind'])),
                relay=sum(e['kind']=='relay_deploy' for e in es))

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);r=random.Random(tag);opts=[()]
    for g in (2200,2280,2365,2440,2540):
        for bend in (0,22,75):
            for stop in (2520,2670):
                if stop>g+bend+18:opts.append((3,g,bend,stop,3054,2219,'F5','r'))
    while len(opts)<61:
        st=r.choice((2160,2210,2290,2365,2410,2460,2570));tile,dr=r.choice([('F5','r'),('F5','r'),('F5','r'),('C6','u')])
        opts.append((r.choice((2,3,3,3)),st,r.choice((0,20,40,72,120)),st+r.choice((180,270,350,420)),r.choice((3054,3110,3350,3550)),
                     r.choice((2190,2219,2240,2270)),tile,dr))
    seeds=list(trial_seeds(n,tag))
    run_rows(here/f'aphris-turn-{tag}.jsonl',play,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
