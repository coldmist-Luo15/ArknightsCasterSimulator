"""Separate the jammer from the tile marked by the northern bombardier."""
from rolling import *
from experiment_rows import run_rows
cache=OrderedDict()

def layout(q,p):
    j,s,sd,bb,bd,e,ed,t,tface,t0,lf,sf,ef=p
    v=deepcopy(q)
    for a in v['actions']:
        f,u,k=a['frame'],a['operator_id'],a.get('kind','put')
        if k=='put':
            if u==J:a.update(pos(j))
            if u==S and f>5000:a.update(pos(s),direction=face[sd],frame=sf)
            if u==B and f>6000:a.update(pos(bb),direction=face[bd])
            if u==E and f>6000:a.update(pos(e),direction=face[ed],frame=ef)
            if u==T and f>6000:a.update(pos(t),direction=face[tface])
        if u==L and k=='withdraw' and f>5000:a['frame']=lf
        if u==T and k=='skill' and 7200<=f<8000:a['frame']=t0
    return plan(v)

def play(job):
    i,p,war,nav=job
    if (war,nav) not in cache:
        q=load('nov27-bait-clear-tail')
        q.update(battle_random_seed=war,map_random_seed=nav)
        if len(cache)>=4:cache.popitem(last=False)
        cache[war,nav]=q,Checkpoint(q,5398)
    q,cp=cache[war,nav];v=layout(q,p)
    if cp.playable:
        b=cp.node(v['actions']);d=b.run()
    else:d=cp.prefix_report
    es=d['events'];lost={e['operator_id']:e['frame'] for e in es if e['kind']=='operator_defeated' and e['frame']>5300}
    dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=war,map=nav,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                device=lost.get(J),e=lost.get(E),mantra=lost.get(T),most=lost.get(M),gun=dead.get('w0-f9-a1-n0'),
                reported=[(e['frame'],e['reason']) for e in es if e['kind']=='deploy_rejected' and e['frame']>5390])

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);rng=random.Random(tag)
    opts=[('E5','F5','r','F7','r','C6','l','D9','l',7480,5754,5448,8473)]
    for j,s,bb,e,t in [('C6','F5','F7','E5','D9'),('E5','C6','F7','F5','D9'),('C6','E5','F7','F5','D9'),
                        ('E5','F7','F5','C6','D9'),('C6','F7','F5','E5','D9'),('F5','C6','F7','E5','D9'),
                        ('D9','F5','F7','C6','E5'),('D9','E5','F5','C6','F7'),
                        ('F7','F5','E5','C6','D9'),('F7','C6','F5','E5','D9')]:
        for sd in ('r','u','d'):
            for flip in (False,True):
                lf=5405 if j=='F7' else 5440 if s=='F7' else 5754
                p=(j,s,sd,bb,'r' if not flip else 'd',e,'l' if not flip else 'd',t,'l',7480,lf,5448,8473)
                opts.append(p)
    data=[json.loads(l) for l in (here/'pairs-271330.jsonl').read_bytes().splitlines()]
    valid=[(v['battle'],v['map']) for v in data if v['route']=='nov27-bait-clear-tail' and v['k']>=36]
    rng.shuffle(valid)
    seeds=list(dict.fromkeys([(304125712,365853692),(58213563,1221901548),(551317787,2086239378),*valid[:n]]))
    jobs=[(i,p,war,nav) for war,nav in seeds for i,p in enumerate(opts)]
    run_rows(here/f'device-survival-{tag}.jsonl',play,jobs,w)
