from concurrent.futures import ProcessPoolExecutor
from itertools import product
import random
from checkpoint import *

cache={}
def optimize(job):
    index,seed,mp,params=job
    if seed not in cache:
        q=load('chant_down_2010')
        q.update(battle_random_seed=seed,map_random_seed=mp)
        q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>=2550])
        cache[seed]=q,Checkpoint(q,2540)
    q,cp=cache[seed]
    mcell,wcell,first,decoy,second_early,w_delay,snow_cell,snow_frame=params
    book=[out(2610,B),out(2780,T)]
    if first=='most':
        mtime=2638
        wtime=2840 if wcell!='F11' else 3150
    else:
        wtime=2640
        mtime=2860 if mcell!='E9' else 3240
    stime=2748 if first=='most' and second_early else 2768
    book.extend([put(mtime,M,mcell,'l' if mcell not in ('C6','F5','E5') else 'r'),
                 put(wtime,W,wcell,'l' if wcell in ('E9','F11') else 'r'),cast(stime,L),
                 cast(wtime+(368 if first=='most' else 427)+w_delay,W),cast(mtime+658,M)])
    if decoy:
        book.extend([put(2895,E,'F11' if wcell!='F11' else 'D9','l'),out(2967,E)])
    book.extend([put(snow_frame,S,snow_cell,'l'),cast(snow_frame+245,S)])
    # Once the opening chant is back in hand, use the charged second blast on the reinforcement flight.
    bf=6300 if mcell!='E9' else 6420
    free=next((x for x in ('E9','D9','F7','F5') if x not in (mcell,wcell,snow_cell)), 'E5')
    book.extend([put(bf,B,free,'l' if free in ('E9','D9') else 'd'),cast(bf+50,B),
                 put(6480,T,'E5' if mcell!='E5' and wcell!='E5' else 'F5','r'),cast(6800,T),
                 cast(wtime+2810,W),cast(mtime+4030,M)])
    if not decoy:
        book.extend([put(4460,E,'D9' if snow_cell!='D9' else 'F7','l'),cast(4895,E)])
    v=plan(q,add=book)
    if not cp.playable:
        d=cp.prefix_report
    else:
        d=cp.node(v['actions']).run()
    es=d['events']
    r=dict(i=index,params=params,k=d['kills'],f=d['through_frame'],stop=d['stop'],
           boss=next((x['frame'] for x in es if x['kind']=='enemy_killed' and x['target']=='w0-f0-a9-n0'),None),
           drop=next((x['frame'] for x in es if x['kind']=='token_gained'),None),
           wing=sum(x['kind']=='enemy_killed' and x['target'].startswith(('w0-f5-','w0-f6-')) for x in es),
           loss=next(((x['target'],round(x['hp'])) for x in es if x['kind']=='enemy_escaped'),None),
           fails=[(x['frame'],x['kind'],x.get('operator_id'),x.get('reason','')) for x in es if x['kind'].endswith('_rejected')])
    return r,v

if __name__=='__main__':
    count,workers,seed,mp,tag=map(int,sys.argv[1:])
    choices=[]
    for m,w,first,decoy,early,wd,ss,sf in product(('C6','E9','F5','E5'),('F11','C6','F5','E5'),('most','wolf'),(0,1),(0,1),(0,65,180,350),('F7','E9','D9','E5','F5'),(5348,5480,5620)):
        if m==w or m==ss or w==ss or first=='wolf' and w=='F11' or first=='most' and m=='E9':continue
        if w=='E5' and first=='wolf' or m=='E5' and first=='most':continue
        choices.append((m,w,first,decoy,early,wd,ss,sf))
    rng=random.Random(tag);rng.shuffle(choices)
    jobs=[(i,seed,mp,p) for i,p in enumerate(choices[:count])]
    result=here/f'newwave-{seed}-{tag}.jsonl'
    with ProcessPoolExecutor(workers) as pool,result.open('w',encoding='utf8',buffering=1) as out:
        for r,v in pool.map(optimize,jobs,chunksize=3):
            print(json.dumps(r,ensure_ascii=False),file=out)
            if r['drop'] or r['k']>=22 or r['boss'] and r['boss']<=3200:
                name=f'wave-{seed}-{tag}-{r["i"]}'
                (here/(name+'-request.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
                if r['drop'] or r['k']>=32:
                    print(name,r['k'],r['f'],r['drop'],flush=True)
    print('完成',len(jobs),flush=True)
