from checkpoint import *
from concurrent.futures import ProcessPoolExecutor
import random

cache={}
def trial(job):
    i,bs,ms,p=job
    mod,cell,direction,depl,press,wo,branch,retire=p
    key=(bs,ms,mod,branch)
    if key not in cache:
        q=load('volcano_lower_lane');q.update(battle_random_seed=bs,map_random_seed=ms)
        q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>=5400],
               squad={L:dict(operator_id=L,skill=2,module=mod)},
               runes={'token_build_a':'token_build_b'} if branch=='high' else None)
        cache[key]=q,Checkpoint(q,5400)
    q,cp=cache[key]
    book=[out(5402,B),cast(wo,W),put(depl,L,cell,direction),cast(press,L)]
    if cell=='D9':book.append(out(depl-1,A))
    if cell=='F7':book.append(dict(frame=depl-2,operator_id=A,kind='relay_withdraw',relay='b'))
    if retire:book.append(out(retire,L))
    book += [put(8620,M,'F5','r'),cast(9280,M),put(9080,B,'F11','d'),cast(9122,B)]
    v=plan(q,add=book);b=cp.node(v['actions']);log=b.log;extra=[]
    def pickup(kind,**fields):
        log(kind,**fields)
        if kind=='token_gained' and not extra:
            f=b.frame
            if branch=='high':
                jf=f+65;sf=max(5710,f+145)
                j='F7' if cell!='F7' or L not in b.operators else 'E9'
                s='E9' if j=='F7' else 'F7'
                if L in b.operators and s==cell and not retire:
                    s='D9'
                ef=max(6939,f+252);sp=sf+380;ep=ef+620
            else:
                jf=f+3;sf=max(5710,f+60);j='F9';s='F7'
                if L in b.operators and cell=='F7' and not retire:s='E9'
                ef=max(6939,f+200);sp=sf+246;ep=ef+485
            extra.extend([put(jf,J,j,'l'),out(jf+1,W),put(sf,S,s,'l'),put(ef,E,'F11','d'),cast(sp,S),cast(ep,E)])
            for a in extra:b.actions[a['frame']].append(a)
    b.log=pickup
    d=b.run();es=d['events']
    r=dict(i=i,p=p,seed=bs,k=d['kills'],f=d['through_frame'],stop=d['stop'],
           drop=next((e['frame'] for e in es if e['kind']=='token_gained'),None),
           a2=[(e['target'],e['frame']) for e in es if e['kind']=='enemy_killed' and e['target'].startswith('w0-f7-')],
           down=[(e['operator_id'].split('_')[-1],e['frame']) for e in es if e['kind']=='operator_defeated' and e['operator_id'] in (L,A)],
           loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None),
           fails=[(e['frame'],e['kind'],e.get('operator_id',''),e.get('reason')) for e in es if e['kind'].endswith('_rejected')])
    return r,plan(v,add=extra)

if __name__=='__main__':
    n,w,bs,ms,tag=map(int,sys.argv[1:]);rng=random.Random(tag);opts=[]
    while len(opts)<n:
        cell=rng.choice(('E9','E9','D9','F7','C6','F5','E5'))
        dr=rng.choice(('l','l','d','u')) if cell in ('D9','E9') else rng.choice(('r','d','l','u'))
        when=rng.choice(range(5407,5850,36))
        op=(rng.choice(('D','D','Y')),cell,dr,when,rng.choice(range(when+310, min(when+820,6460),25)),
            rng.choice(range(6050,6360,20)),rng.choice(('ground','high')),rng.choice((0,0,0,6590,6700,6820)))
        if op not in opts:opts.append(op)
    with ProcessPoolExecutor(w) as pool,(here/f'lockfront-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as out:
        for r,v in pool.map(trial,[(i,bs,ms,p) for i,p in enumerate(opts)],chunksize=4):
            print(json.dumps(r,ensure_ascii=False),file=out)
            if r['f']>=8300 or r['k']>=36 or r['drop'] and r['drop']<=6530:
                name=f'lockfront-{tag}-{r["i"]}';(here/(name+'-request.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
                print(name,r['k'],r['f'],r['drop'],flush=True)
    print('完成',n,flush=True)
