from checkpoint import *
from concurrent.futures import ProcessPoolExecutor
import random

high={'F5','F7','C6','D9','E9','F11','E5'}
memory={}
def simulate(job):
    i,p=job
    tile,jf,st,sd,face,sp,first,at,spot,dr,offset,cut,scut,last=p
    key=tile in high
    if key not in memory:
        q=load('early-six');q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>=5310],
               runes={'token_build_a':'token_build_b'} if key else None);memory[key]=q,Checkpoint(q,5310)
    q,cp=memory[key];actor=B if first=='B' else T
    book=[put(sd,S,st,face),cast(sd+sp,S),put(jf,J,tile,'l'),put(at,actor,spot,dr),cast(at+offset,actor)]
    if cut and actor==B:book.append(cast(at+offset+cut,B))
    if scut:book.append(out(scut,S))
    second=T if actor==B else B
    if last=='F11' and st=='F11' and not scut:last='E9'
    book.extend([put(6690,second,last,'l'),cast(6690+(310 if second==T else 37),second),
                 put(7040,M,'C6','r'),cast(7700,M),put(7370,E,'F11','d'),cast(7900,E),
                 put(8130,W,'F5','r'),cast(8505,W),put(8350,L,'F7','r'),cast(8665,L)])
    v=plan(q,add=book);d=cp.node(v['actions']).run();es=d['events'];dead={e['target'] for e in es if e['kind']=='enemy_killed'}
    r=dict(i=i,p=p,k=d['kills'],f=d['through_frame'],stop=d['stop'],six=sum(x.startswith(('w0-f5-','w0-f6-')) for x in dead),
           ground=sum(x.startswith('w0-f8-') for x in dead),a2=sum(x.startswith('w0-f7-') for x in dead),
           loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None),
           death=[(e['operator_id'].split('_')[-1],e['frame']) for e in es if e['frame']>=5310 and e['kind']=='operator_defeated'],
           fails=[(e['frame'],e['kind'],e.get('operator_id',''),e.get('reason')) for e in es if e['kind'].endswith('_rejected')]);return r,v

if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:]);rng=random.Random(tag);opts=set()
    while len(opts)<n:
        j=rng.choices(['E10','F10','F9','D10','F7','D9','E9','F11','D7','C10'],weights=[13,3,1,2,3,2,4,2,1,2])[0]
        st=rng.choices(['F11','E9','D9','F7'],weights=[15,2,1,2])[0]
        if j==st:continue
        sg=rng.choice((5347,5400,5450,5500,5540,5580,5610));first=rng.choice(('B','T'))
        at=rng.choice(range(5972 if first=='B' else 6138,6505,15));spot=rng.choice(('F5','C6','D9','E9','F7','E5','F11'))
        if spot==st or spot==j:continue
        opts.add((j,rng.choice(range(5470,6260,18)),st,sg,rng.choice(('d','d','r','r','l','u')),rng.choice(range(242,372,6)),
                 first,at,spot,rng.choice(('u','r','d','l')),rng.choice((37,45,90)) if first=='B' else rng.choice((303,310,345,400)),
                 rng.choice((0,0,0,105,235,315)),rng.choice((0,0,0,6280,6330,6390,6470,6530)),rng.choice(('E9','D9','F5','F11','E5','C6'))))
    vals=sorted(opts);rng.shuffle(vals)
    with ProcessPoolExecutor(w) as pool,(here/f'earlywing-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for r,v in pool.map(simulate,[(i,p) for i,p in enumerate(vals)],chunksize=4):
            print(json.dumps(r,ensure_ascii=False),file=log)
            if r['f']>=6850 or r['k']>=25 or r['six']==6 and r['ground']>=2:
                name=f'earlywing-{tag}-{r["i"]}';(here/(name+'-request.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
                if r['k']>=28:print(name,r['k'],r['f'],flush=True)
    print('完成',n,flush=True)
