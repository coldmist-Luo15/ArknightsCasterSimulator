from checkpoint import *
from concurrent.futures import ProcessPoolExecutor
import random

memo={}
def play(job):
    i,bs,ms,p=job
    bout,wf,wt,wface,wskill,lc,dummy,dt,df,dd,pt,pd,pf,pp,third,snow,st,jam,jo=p
    key=bs,ms
    if key not in memo:
        q=load('marks-3086-370');q.update(battle_random_seed=bs,map_random_seed=ms)
        q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>=2440]);memo[key]=q,Checkpoint(q,2440)
    q,cp=memo[key];decoy=E if dummy=='E' else M;other=M if decoy==E else E
    book=[out(bout,B),out(2768,T),put(wf,W,wt,wface),cast(wskill,W),cast(lc,L),
          put(dt,decoy,dd,'l'),out(dt+df,decoy),put(pt,other,pd,pf),cast(pt+pp,other),
          cast(third,L),cast(third+1510,L),cast(wskill+2660,W),put(st,S,snow,'l'),cast(st+246,S),
          put(bout+3363,B,'D9' if pd!='D9' else 'E9','l'),cast(bout+3401,B),
          put(6140,T,'F7' if snow!='F7' else 'F5','l'),cast(6450,T)]
    if snow=='F7':book.append(out(4910,L))
    v=plan(q,add=book);b=cp.node(v['actions']);log=b.log;actual=[]
    def reward(kind,**fields):
        log(kind,**fields)
        if kind=='token_gained' and not actual:
            jf=b.frame+jo;a=put(jf,J,jam,'l');actual.append(a);b.actions[jf].append(a)
    b.log=reward;d=b.run();es=d['events'];killed={x['target'] for x in es if x['kind']=='enemy_killed'}
    r=dict(i=i,p=p,k=d['kills'],f=d['through_frame'],stop=d['stop'],cannon='w0-f0-a9-n0' in killed,
           six=sum(x.startswith(('w0-f5-','w0-f6-')) for x in killed),drop=next((x['frame'] for x in es if x['kind']=='token_gained'),None),
           sponsor=round(d['remaining'].get('w0-f4-a0-n0',{}).get('hp',0)),
           first=next(((x['target'],round(x['hp'])) for x in es if x['kind']=='enemy_escaped'),None),
           deaths=[(x['operator_id'].split('_')[-1],x['frame']) for x in es if x['kind']=='operator_defeated']);return r,plan(v,add=actual)

if __name__=='__main__':
    n,w,bs,ms,tag=map(int,sys.argv[1:]);rng=random.Random(tag);opts=set()
    while len(opts)<n:
        bout=rng.choice((2490,2515,2530,2550,2580,2610));wt=rng.choice(('C6','C6','F5','F11','D9','E9'))
        wf=rng.choice((2516,2540,2580,2615,2640,2670,2700));wf=max(wf,bout+1) if wt=='F5' else wf
        dummy=rng.choice(('E','M'));dd=rng.choice(('F11','E9','D9','F7'));dt=rng.choice((2880,2925,2952,2980,3020,3060,3094,3105,3130,3150));
        pd=rng.choice(('F5','E9','F11','D9','E5','C6'));pt=rng.choice((3030,3100,3150,3205,3278,3330,3400,3510,3700));
        if pd==wt or dd==wt:continue
        sd=rng.choice((5347,5420,5500,5620));s=rng.choice(('F11','E9','F7','D9'));j=rng.choice(('D9','E9','F7','F11'))
        if s==j:continue
        setup=(bout,wf,wt,rng.choice(('u','u','l','d','r')),wf+rng.choice(range(363,565,18)),rng.choice((2744,2750,2770,2795)),dummy,dt,
               rng.choice((33,53,70,86,94,112)),dd,pt,pd,rng.choice(('l','u','d','r')),rng.choice((620,660,740,870,1030)) if dummy=='E' else rng.choice((385,450,565,730,950)),
               rng.choice((4300,4540,4710,4840)),s,sd,j,rng.choice((3,45,180,390)))
        opts.add(setup)
    vals=sorted(opts);rng.shuffle(vals)
    with ProcessPoolExecutor(w) as pool,(here/f'onemark-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for r,v in pool.map(play,[(i,bs,ms,p) for i,p in enumerate(vals)],chunksize=4):
            print(json.dumps(r,ensure_ascii=False),file=log)
            if r['cannon'] and (r['drop'] or r['six']>=2 or r['k']>=23) or r['six']>=4 or r['f']>=7100:
                name=f'onemark-{tag}-{r["i"]}';(here/(name+'-request.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
                if r['k']>=28:print(name,r['k'],r['f'],flush=True)
    print('完成',n,flush=True)
