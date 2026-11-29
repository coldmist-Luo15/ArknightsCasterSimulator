"""Put Mostima closer to the south cannon so her deep slow bridges Mantra's recovery."""
from rolling import *
from experiment_rows import run_rows
cache=OrderedDict()

def adjust(q,p):
    tface,mface,m1,m2,t1,t2,e0,e1,bcut,lpos,w3=p
    actions=[]
    for a in q['actions']:
        u,f,k=a['operator_id'],a['frame'],a.get('kind','deploy')
        if u==M and f==3296:a=put(f,M,'D9',mface)
        if u==T and f==7020:a=put(f,T,'E9',tface)
        if u==T and f==7480:a=cast(t1,T)
        if u==T and f==9550:a=cast(t2,T)
        if u==M and f==4900:a=cast(m1,M)
        if u==M and f==8656:a=cast(m2,M)
        if u==E and f==8473:a=put(e0,E,'C6','l')
        if u==E and f==8708:a=cast(e1,E)
        if u==B and f==8271:a=cast(bcut,B)
        if u==W and f==9031:a=cast(w3,W)
        if u==M and f==9576 and lpos!='D9':continue
        if u==L and f==9576:a=put(f,L,lpos,'u' if lpos in ('D9','E5') else 'r')
        actions.append(a)
    for f,u in ((m1,M),(m2,M),(e1,E),(w3,W),(t2,T),(9876,L)):
        actions.extend(cast(f+d,u) for d in (10,23,48,74,95,129,180))
    return plan(dict(q,actions=actions))

def sim(job):
    i,p,a,b=job;key=a,b
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=a,map_random_seed=b)
        if len(cache)>=3:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,3270)
    q,cp=cache[key];v=adjust(q,p) if i else q
    if cp.playable:d=cp.node(v['actions']).run()
    else:d=cp.prefix_report
    if i and d['stop']=='stage_victory_projected':
        (here/f'south-swap-{i}-{a}-{b}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
    es=d['events'];deads={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                mid=deads.get('w0-f9-a1-n0'),south=deads.get('w0-f11-a6-n0'),drop=deads.get('w0-f4-a0-n0'),
                mark=[(e['frame'],e['source']) for e in es if e['kind']=='artillery_mark' and e.get('target') in (M,T,E)])

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);r=random.Random(tag);opts=[()]
    for tface,mface in [('d','l'),('l','l'),('d','d'),('l','d'),('u','l')]:
        for t in (7250,7350,7480,7560):
            opts.append((tface,mface,4900,8600,t,t+2069,8120,8580,8271,'D9',9031))
    while len(opts)<69:
        t=r.choice((7235,7300,7360,7410,7480,7560,7640));e=r.choice((7740,7900,8120,8290,8473));m=r.choice((4450,4610,4780,4900,5050))
        opts.append((r.choice('ddddllu'),r.choice('llldd'),m,m+r.choice((3150,3270,3380,3540,3710)),t,t+r.choice((2050,2070,2120)),e,
                     max(e+230,r.choice((8470,8560,8708,8770))),r.choice((8190,8240,8271,8330,8370)),r.choice(('D9','D9','E5')),
                     r.choice((9010,9031,9110,9200))))
    rows=[json.loads(l) for l in (here/'pairs-271354.jsonl').read_bytes().splitlines()]
    pool=[(x['battle'],x['map']) for x in rows if x['route']=='nov27-bait-clear-tail' and x['f']>=7400]
    r.shuffle(pool);seeds=list(dict.fromkeys([(1727549616,1664913877),(1361227615,1311128542),(304125712,365853692),*pool[:n]]))
    run_rows(here/f'south-swap-{tag}.jsonl',sim,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
