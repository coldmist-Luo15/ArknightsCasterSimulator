"""On the alternative immunity rune, reserve the western burst for the unsuppressed first A2 pair."""
from rolling import *
from experiment_rows import run_rows
cache=OrderedDict()

def assign(q,p):
    m1,m2,w2,w3,s1,s2,et,e1,e2,b1,t,where=p
    moves=[]
    for a in q['actions']:
        u,f=a['operator_id'],a['frame']
        if u==M and f==4900:a=cast(m1,M)
        if u==M and f==8656:a=cast(m2,M)
        if u==W and f==6642:a=cast(w2,W)
        if u==W and f==9031:a=cast(w3,W)
        if u==S and f==5736:a=cast(s1,S)
        if u==S and f==8637:a=cast(s2,S)
        if u==E and f==8473:a=put(et,E,'C6',where)
        if u==E and f==8708:a=cast(e2,E)
        if u==B and f==7305:a=cast(b1,B)
        if u==T and f==7480:a=cast(t,T)
        moves.append(a)
    for start,uid in ((w2,W),(w3,W),(w3+2280,W),(e1,E),(e2,E),(m2,M),(s2,S),(t+1990,T),(9876,L)):
        moves.extend(cast(f,uid) for f in range(start,start+250,12))
    return plan(dict(q,actions=moves))

def sim(job):
    i,p,war,nav=job
    if (war,nav) not in cache:
        q=plan(load('nov27-bait-clear-tail'),runes={'enemy_silenceImmue_a':'enemy_silenceImmue_b'})
        q.update(battle_random_seed=war,map_random_seed=nav)
        if len(cache)>=3:cache.popitem(last=False)
        cache[war,nav]=q,Checkpoint(q,4450)
    q,cp=cache[war,nav];v=assign(q,p) if i else q
    if cp.playable:b=cp.node(v['actions']);d=b.run()
    else:d=cp.prefix_report
    es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=war,map=nav,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                gun=dead.get('w0-f9-a1-n0'),south=dead.get('w0-f11-a6-n0'),
                loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None))

if __name__=='__main__':
    w,tag,n,sets=map(int,sys.argv[1:]);r=random.Random(tag);opts=[()]
    for m in (4940,5160,5360,5500,5640,5750,5850):
        for wolf in (5910,6100,6340):
            opts.append((m,m+3240,wolf,wolf+2384,5736,8637,7830,8170,9700,7305,7480,'l'))
    while len(opts)<sets:
        m=r.choice((4900,5000,5150,5290,5400,5520,5660,5740));w2=r.choice((5860,5940,6060,6180,6270,6350,6470,6550))
        s=r.choice((5600,5675,5736,5800,5850,5950));et=r.choice((7480,7640,7830,8130,8473))
        opts.append((m,m+r.choice((3170,3250,3350)),w2,w2+r.choice((2300,2370,2440)),s,s+r.choice((2740,2840,2900)),
                     et,et+r.choice((200,310,480)),r.choice((8770,9160,9600)),r.choice((7240,7305,7380)),r.choice((7370,7440,7480)),r.choice('rld')))
    data=[json.loads(l) for l in (here/'pairs-271330.jsonl').read_bytes().splitlines()]
    valid=[(v['battle'],v['map']) for v in data if v['route']=='nov27-bait-clear-tail' and v['k']>=36]
    r.shuffle(valid);seeds=list(dict.fromkeys([(304125712,365853692),(58213563,1221901548),(551317787,2086239378),*valid[:n]]))
    run_rows(here/f'jam-artillery-{tag}.jsonl',sim,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
