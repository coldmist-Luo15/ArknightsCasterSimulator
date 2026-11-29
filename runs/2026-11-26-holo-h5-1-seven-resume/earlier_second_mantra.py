"""Deploy Mantra before Marcille to have a second S3 during the southern cannon's approach."""
from rolling import *
from experiment_rows import run_rows
cache=OrderedDict()

def change(q,p):
    tland,bland,one,two,bfirst,bstop,m2,fire,lout = p
    v=deepcopy(q)
    for a in v['actions']:
        f,u,k=a['frame'],a['operator_id'],a.get('kind','put')
        if u==T and f==7020:a['frame']=tland
        if u==B and f==6426:a['frame']=bland
        if u==T and f==7480:a['frame']=one
        if u==T and f==9550:a['frame']=two
        if u==B and f==7305:a['frame']=bfirst
        if u==B and f==7461:a['frame']=bstop
        if u==M and f==8656:a['frame']=m2
        if u==E and f==8708:a['frame']=fire
        if u==L and f==5754:a['frame']=lout
    tail=[cast(f,T) for f in range(two+8,two+220,8)]
    tail+= [cast(f,E) for f in range(fire+8,fire+130,8)]
    return plan(v,add=tail)

def play(job):
    i,p,war,nav=job
    if (war,nav) not in cache:
        q=load('nov27-bait-clear-tail')
        q.update(battle_random_seed=war,map_random_seed=nav)
        if len(cache)>=4:cache.popitem(last=False)
        cache[war,nav]=q,Checkpoint(q,5449)
    q,cp=cache[war,nav];v=change(q,p) if i else q
    if cp.playable:
        b=cp.node(v['actions']);d=b.run()
    else:d=cp.prefix_report
    es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=war,map=nav,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                gun=dead.get('w0-f9-a1-n0'),south=dead.get('w0-f11-a6-n0'),
                casts=[e['frame'] for e in es if e['kind']=='skill_pressed' and e.get('operator_id')==T and e['frame']>6000],
                skipped=[(e['frame'],e['operator_id'],e['reason']) for e in es if e['kind']=='deploy_rejected' and e['frame']>5448])

if __name__=='__main__':
    w,tag,n,settings=map(int,sys.argv[1:]);rng=random.Random(tag)
    opts=[(7020,6426,7480,9550,7305,7461,8656,8708,5754)]
    for t in (6980,7080,7180,7280,7360):
        opts.append((6350,7020,t,t+2040,7305,7461,8656,8708,5754))
    while len(opts)<settings:
        t=rng.choice((6930,6970,7020,7060,7100,7140,7180,7210,7250,7300,7350))
        b=rng.choice((7090,7160,7220,7250,7305,7390))
        opts.append((rng.choice((6310,6350,6390,6426)),rng.choice((7000,7020,7080,7100,7150)),
                     t,t+rng.choice((1940,1990,2040,2090,2150)),b,b+rng.choice((156,210,300)),
                     rng.choice((8330,8450,8540,8610,8656)),rng.choice((8670,8690,8708)),rng.choice((5600,5754))))
    data=[json.loads(l) for l in (here/'pairs-271330.jsonl').read_bytes().splitlines()]
    valid=[(v['battle'],v['map']) for v in data if v['route']=='nov27-bait-clear-tail' and v['k']>=36]
    rng.shuffle(valid)
    seeds=list(dict.fromkeys([(304125712,365853692),(58213563,1221901548),(551317787,2086239378),*valid[:n]]))
    run_rows(here/f'earlier-mantra-{tag}.jsonl',play,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
