from checkpoint import *
from concurrent.futures import ProcessPoolExecutor
import random

cache={}
def develop(job):
    i,bs,ms,p=job
    wf,wtile,wface,wcast,e_t,e_cell,m_t,m_cell,take= p
    if bs not in cache:
        q=load('chant_down_2010');q.update(battle_random_seed=bs,map_random_seed=ms)
        q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>=2580],
               runes={'token_build_a':'token_build_b'})
        cache[bs]=q,Checkpoint(q,2580)
    q,cp=cache[bs]
    book=[out(2610,B),out(2776,T),cast(2750,L),put(wf,W,wtile,wface),cast(wcast,W),
          put(e_t,E,e_cell,'l'),out(e_t+87,E),put(m_t,M,m_cell,'l'),out(m_t+87,M)]
    if take:
        book.append(out(3450,L))
    book.extend([put(5350,S,'F7' if take else 'E9','l'),cast(5593,S),put(6290,B,'D9','l'),cast(6335,B),
                 put(6460,T,'E9' if take else 'F5','l'),cast(6765,T),put(m_t+3765,M,'F11','l'),
                 cast(m_t+4420,M),cast(wcast+2720,W),cast(wcast+5180,W)])
    v=plan(q,add=book)
    b=cp.node(v['actions']);log=b.log;extra=[]
    def pickup(kind,**fields):
        log(kind,**fields)
        if kind=='token_gained' and not extra:
            jf=b.frame+4
            # Keep the established retreat area and cover both the upper and central corridor.
            target='E9' if take else 'F7'
            if (pos(target)['row'],pos(target)['col']) in b.occupied():target='D9'
            extra.append(put(jf,J,target,'l'))
            b.actions[jf].append(extra[-1])
    b.log=pickup
    d=b.run();es=d['events']
    r=dict(i=i,p=p,k=d['kills'],f=d['through_frame'],stop=d['stop'],
           cannon=next((e['frame'] for e in es if e['kind']=='enemy_killed' and e['target']=='w0-f0-a9-n0'),None),
           sponsor=round(d['remaining'].get('w0-f4-a0-n0',{}).get('hp',0)),
           drop=next((e['frame'] for e in es if e['kind']=='token_gained'),None),
           marks=[(e['frame'],e['targets']) for e in es if e['kind']=='enemy_attack_start' and e['source']=='w0-f0-a9-n0' and 2600<=e['frame']<3450],
           fails=[(e['frame'],e['kind'],e.get('operator_id'),e.get('reason')) for e in es if e['kind'].endswith('_rejected')])
    return r,plan(v,add=extra)
if __name__=='__main__':
    n,workers,bs,ms,tag=map(int,sys.argv[1:])
    rng=random.Random(tag);options=[]
    while len(options)<n:
        t=rng.choice(('F5','E5','C6'));w=rng.choice((2790,2834,2870)) if t=='E5' else rng.choice((2630,2670,2710,2760))
        ef=rng.choice((2890,2910,2928,2936,2944,2952));mf=ef+rng.choice((139,145,153,166,176))
        p=(w,t,rng.choice(('l','r','d','u')),w+rng.choice((423,490,580,650)),ef,rng.choice(('F11','E9')),mf,
           rng.choice(('E9','F11','D9')),rng.choice((True,False)))
        if p not in options:options.append(p)
    with ProcessPoolExecutor(workers) as pool,(here/f'marks-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as out:
        for r,v in pool.map(develop,[(i,bs,ms,p) for i,p in enumerate(options)],chunksize=3):
            print(json.dumps(r,ensure_ascii=False),file=out)
            if r['drop'] or r['cannon'] and r['cannon']<3420 or r['k']>=23 or r['sponsor']<12000:
                name=f'marks-{tag}-{r["i"]}'
                (here/(name+'-request.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
                if r['drop']:print(name,r['f'],r['k'],r['drop'],flush=True)
    print('完成',n,flush=True)
