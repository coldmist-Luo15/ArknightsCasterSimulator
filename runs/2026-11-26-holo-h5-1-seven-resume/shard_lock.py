"""Time Marcille's separate shard impacts at the northern artillery lock."""
from itertools import product
from rolling import *

cache={}
north='w0-f11-a7-n0'


def trial(job):
    index,root,first,hold,follow,most,wolf,volcano=job
    if root not in cache:
        q=load(root)
        cache[root]=(q,Checkpoint(q,7710))
    q,cp=cache[root]
    v=deepcopy(q)
    v['actions']=[a for a in v['actions'] if not (a['frame']>=7710 and
                 (a['operator_id']==B or (a['operator_id'] in (M,W) and a.get('kind')=='skill')))]
    extra=[cast(first,B),cast(most,M),cast(wolf,W)]
    if hold:extra.append(cast(first+hold,B))
    if follow:extra.append(cast(follow,B))
    if volcano:
        extra.extend([cast(f,E) for f in (9145,9220,9290,9340,9430,9560,9700,9900)])
    v=plan(v,add=extra)
    b=cp.node(v['actions'])
    d=b.run(); es=d['events']
    dead={e['target'] for e in es if e['kind']=='enemy_killed'}
    jloss=next((e['frame'] for e in es if e['kind']=='operator_defeated' and e['operator_id']==J),None)
    splashes=[(e['frame'],e.get('target')) for e in es if e['kind']=='artillery_mark' and e['source']==north]
    first_stun=next((e['frame'] for e in es if e['frame']>=7710 and e['kind']=='shard_stun' and e['target']==north),None)
    x=dict(i=index,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],jloss=jloss,mark=splashes[:3],shard=first_stun,
           inter=sum(e['kind']=='enemy_attack_interrupted' and e.get('source')==north for e in es),
           hp=round(sum(e.hp for e in b.live.values())/2**32),a2=sum(k.startswith('w0-f12-') for k in dead),
           guns=sum(k in dead for k in ('w0-f9-a1-n0','w0-f11-a6-n0',north)),args=[first,hold,follow,most,wolf,volcano])
    return x,v


if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]); roots=sys.argv[4:];rng=random.Random(tag)
    base=list(product(range(7870,8031,3),(0,), (0,8700,8880),(8605,),(9066,),(False,)))
    rng.shuffle(base)
    opts=list(base[:min(len(base),n)])
    while len(opts)<n:
        stop=rng.choice((0,0,0,57,108,164,226,289,343,390))
        desired=rng.choice(range(8330,8480,3))
        first=desired-467 if not stop else max(7710,desired-stop-rng.choice(range(30,105,3)))
        opts.append((first,stop,rng.choice((0,0,8550,8650,8720,8810,8920,9050,9160)),
                     rng.choice((8250,8340,8410,8480,8530,8580,8605,8605,8690,8750)),
                     rng.choice((8940,8990,9040,9066,9066,9075,9140,9200)),rng.choice((False,True))))
    jobs=[(i,roots[i%len(roots)],*opt) for i,opt in enumerate(opts)]
    best={}
    with ProcessPoolExecutor(w) as pool,(here/f'shardlock-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for rec,v in pool.map(trial,jobs,chunksize=3):
            sig=(rec['root'],rec['k'],rec['guns'],rec['a2'],bool(rec['inter']))
            val=(rec['f'],-rec['hp'],rec['jloss'] or rec['f'])
            if val>best.get(sig,()) or rec['stop']=='stage_victory_projected':
                best[sig]=val
                (here/f'shardlock-{tag}-{rec["i"]}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
            print(json.dumps(rec),file=log)
