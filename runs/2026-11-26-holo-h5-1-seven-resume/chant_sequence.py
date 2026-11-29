from checkpoint import *
from concurrent.futures import ProcessPoolExecutor
import random

cached={}
def one(job):
    i,bs,ms,p=job
    bface,tface,tf,first,hold,delay,hold2,third,lsec,lout,bo,wstart,mp,sp=p
    if bs not in cached:
        q=load('marks-3086-370');q.update(battle_random_seed=bs,map_random_seed=ms)
        q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>=1659]);cached[bs]=q,Checkpoint(q,1659)
    q,cp=cached[bs]
    book=[put(1662,B,'F5',bface),out(1670,S),put(1940,T,'E5',tface),cast(tf,T),cast(first,B),cast(lsec,L)]
    if hold:book.append(cast(first+hold,B))
    if delay:book.extend([cast(first+delay,B),cast(first+delay+hold2,B)])
    if third:book.append(cast(third,B))
    if lout:book.append(out(lout,L))
    if bo:book.append(out(bo,B))
    book.extend([out(2772,T),put(wstart,W,'F11','l'),cast(wstart+425,W),
                 put(mp,M,'E9','l'),cast(mp+657,M),put(sp,E,'F7','l'),cast(sp+445,E),
                 put(5360,S,'F5' if bo else 'D9','d'),cast(5610,S),cast(wstart+3040,W),
                 put(6290,T,'C6','u'),cast(6600,T)])
    v=plan(q,add=book);b=cp.node(v['actions']);log=b.log;actual=[]
    def reward(kind,**fields):
        log(kind,**fields)
        if kind=='token_gained' and not actual:
            a=put(b.frame+4,J,'E5','l');b.actions[a['frame']].append(a);actual.append(a)
    b.log=reward;d=b.run();es=d['events'];kill={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    r=dict(i=i,p=p,k=d['kills'],f=d['through_frame'],stop=d['stop'],cannon=kill.get('w0-f0-a9-n0'),drop=kill.get('w0-f4-a0-n0'),
           core=sum(x.startswith(('w0-f0-','w0-f3-')) for x in kill),six=sum(x.startswith(('w0-f5-','w0-f6-')) for x in kill),
           initialhp=round(d['remaining'].get('w0-f0-a9-n0',{}).get('hp',0)),
           first=next(((x['target'],round(x['hp'])) for x in es if x['kind']=='enemy_escaped'),None),
           deaths=[(x['operator_id'].split('_')[-1],x['frame']) for x in es if x['kind']=='operator_defeated']);return r,plan(v,add=actual)

if __name__=='__main__':
    n,w,bs,ms,tag=map(int,sys.argv[1:]);rng=random.Random(tag);opts=set()
    while len(opts)<n:
        t=rng.choice(range(2242,2320,11));first=rng.choice((1699,1750,1820,1880,1980,2050,2130,t+1,t+14,t+32,2335));hold=rng.choice((0,15,39,76,120,165,215,275,335,405));
        delay=max(hold+135, min(480,2550-first)) if hold else 630
        delay+=rng.choice((0,28,61,120));third=rng.choice((0,0,2780,2860,2920,3005))
        opts.add((rng.choice(('r','r','d','d','l')),rng.choice(('l','l','d','r','u')),t,first,hold,delay,rng.choice((30,90,150,245,340)),
                 third,rng.choice((2743,2750,2765,2790)),rng.choice((0,0,2915,2965,3005,3040,3065,3120,3185,3270)),
                 rng.choice((0,3020,3070,3150,3215,3280,3350)),rng.choice((3050,3110,3170,3230,3280,3340,3400,3470)),
                 rng.choice((3240,3350,3450,3550,3680,3800)),rng.choice((3310,3490,3700,3930,4160))))
    opts=sorted(opts);rng.shuffle(opts)
    with ProcessPoolExecutor(w) as pool,(here/f'chantseq-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for r,v in pool.map(one,[(i,bs,ms,p) for i,p in enumerate(opts)],chunksize=5):
            print(json.dumps(r,ensure_ascii=False),file=log)
            if r['cannon'] and r['core']>=6 or r['drop'] or r['k']>=23:
                name=f'chantseq-{tag}-{r["i"]}';(here/(name+'-request.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
                if r['k']>=27:print(name,r['k'],r['f'],flush=True)
    print('完成',n,flush=True)
