from checkpoint import *
from concurrent.futures import ProcessPoolExecutor
import random

high={'E5','F5','F7','F11','E9','D9','C6'}
alts={}

def trial(job):
    i,bs,ms,p=job
    j,jf,lo,lc,sd,s,sface,sc,bd,bt,bf,chant,tr,pref=p
    key=(bs,ms,j in high)
    if key not in alts:
        q=load('marks-3086-370');q.update(battle_random_seed=bs,map_random_seed=ms)
        q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>=4110],
               runes={'token_build_b':'token_build_a'} if j not in high else None)
        alts[key]=q,Checkpoint(q,4110)
    q,cp=alts[key]
    book=[out(4443,W),cast(lc,L),put(jf,J,j,'l'),put(sd,S,s,sface),cast(sd+sc,S),
          put(bd,B,bt,bf),cast(bd+37,B),put(6138+tr,T,'D9' if s!='D9' else 'E9','l'),cast(6450+tr,T)]
    if lo:book.append(out(lo,L))
    if chant:book.append(cast(bd+37+chant,B))
    if pref=='E':book.extend((put(6720,E,'F11','d'),cast(7100,E),put(7330,M,'F5','r'),cast(7990,M)))
    else:book.extend((put(6664,M,'F5','r'),cast(7320,M),put(7430,E,'F11','d'),cast(7880,E)))
    book.extend([put(8122,W,'F7' if s!='F7' and j!='F7' else 'F11','l'),cast(8520,W)])
    v=plan(q,add=book);b=cp.node(v['actions']);d=b.run();es=d['events']
    killed={e['target'] for e in es if e['kind']=='enemy_killed'}
    r=dict(i=i,p=p,k=d['kills'],f=d['through_frame'],stop=d['stop'],
           six=sum(x.startswith(('w0-f5-','w0-f6-')) for x in killed),
           earlyhp=sum(round(t['hp']) for x,t in d['remaining'].items() if x.startswith(('w0-f5-','w0-f6-'))),
           death=[(e['operator_id'].split('_')[-1],e['frame']) for e in es if e['frame']>4110 and e['kind']=='operator_defeated'],
           loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None),
           fails=[(e['frame'],e['kind'],e.get('operator_id'),e.get('reason')) for e in es if e['kind'].endswith('_rejected')]);return r,v

if __name__=='__main__':
    n,w,bs,ms,tag=map(int,sys.argv[1:]);rng=random.Random(tag);opts=set()
    while len(opts)<n:
        j=rng.choices(['F7','F9','F8','E8','E7','D7','C7','E9','D9','E10','F10','E6','D6'],weights=[7,4,2,3,2,2,2,1,1,1,1,1,1])[0]
        jf=rng.choice((4552,4625,4800,4930,5090,5260,5405,5510,5595,5650))
        lo=rng.choice((4550,4650,4875,4985,jf-1)) if j=='F7' else rng.choice((0,0,4550,4720,4980,5070))
        if j=='F7' and lo>=jf:lo=jf-1
        s=rng.choice(('E9','E9','F7','D9','F11','C6','F5'))
        if j==s:continue
        sd=rng.choice((5347,5350,5400,5450,5500,5580));sc=rng.choice((242,250,275,305,345,390,450));
        bt=rng.choice(('F11','D9','E9','F5','E5','F7','C6'));bd=rng.choice((5972,5985,6030,6080,6130,6200));
        if bt==j:continue
        opts.add((j,jf,lo,rng.choice((4350,4490,4650,4750,4870,4950)),sd,s,rng.choice(('l','l','d','r','u')),sc,
            bd,bt,rng.choice(('d','l','r','u')),rng.choice((0,0,0,0,140,240,320,385)),rng.choice((0,120,250,450)),rng.choice(('M','E'))))
    choices=sorted(opts);rng.shuffle(choices)
    with ProcessPoolExecutor(w) as pool,(here/f'central-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for r,v in pool.map(trial,[(i,bs,ms,p) for i,p in enumerate(choices)],chunksize=3):
            print(json.dumps(r,ensure_ascii=False),file=log)
            if r['six']>=3 or r['f']>=7000 or r['k']>=23:
                name=f'central-{tag}-{r["i"]}';(here/(name+'-request.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
                if r['k']>=30:print(name,r['f'],r['k'],flush=True)
    print('完成',n,flush=True)
