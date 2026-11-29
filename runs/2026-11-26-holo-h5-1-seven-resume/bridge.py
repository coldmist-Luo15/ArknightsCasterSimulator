from checkpoint import *
from concurrent.futures import ProcessPoolExecutor
import random

cache={}
def play(job):
    i,bs,ms,p=job
    ls,sout,lout,wd,md,mc,mout,bc,ac,lface,wc,searly,scell,mcell,jcell,es,ec=p
    high=jcell in ('F7','D9','E9');key=bs,ms,ls,high
    if key not in cache:
        q=load('volcano_lower_lane');q.update(battle_random_seed=bs,map_random_seed=ms)
        q=plan(q,drop=[a['frame'] for a in q['actions']],squad={L:dict(operator_id=L,skill=ls,module='D')},
               runes={'token_build_a':'token_build_b'} if high else None,
               add=(put(361,S,'E5','r'),cast(704,S),put(936,L,'F7','r'),cast(1242 if ls==2 else 1395,L)))
        cache[key]=q,Checkpoint(q,1659)
    q,cp=cache[key];bexit=bc+568;ld=max(bexit+1,lout+3677)
    ops=[out(sout,S),out(lout,L),put(wd,W,'F11','l'),cast(wd+425,W),put(3035,E,'D9','u'),out(3261,E),
         put(md,M,'C6','u'),cast(mc,M),out(mout,M),put(4400,A,'D9','u'),put(4540,B,'E9','l'),cast(ac,A),
         relay(ac+5,'a','F9','l'),relay(ac+12,'b','F7','d'),relay(ac+18,'c','D7','l'),cast(bc,B),out(bexit,B),
         put(ld,L,'E9',lface),cast(ld+(314 if ls==2 else 462),L),cast(wc,W),
         put(mout+3467,M,mcell,'l' if mcell in ('F11','E9','D9') else 'r'),cast(mout+4125,M),
         put(bexit+3363,B,'D9','l'),cast(bexit+3400,B)]
    if searly:
        if scell=='F7':ops.append(dict(frame=searly-1,operator_id=A,kind='relay_withdraw',relay='b'))
        ops.extend([put(searly,S,scell,'l'),cast(searly+266,S)])
    v=plan(q,add=ops);b=cp.node(v['actions']);bonus=[];log=b.log
    def pickup(kind,**fields):
        log(kind,**fields)
        if kind=='token_gained' and not bonus:
            f=b.frame;jf=f+17;ef=max(6939,f+es);sf=max(sout+3676,jf+65)
            lay=[put(jf,J,jcell,'l'),out(jf+1,W),put(ef,E,'F11','d'),cast(ef+ec,E)]
            if not searly:
                if scell=='F7':lay.append(dict(frame=sf-1,operator_id=A,kind='relay_withdraw',relay='b'))
                lay.extend([put(sf,S,scell,'l'),cast(sf+340,S)])
            for a in lay:b.actions[a['frame']].append(a)
            bonus.extend(lay)
    b.log=pickup;d=b.run();eset=d['events'];dead={e['target'] for e in eset if e['kind']=='enemy_killed'}
    r=dict(i=i,p=p,k=d['kills'],f=d['through_frame'],stop=d['stop'],six=sum(x.startswith(('w0-f5-','w0-f6-')) for x in dead),
           a2=sum(x.startswith('w0-f7-') for x in dead),drop=next((e['frame'] for e in eset if e['kind']=='token_gained'),None),
           loss=next(((e['target'],round(e['hp'])) for e in eset if e['kind']=='enemy_escaped'),None),
           cannon=round(d['remaining'].get('w0-f0-a9-n0',{}).get('hp',0)),death=[(e['operator_id'].split('_')[-1],e['frame']) for e in eset if e['kind']=='operator_defeated']);return r,plan(v,add=bonus)

if __name__=='__main__':
    n,w,bs,ms,tag=map(int,sys.argv[1:]);rng=random.Random(tag);opts=set()
    while len(opts)<n:
        md=rng.choice(range(2460,3430,95));mc=md+rng.choice((655,700,850,1030));mout=rng.choice(range(3910,4510,38))
        j=rng.choice(('F7','F7','E9','D9','F9','E8','E10'));sc=rng.choice(('E9','F7','D9','F11','E5','F5'))
        if sc==j:continue
        opts.add((rng.choice((2,3,3)),rng.choice((1660,1700,1790,1880)),rng.choice((1660,1720,1840,2000,2160,2350)),
                  rng.choice(range(2740,2940,40)),md,mc,mout,rng.choice(range(4630,4900,23)),rng.choice(range(4620,4800,31)),rng.choice(('l','l','d')),
                  rng.choice(range(6050,6340,25)),rng.choice((0,0,0,5670,5860,6050,6250,6400)),sc,rng.choice(('F5','F11','C6','D9','E5','F7')),
                  j,rng.choice((100,175,250,305)),rng.choice((400,480,565,620))))
    vals=sorted(opts);rng.shuffle(vals)
    with ProcessPoolExecutor(w) as pool,(here/f'bridge-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as stream:
        for r,v in pool.map(play,[(i,bs,ms,p) for i,p in enumerate(vals)],chunksize=4):
            print(json.dumps(r,ensure_ascii=False),file=stream)
            if r['drop'] or r['k']>=29 or r['six']==6 and r['cannon']<11000:
                name=f'bridge-{tag}-{r["i"]}';(here/(name+'-request.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
                if r['k']>=35:print(name,r['k'],r['f'],flush=True)
    print('完成',n,flush=True)
