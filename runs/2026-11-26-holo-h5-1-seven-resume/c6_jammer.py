"""Protect a southern C6 jammer with the immunity option that lets it suppress artillery."""
from rolling import *
from experiment_rows import run_rows
cache=OrderedDict()

def setup(q,p):
    s0,sd,st,j0,m1,m2,w2,w3,ey,ef,first,t1,alt=p
    acts=[]
    for a in q['actions']:
        u,f=a['operator_id'],a['frame']
        if u==J and f==5415:a=put(j0,J,'C6','l')
        if u==S and f==5448:a=put(s0,S,'F5' if not alt else 'E5',sd)
        if u==S and f==5736:a=cast(st,S)
        if u==S and f==8637:a=cast(st+2880,S)
        if u==M and f==4900:a=cast(m1,M)
        if u==M and f==8656:a=cast(m2,M)
        if u==W and f==6642:a=cast(w2,W)
        if u==W and f==9031:a=cast(w3,W)
        if u==E and f==8473:a=put(ey,E,'E5' if not alt else 'F5','r')
        if u==E and f==8708:a=cast(ef,E)
        if u==T and f==7480:a=cast(t1,T)
        acts.append(a)
    for t,u in ((st,S),(st+2880,S),(m2,M),(w2,W),(w3,W),(ef,E),(9550,T),(9876,L)):
        acts.extend(cast(f,u) for f in range(t+10,t+196,10))
    if first:acts.append(cast(first,L))
    return plan(dict(q,actions=acts))

def sim(job):
    i,p,a,b=job;key=a,b,bool(i)
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=a,map_random_seed=b)
        if i:q=plan(q,runes={'enemy_silenceImmue_a':'enemy_silenceImmue_b'})
        if len(cache)>=3:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,4200)
    q,cp=cache[key];v=setup(q,p) if i else q
    if cp.playable:d=cp.node(v['actions']).run()
    else:d=cp.prefix_report
    if i and d['stop']=='stage_victory_projected':
        (here/f'c6-jammer-{i}-{a}-{b}-request.json').write_text(json.dumps(v,ensure_ascii=False,indent=2))
    es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                drop=dead.get('w0-f4-a0-n0'),mid=dead.get('w0-f9-a1-n0'),
                j=next((e['frame'] for e in es if e['kind']=='operator_defeated' and e['operator_id']==J and e['frame']>5400),None),
                loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None))

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);rg=random.Random(tag);opts=[()]
    for j in (5230,5350,5415,5540,5660):
        for st in (5540,5630,5736):
            for alt in (True,False):
                opts.append((5348,'r',st,j,4900,8656,6290,8680,8100,8540,0,7480,alt))
    while len(opts)<68:
        st=rg.choice((5510,5570,5640,5736,5820));t=rg.choice((4360,4520,4720,4900,5100,5240))
        ww=rg.choice((5910,6100,6290,6430,6642));e=rg.choice((7780,7990,8180,8473))
        opts.append((rg.choice((5348,5380,5448,5510)),rg.choice('rrdr'),st,rg.choice((5030,5220,5390,5480,5630)),
                     t,t+rg.choice((3180,3260,3340,3480)),ww,ww+rg.choice((2320,2410,2480)),e,e+rg.choice((260,350,490)),
                     rg.choice((0,5300,5450,5620)),rg.choice((7290,7420,7480,7620)),rg.choice((True,False))))
    rows=[json.loads(l) for l in (here/'pairs-271354.jsonl').read_bytes().splitlines()]
    pool=[(x['battle'],x['map']) for x in rows if x['route']=='nov27-bait-clear-tail' and x['drop']]
    rg.shuffle(pool);seeds=list(dict.fromkeys([(1727549616,1664913877),(1361227615,1311128542),(304125712,365853692),*pool[:n]]))
    run_rows(here/f'c6-jammer-{tag}.jsonl',sim,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
