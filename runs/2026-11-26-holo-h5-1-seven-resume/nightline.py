from checkpoint import *
from concurrent.futures import ProcessPoolExecutor
import random

memo={}
def one(job):
    i,bs,ms,p=job
    mod,nd,nsite,direction,threshold,period,mout,bc,lsite,lf,wc,stype,sn,ss,et,ec=p
    key=bs,ms,mod,stype
    if key not in memo:
        q=load('volcano_lower_lane');q.update(battle_random_seed=bs,map_random_seed=ms)
        q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>=3500],
               squad={A:dict(operator_id=N,skill=2,module=mod)},runes={'token_build_a':'token_build_b'} if stype=='high' else None)
        memo[key]=q,Checkpoint(q,3500)
    q,cp=memo[key];end=bc+569
    book=[cast(4060,M),out(mout,M),put(nd,N,nsite,direction),put(4580,B,'E9','l'),cast(bc,B),out(end,B),
          put(end+1,L,lsite,'l' if lsite in ('E9','D9') else 'r'),cast(end+lf,L),cast(wc,W),
          put(mout+3468,M,'C6','r'),cast(mout+4127,M),put(end+3363,B,'D9','l'),cast(end+3401,B)]
    if sn<6500:
        book.extend([put(sn,S,ss,'l'),cast(sn+245,S)])
    v=plan(q,add=book);b=cp.node(v['actions']);log=b.log;actual=[];picked=[];recheck=nd+92
    def enqueue(a):b.actions[a['frame']].append(a);actual.append(a)
    def reward(kind,**fields):
        log(kind,**fields)
        if kind=='token_gained' and not picked:
            f=b.frame;picked.append(f);jam='F7' if stype=='high' else 'F9'
            if ss=='F7' and stype=='high':jam='E9'
            jf=f+3;eat=max(et,jf+100)
            enqueue(put(jf,J,jam,'l'));enqueue(out(jf+1,W));enqueue(put(eat,E,'F11','d'));enqueue(cast(eat+ec,E))
            if sn>=6500:
                sf=max(f+10,sn);enqueue(put(sf,S,ss,'l'));enqueue(cast(sf+282,S))
    b.log=reward
    tick=b.hostile.coroutines
    def buttons():
        nonlocal recheck
        tick()
        n=b.operators.get(N)
        if b.frame<recheck or n is None:return
        recheck=b.frame+6
        h=n.handler
        if h.mode is not None or h.gauge.state.points<h.gauge.state.cost:return
        targets=b.targets(n,h.cells[0])
        if not targets:return
        target=targets[0]
        if threshold=='hard' and target.key not in ('enemy_1112_emppnt_2','enemy_1105_tyokai_2','enemy_1041_lazerd_2') and h.gauge.state.points<h.gauge.state.maximum:return
        if threshold=='fresh' and getattr(getattr(target,'wolf_fear',None),'buffs',{}):return
        enqueue(cast(b.frame,N));recheck=b.frame+period
    b.hostile.coroutines=buttons;d=b.run();es=d['events'];dead={e['target'] for e in es if e['kind']=='enemy_killed'}
    r=dict(i=i,p=p,k=d['kills'],f=d['through_frame'],stop=d['stop'],drop=picked[0] if picked else None,
           six=sum(x.startswith(('w0-f5-','w0-f6-')) for x in dead),a2=sum(x.startswith('w0-f7-') for x in dead),
           first=next(((x['target'],round(x['hp'])) for x in es if x['kind']=='enemy_escaped'),None),
           s2=sum(x['kind']=='nymph_s2_primary' for x in es),deaths=[(x['operator_id'].split('_')[-1],x['frame']) for x in es if x['kind']=='operator_defeated']);return r,plan(v,add=actual)

if __name__=='__main__':
    n,w,bs,ms,tag=map(int,sys.argv[1:]);rng=random.Random(tag);opts=set()
    while len(opts)<n:
        t=rng.choice(('F7','D9','E5','F5','C6'));md=rng.choice((4085,4190,4350,4610,4890,4943));nd=rng.choice(range(3570,4950,72)) if t!='C6' else md+2
        ls=rng.choice(('E9','E9','F7','D9','F5'));st=rng.choice(('E9','D9','F7','F5','F11'));sn=rng.choice((5711,5810,6030,6750,6880,6980));
        if t==ls:continue
        opts.add((rng.choice(('X','Y')),nd,t,rng.choice(('l','d','r','u')),rng.choice(('all','hard','fresh')),rng.choice((30,60,120,180,260)),md,
                 rng.choice(range(4640,4900,17)),ls,rng.choice((455,482,530)),rng.choice(range(6010,6350,29)),rng.choice(('high','ground')),
                 sn,st,rng.choice((6940,7000,7130)),rng.choice((360,450,570,630))))
    opts=sorted(opts);rng.shuffle(opts)
    with ProcessPoolExecutor(w) as pool,(here/f'nightline-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as stream:
        for r,v in pool.map(one,[(i,bs,ms,p) for i,p in enumerate(opts)],chunksize=3):
            print(json.dumps(r,ensure_ascii=False),file=stream)
            if r['drop'] or r['k']>=29 or r['f']>=7900:
                name=f'nightline-{tag}-{r["i"]}';(here/(name+'-request.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
                if r['k']>=34:print(name,r['k'],r['f'],flush=True)
    print('完成',n,flush=True)
