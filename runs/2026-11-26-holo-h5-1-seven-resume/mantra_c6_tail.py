"""Put the field on the A1 approach and open it when the late pair enters C6's coverage."""
from rolling import *
from experiment_rows import run_rows
cache=OrderedDict()

def make(q,p):
    face0,t0,t1,t2,e0,e1,m2,b1,b2,w2,w3,snow=p
    a=[]
    for x in q['actions']:
        u,f=x['operator_id'],x['frame']
        if (u,f)==(T,7020):x=put(t0,T,'C6',face0)
        if (u,f)==(T,7480):x=cast(t1,T)
        if (u,f)==(T,9550):x=cast(t2,T)
        if (u,f)==(E,8473):x=put(e0,E,'D9','d')
        if (u,f)==(E,8708):x=cast(e1,E)
        if (u,f)==(B,7461):x=cast(b1,B)
        if (u,f)==(B,8271):x=cast(b2,B)
        if (u,f)==(M,8656):x=cast(m2,M)
        if (u,f)==(W,6642):x=cast(w2,W)
        if (u,f)==(W,9031):x=cast(w3,W)
        if (u,f)==(S,8637):x=cast(snow,S)
        a.append(x)
    for u,f in ((T,t1),(T,t2),(E,e1),(M,m2),(W,w2),(W,w3)):
        a.extend(cast(n,u) for n in range(f+10,f+161,10))
    return plan(dict(q,actions=a))

def play(job):
    i,p,a,b=job;key=a,b
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=a,map_random_seed=b)
        if len(cache)>=3:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,6250)
    q,cp=cache[key];v=make(q,p) if i else q
    if cp.playable:d=cp.node(v['actions']).run()
    else:d=cp.prefix_report
    if i and d['stop']=='stage_victory_projected':
        (here/f'mantra-c6-{i}-{a}-{b}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
    es=d['events'];kill={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                middle=kill.get('w0-f9-a1-n0'),south=kill.get('w0-f11-a6-n0'),
                air=sum(e in kill for e in ('w0-f11-a9-n0','w0-f11-a10-n0')),
                grant=[(e['frame'],e['source']) for e in es if e['kind']=='mantra_palsy_grant' and e['frame']>7000])

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);r=random.Random(tag);opts=[()]
    for td in 'rdlu':
        for tf in (7590,7750,7950,8170,8370):
            opts.append((td,7020,tf,tf+2050,7960,8670,8410,7461,8271,6642,9031,8637))
    while len(opts)<70:
        tf=r.choice((7650,7790,7930,8050,8240,8390,8480));et=r.choice((7710,7860,7960,8150,8290))
        wf=r.choice((6270,6420,6510,6642,6790))
        opts.append((r.choice('rrrrddll'),r.choice((6930,7020,7080)),tf,tf+r.choice((1990,2040,2090)),et,
                     et+r.choice((260,335,420,530)),r.choice((8130,8270,8400,8540,8656,8750)),r.choice((7461,7490,7550)),
                     r.choice((8120,8271,8415)),wf,wf+r.choice((2290,2360,2430,2500)),r.choice((8637,8730,8810))))
    rows=[json.loads(l) for l in (here/'pairs-271354.jsonl').read_bytes().splitlines()]
    pool=[(x['battle'],x['map']) for x in rows if x['route']=='nov27-bait-clear-tail' and x['f']>=7400]
    r.shuffle(pool);seeds=list(dict.fromkeys([(1727549616,1664913877),(1361227615,1311128542),(304125712,365853692),*pool[:n]]))
    run_rows(here/f'mantra-c6-{tag}.jsonl',play,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
