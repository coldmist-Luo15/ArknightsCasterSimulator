from checkpoint import *
from concurrent.futures import ProcessPoolExecutor
import random

memo={};frost='w0-f0-a3-n0'
def one(job):
    i,route,p=job
    md,mt,mf,mc,mret,bd,bt,bf,bc,interval,pull,ag,lg=p
    if route not in memo:
        q=load(route);q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>=8270]);memo[route]=q,Checkpoint(q,8270)
    q,cp=memo[route];sm=next(a['frame'] for a in q['actions'] if a.get('kind')=='withdraw' and a['operator_id']==M);sb=next(a['frame'] for a in q['actions'] if a.get('kind')=='withdraw' and a['operator_id']==B)
    md=sm+3466+md;bd=sb+3361+bd
    book=[put(md,M,mt,mf),cast(md+mc,M),put(bd,B,bt,bf),cast(bd+bc,B)]
    if mret:book.append(out(md+mret,M))
    if pull:book.append(out(pull,E))
    if interval:
        # Each pair starts a fresh spell and ends its optional extended chant.
        for g in range(3):
            if g:book.append(cast(bd+bc+g*(interval+40),B))
            book.append(cast(bd+bc+g*(interval+40)+interval,B))
    book.extend([put(10054,A,ag,'r' if ag in ('C6','F5','E5') else 'l'),cast(10270,A),
                 put(10156,L,lg,'l' if lg in ('D9','E9','F11') else 'r'),cast(10614,L),
                 put(10716,W,'F11','l'),cast(11110,W),put(11400,S,'F7','l'),cast(11642,S)])
    v=plan(q,add=book);b=cp.node(v['actions']);d=b.run();es=d['events'];target=b.enemies[frost]
    r=dict(i=i,p=p,k=d['kills'],f=d['through_frame'],stop=d['stop'],frost=round(target.hp/2**32),
           jammer=next((e['frame'] for e in es if e['kind']=='operator_defeated' and e.get('operator_id')==J),d['through_frame']),
           loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None),
           deaths=[(e['operator_id'].split('_')[-1],e['frame']) for e in es if e['frame']>=8270 and e['kind']=='operator_defeated'],
           blasts=sum(e['kind']=='marcil_blast' and e.get('target')==frost for e in es if e['frame']>=8270),
           fails=[(e['frame'],e['kind'],e.get('operator_id'),e.get('reason')) for e in es if e['frame']>=8270 and e['kind'].endswith('_rejected')]);return r,v

if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);route=sys.argv[4];rng=random.Random(tag);opts=set()
    while len(opts)<n:
        mt=rng.choice(('E5','C6','F5','F7','F11','E9','D9'));bt=rng.choice(('E5','C6','F5','F7','F11','E9','D9'))
        opts.add((rng.choice((0,1,3,6,12,20,24,35,55,90,140,220,310,420)),mt,rng.choice(('l','d','u','r')),rng.choice((640,655,659,675,705,760)),
                  rng.choice((0,0,0,0,30,75,97,130,250)),rng.choice((0,1,3,12,30,55,90,185,260)),bt,rng.choice(('l','d','r','u')),rng.choice((33,37,42,65,90)),
                  rng.choice((0,0,0,0,75,120,155,220,280,340)),rng.choice((0,0,0,8350,8400,8520,8655)),rng.choice(('C6','E5','F7','D9','E9')),rng.choice(('F7','F11','D9','E9'))))
    opts=sorted(opts);rng.shuffle(opts)
    with ProcessPoolExecutor(w) as pool,(here/f'frosttail-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as stream:
        for r,v in pool.map(one,[(i,route,p) for i,p in enumerate(opts)],chunksize=5):
            print(json.dumps(r,ensure_ascii=False),file=stream)
            if r['k']>=37 or r['f']>=9350 or r['frost']<=38000 or r['jammer']>8780:
                name=f'frosttail-{tag}-{r["i"]}';(here/(name+'-request.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
                if r['k']>36:print(name,r['k'],r['f'],r['frost'],flush=True)
    print('完成',n,flush=True)
