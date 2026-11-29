from checkpoint import *
from concurrent.futures import ProcessPoolExecutor
import random

prefix={}
def explore(job):
    i,bs,ms,p=job
    ecell,etime,efire,lcell,ltime,lfire,stem,mout,w2,ap=p
    if bs not in prefix:
        q=load('reserve_blast')
        q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>=3500],
               runes={'token_build_a':'token_build_b'})
        q.update(battle_random_seed=bs,map_random_seed=ms)
        prefix[bs]=q,Checkpoint(q,3500)
    q,cp=prefix[bs]
    actions=[cast(4060,M),out(mout,M),put(etime,E,ecell,'l' if ecell in ('E9','F11') else 'd'),
             cast(efire,E),put(ltime,L,lcell,'l' if lcell in ('E9','D9') else 'r'),cast(lfire,L),
             put(4465,A,'D9','u'),cast(ap,A),relay(ap+10,'a','F9','l'),
             relay(ap+20,'b','F'+str(stem),'d'),relay(ap+30,'c','D'+str(stem),'l'),cast(w2,W)]
    # Snow's second placement and the full off-field Marcille charge are available for the following wave.
    actions+= [put(6945,B,'F5','r'),cast(6985,B),put(7050,S,'E9' if 'F7' not in (lcell,ecell) else 'F7','l'),
               cast(7310,S),put(mout+3677,M,'F11','l'),cast(mout+4334,M)]
    v=plan(q,add=actions)
    b=cp.node(v['actions'])
    extra=[];log=b.log
    def card(kind,**fields):
        log(kind,**fields)
        if kind=='token_gained' and not extra:
            jf=b.frame+1
            # The high-ground branch keeps natural DP available.
            a=put(jf,J,'F7' if 'F7' not in (ecell,lcell) else 'E9','l')
            b.actions[jf].append(a);extra.append(a)
    b.log=card
    d=b.run();es=d['events']
    r=dict(i=i,p=p,k=d['kills'],f=d['through_frame'],stop=d['stop'],drop=next((e['frame'] for e in es if e['kind']=='token_gained'),None),
           wing=sum(e['kind']=='enemy_killed' and e['target'].startswith(('w0-f5-','w0-f6-')) for e in es),
           l=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None),
           fails=[(e['frame'],e['kind'],e.get('reason')) for e in es if e['kind'].endswith('_rejected')])
    return r,plan(v,add=extra)

if __name__=='__main__':
    n,workers,bs,ms,tag=map(int,sys.argv[1:])
    rng=random.Random(tag); opts=[]
    while len(opts)<n:
        e=rng.choice(('E5','F5','F7','E9'));l=rng.choice(('E5','F5','F7','E9'))
        if e==l:continue
        p=(e,rng.choice(range(3590,4600,90)),rng.choice(range(4660,5360,35)),l,
           rng.choice(range(3670,5180,95)),rng.choice(range(4700,5500,50)),
           rng.choice((6,7)) if 'F7' not in (e,l) else 6,
           rng.choice((4800,4900,4943,5050,5150,5550)),rng.choice((6080,6160,6200,6260,6320,6390)),rng.choice((4685,4710,4740)))
        if p[5]<p[4]+325 or p in opts:continue
        opts.append(p)
    with ProcessPoolExecutor(workers) as pool,(here/f'spare-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as out:
        for r,v in pool.map(explore,[(i,bs,ms,p) for i,p in enumerate(opts)],chunksize=3):
            print(json.dumps(r,ensure_ascii=False),file=out)
            if r['drop'] or r['k']>=27 or r['f']>=7700:
                name=f'spare-{tag}-{r["i"]}'
                (here/(name+'-request.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
                if r['k']>=35:print(name,r['k'],r['f'],flush=True)
    print('完成',n,flush=True)
