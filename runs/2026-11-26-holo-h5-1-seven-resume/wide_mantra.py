"""Rotate Mantra to F7 down and use the earlier Volcano to cover the new southern edge."""
from rolling import *
from experiment_rows import run_rows
cache=OrderedDict()

def build(q,p):
    tland,tface,tcast,bland,bplace,bface,efirst,eland,elast,mcast,lv = p
    a=[]
    for op in q['actions']:
        f,u,k=op['frame'],op['operator_id'],op.get('kind','deploy')
        if f==6426 and u==B:op=put(bland,B,bplace,bface)
        if f==7020 and u==T:op=put(tland,T,'F7',tface)
        if f==7480 and u==T:op=cast(tcast,T)
        if f==9550 and u==T:op=cast(tcast+2040,T)
        if f==8473 and u==E:op=put(eland,E,'C6','r')
        if f==8708 and u==E:op=cast(eland+efirst,E)
        if u==B and f>=7305 and k=='skill':
            continue
        if u==M and f==8656:op=cast(mcast,M)
        if u==M and f==9576 and lv:continue
        if u==L and f==9576 and lv:op=put(f,L,'E5','r')
        a.append(op)
    a.extend([cast(bland+55,B),cast(bland+225,B),cast(bland+305,B),cast(bland+535,B)])
    for u,at in ((E,eland+efirst),(W,9031),(T,tcast+2040),(M,mcast),(L,9876),(E,elast)):
        a.extend(cast(f,u) for f in range(at,at+190,10))
    return plan(dict(q,actions=a))

def play(job):
    i,p,a,b=job;key=a,b
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=a,map_random_seed=b)
        if len(cache)>=3:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,6200)
    q,cp=cache[key];v=build(q,p) if i else q
    if cp.playable:d=cp.node(v['actions']).run()
    else:d=cp.prefix_report
    if i and d['stop']=='stage_victory_projected':
        (here/f'wide-mantra-{i}-{a}-{b}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
    es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                middle=dead.get('w0-f9-a1-n0'),south=dead.get('w0-f11-a6-n0'),
                rejects=[(x['frame'],x['operator_id'],x['reason']) for x in es if x['kind']=='deploy_rejected' and x['frame']>6210])

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);r=random.Random(tag);opts=[()]
    for x in (6800,7000,7180):
        for tf in (7530,7730,7960):
            for dr in ('r','d'):
                opts.append((x,'d',tf,7890,'D9',dr,230,7210,9600,8510,False))
    while len(opts)<72:
        where=r.choice((6800,6920,7000,7080,7180,7340))
        opts.append((where,r.choice('dddddrl'),max(where+210,r.choice((7490,7570,7700,7900,8170))),r.choice((7450,7580,7780,7920,8170,8430,8740)),
                     'D9',r.choice('lldu'),r.choice((230,340,400,510,560)),r.choice((6840,7040,7240,7500,7700,7930)),
                     r.choice((9470,9650,9830,10200)),r.choice((8140,8310,8440,8510,8656,8730)),r.choice((False,False,True))))
    rs=[json.loads(l) for l in (here/'pairs-271354.jsonl').read_bytes().splitlines()]
    pool=[(x['battle'],x['map']) for x in rs if x['route']=='nov27-bait-clear-tail' and x['f']>=8500]
    r.shuffle(pool);seeds=list(dict.fromkeys([(1727549616,1664913877),(299196511,1672095373),(304125712,365853692),*pool[:n]]))
    run_rows(here/f'wide-mantra-{tag}.jsonl',play,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
