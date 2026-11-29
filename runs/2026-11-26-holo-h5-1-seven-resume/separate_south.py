"""Put Mostima on C6, so a D9 shell no longer takes the SP aura and Mantra together."""
from rolling import *
from experiment_rows import run_rows
cache=OrderedDict()

def adjust(q,p):
    facing,first,second,ey,ed,fire,t1,t2,release,lock,keep = p
    ops=[]
    for a in q['actions']:
        u,f=a['operator_id'],a['frame']
        if u==M and f==3296:a=put(f,M,'C6',facing)
        if u==M and f==4900:a=cast(first,M)
        if u==M and f==8656:a=cast(second,M)
        if u==M and f==9576:
            if keep:continue
            a=out(lock,E)
        if u==E and f==8473:a=put(ey,E,'E9',ed)
        if u==E and f==8708:a=cast(fire,E)
        if u==L and f==9576:a=put(lock,L,'E9' if not keep else 'E5','u')
        if u==L and f==9876:a=cast(lock+300,L)
        if u==T and f==7480:a=cast(t1,T)
        if u==T and f==9550:a=cast(t2,T)
        if u==W and f==9031:a=cast(release,W)
        ops.append(a)
    for f,u in ((first,M),(second,M),(fire,E),(t2,T),(release,W),(lock+300,L)):
        ops.extend(cast(f+d,u) for d in (10,22,44,67,92,121,150))
    return plan(dict(q,actions=ops))

def evaluate(job):
    i,p,war,nav=job;key=war,nav
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=war,map_random_seed=nav)
        if len(cache)>=3:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,3280)
    q,cp=cache[key];z=adjust(q,p) if i else q
    if cp.playable:d=cp.node(z['actions']).run()
    else:d=cp.prefix_report
    if i and d['stop']=='stage_victory_projected':
        (here/f'separate-south-{i}-{war}-{nav}-request.json').write_text(json.dumps(z,indent=2),encoding='utf8')
    es=d['events'];kills={x['target']:x['frame'] for x in es if x['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=war,map=nav,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                drop=kills.get('w0-f4-a0-n0'),mid=kills.get('w0-f9-a1-n0'),sou=kills.get('w0-f11-a6-n0'),
                deaths=[(e['frame'],e['operator_id']) for e in es if e['kind']=='operator_defeated' and e['operator_id'] in (T,M,E)])

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);rng=random.Random(tag);opts=[()]
    for heading in 'rdul':
        for m in (4460,4730,4900,5190):
            opts.append((heading,m,m+3310,7950,'l',8270,7480,9550,9031,9576,False))
    while len(opts)<74:
        m=rng.choice((4230,4370,4490,4620,4760,4900,5030,5170,5320))
        t=rng.choice((7310,7390,7480,7550,7690));e=rng.choice((7560,7790,8010,8230,8473))
        opts.append((rng.choice('rrdddllu'),m,m+rng.choice((3160,3240,3350,3470)),e,rng.choice('luudr'),
                     e+rng.choice((240,300,360,420,470)),t,t+rng.choice((2010,2060,2090)),rng.choice((8980,9031,9140,9220)),
                     rng.choice((9470,9576,9660,9840)),rng.choice((True,False,False))))
    rows=[json.loads(l) for l in (here/'pairs-271354.jsonl').read_bytes().splitlines()]
    pool=[(u['battle'],u['map']) for u in rows if u['route']=='nov27-bait-clear-tail' and u['drop']]
    rng.shuffle(pool)
    seeds=list(dict.fromkeys([(1727549616,1664913877),(1361227615,1311128542),(304125712,365853692),*pool[:n]]))
    run_rows(here/f'separate-south-{tag}.jsonl',evaluate,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
