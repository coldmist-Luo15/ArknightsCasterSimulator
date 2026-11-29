"""Give Marcille the southern crossing and keep the Volcano on the northern platform."""
from rolling import *
from experiment_rows import run_rows
cache=OrderedDict()

def make(q,p):
    d,charge,stop,t1,e0,volcano,m2,w3,second,bmode=p
    a=[]
    for op in q['actions']:
        u,f,k=op['operator_id'],op['frame'],op.get('kind','deploy')
        if u==B and f==6426:op=put(f,B,'C6',d)
        if u==B and f>=7305 and k=='skill':continue
        if u==T and f==7480:op=cast(t1,T)
        if u==T and f==9550:op=cast(t1+2065,T)
        if u==E and f==8473:op=put(e0,E,'F7','l')
        if u==E and f==8708:op=cast(volcano,E)
        if u==M and f==8656:op=cast(m2,M)
        if u==W and f==9031:op=cast(w3,W)
        a.append(op)
    a.append(cast(charge,B))
    if stop:a.append(cast(stop,B))
    if second:
        a.append(cast(second,B))
        if bmode:a.append(cast(second+bmode,B))
    for f,u in ((volcano,E),(m2,M),(w3,W),(t1+2065,T)):
        a.extend(cast(f+d,u) for d in (10,25,42,67,90,135))
    return plan(dict(q,actions=a))

def play(job):
    i,p,a,b=job;key=a,b
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=a,map_random_seed=b)
        if len(cache)>=3:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,6380)
    q,cp=cache[key];v=make(q,p) if i else q
    if cp.playable:d=cp.node(v['actions']).run()
    else:d=cp.prefix_report
    if i and d['stop']=='stage_victory_projected':
        (here/f'c6-chant-{i}-{a}-{b}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
    es=d['events'];dead={x['target']:x['frame'] for x in es if x['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                mid=dead.get('w0-f9-a1-n0'),south=dead.get('w0-f11-a6-n0'),
                A2=[e for e in dead if e in ('w0-f9-a6-n0','w0-f9-a7-n0')], 
                defeat=[(x['frame'],x['operator_id']) for x in es if x['kind']=='operator_defeated' and x['frame']>7000])

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);rng=random.Random(tag);opts=[()]
    for d in 'drul':
        for c,stop in [(7000,0),(7100,0),(7210,0),(7330,0),(7180,7410)]:
            opts.append((d,c,stop,7470,7840,8190,8656,9031,max(c+610,8400),0))
    while len(opts)<76:
        t=rng.choice((7340,7410,7470,7530,7650));c=rng.choice((6870,6990,7080,7150,7220,7350))
        e=rng.choice((7640,7820,7960,8140,8370))
        opts.append((rng.choice('dddlr'),c,rng.choice((0,0,0,c+158,c+220,c+300)),t,e,e+rng.choice((250,350,450,560)),
                     rng.choice((8250,8400,8550,8656,8810)),rng.choice((8980,9031,9110,9210)),rng.choice((7980,8150,8340,8550)),rng.choice((0,170,230,310))))
    rows=[json.loads(l) for l in (here/'pairs-271354.jsonl').read_bytes().splitlines()]
    pool=[(x['battle'],x['map']) for x in rows if x['route']=='nov27-bait-clear-tail' and x['f']>=8300]
    rng.shuffle(pool);seeds=list(dict.fromkeys([(1727549616,1664913877),(299196511,1672095373),(304125712,365853692),*pool[:n]]))
    run_rows(here/f'c6-chant-{tag}.jsonl',play,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
