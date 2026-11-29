from checkpoint import *
from concurrent.futures import ProcessPoolExecutor
import random

cache={};frost='w0-f0-a3-n0'
def test(job):
    i,bs,ms,p=job
    who,cell,face,place,press,pull,mfirst,mcell,mface,second,bo,wo,mshort,late=p
    uid={'L':L,'M':M,'B':B,'-':None}[who]
    if (bs,ms) not in cache:
        q=load('first-clear-wing');q.update(battle_random_seed=bs,map_random_seed=ms)
        cache[bs,ms]=q,Checkpoint(q,935)
    q,cp=cache[bs,ms];bframe=next(a['frame'] for a in q['actions'] if a['operator_id']==B and a.get('kind')=='skill');bexit=next(a['frame'] for a in q['actions'] if a['operator_id']==B and a.get('kind')=='withdraw')
    old_l=next(a['frame'] for a in q['actions'] if a['operator_id']==L and 'row' in a);old_lp=next(a['frame'] for a in q['actions'] if a['operator_id']==L and a.get('kind')=='skill')
    bput=next(a['frame'] for a in q['actions'] if a['operator_id']==B and 'row' in a)
    m_after=next(a['frame'] for a in q['actions'] if a['operator_id']==M and a.get('kind')=='withdraw');w_after=max(a['frame'] for a in q['actions'] if a['operator_id']==W and a.get('kind')=='skill')
    drop=[3400,4060,bframe,bexit,old_l,old_lp,w_after,m_after];ops=[put(mfirst,M,mcell,mface),cast(second,M),out(mshort or m_after,M),cast(bframe+bo,B),out(bexit+bo,B),cast(w_after+wo,W)]
    if who=='M':
        ops[:3]=[put(place,M,cell,face),cast(press,M),cast(second,M),out(mshort or m_after,M)]
    elif uid:
        ops.extend([put(place,uid,cell,face),cast(press,uid),out(pull,uid)])
        if uid==B:ops.append(cast(press+late,B))
    if who=='B' and pull+3361>bput:
        drop.append(bput);ops.append(put(pull+3361,B,'E9','l'))
    ld=max(old_l+bo,pull+3676 if uid==L else 0);ops.extend([put(ld,L,'E9','l'),cast(ld+old_lp-old_l,L)])
    v=plan(q,drop=drop,add=ops);d=cp.node(v['actions']).run();es=d['events'];dead={x['target']:x['frame'] for x in es if x['kind']=='enemy_killed'}
    hp=next((round(x['hp']) for x in es if x['kind']=='enemy_escaped' and x['target']==frost),round(d['remaining'].get(frost,{}).get('hp',0)))
    r=dict(i=i,p=p,k=d['kills'],f=d['through_frame'],stop=d['stop'],frost=hp,kf=dead.get(frost),
           six=sum(x.startswith(('w0-f5-','w0-f6-')) for x in dead),a2=sum(x.startswith('w0-f7-') for x in dead),drop=dead.get('w0-f4-a0-n0'),
           loss=next(((x['target'],round(x['hp'])) for x in es if x['kind']=='enemy_escaped'),None));return r,v

if __name__=='__main__':
    n,w,bs,ms,tag=map(int,sys.argv[1:]);rng=random.Random(tag);opts=set()
    while len(opts)<n:
        who=rng.choices(('L','M','B','-'),weights=(6,6,2,1))[0];cell=rng.choice(('C6','C6','E5','F5'));di=rng.choices(('l','d','r','u'),weights=(5,4,1,1))[0]
        pf=rng.choice(range(945,1190,24)) if who=='L' else rng.choice((1085,1100,1140,1200,1450,1750,2050,2200)) if who=='M' else rng.choice((1085,1090,1100,1120));
        press=pf+(rng.choice((455,490,565,645)) if who=='L' else rng.choice((655,670,730,900)) if who=='M' else rng.choice((26,37,44)))
        pull=rng.choice(range(1690,2070,38)) if who=='L' else rng.choice((1190,1220,1250,1300,1380))
        mc=rng.choice(('C6','C6','F5','E5'));mf=rng.choice(('l','l','d','u'));mt=rng.choice((2300,2800,3200,3400));second=rng.choice((3460,3760,3980,4060,4210,4410,4570)) if who=='M' else mt+rng.choice((655,660,700,850))
        opts.add((who,cell,di,pf,press,pull,mt,mc,mf,second,rng.choice((-125,-70,-28,0,0,20,54)),rng.choice((-140,-70,-25,0,0,35,74)),
                  rng.choice((0,0,0,4050,4140,4350,4610)),rng.choice((30,50,75,90,106))))
    opts=sorted(opts);rng.shuffle(opts)
    with ProcessPoolExecutor(w) as pool,(here/f'prefrost-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as s:
        for r,v in pool.map(test,[(i,bs,ms,p) for i,p in enumerate(opts)],chunksize=4):
            print(json.dumps(r,ensure_ascii=False),file=s)
            if r['drop'] or r['k']>=29 or r['six']==6 and r['frost']<=15000:
                name=f'prefrost-{tag}-{r["i"]}';(here/(name+'-request.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
                if r['k']>=35:print(name,r['k'],r['f'],r['frost'],flush=True)
    print('完成',n,flush=True)
