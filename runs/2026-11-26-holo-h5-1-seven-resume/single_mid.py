"""Keep the established first six A1 kills on the no-reinforcement contract while building its second squad."""
from rolling import *
cache={}
gun='w0-f0-a9-n0';sp='w0-f4-a0-n0'
def trial(job):
    i,sub,bs,ms,seed=job;r=random.Random(seed);key=(sub,bs,ms)
    if key not in cache:
        q=load('single_artillery')
        if sub!=A:q=plan(q,squad={A:dict(operator_id=sub,skill=2 if sub==N else 3,module='Y' if sub==N else 'X')})
        q.update(battle_random_seed=bs,map_random_seed=ms,actions=[a for a in q['actions'] if a['frame']<3000]);cache[key]=q,Checkpoint(q,3000)
    q,cp=cache[key];b=cp.node(q['actions']);old=b.hostile.coroutines;fixed=[]
    mspot=r.choices(('C6','D9','E9','F7'),weights=(10,3,4,2))[0]
    eway=r.choice(('old','held','late','late','none'));est=r.choice(range(3630,5100,30)) if eway=='late' else 3035
    espot='D9' if eway in ('old','held') else r.choice(('D9','C6','F7','E9','F5','E5'))
    ms=r.choice((3200,3280,3360,3400,3400,3460,3560))
    bset=r.choice(('E9','E9','F7','F5','C6'));lset=r.choice([s for s in ('D9','D9','F7','E5','E9','C6') if s not in (bset,mspot)])
    stations={M:(ms,mspot,'l'),B:(r.choice(range(4430,5000,23)),bset,r.choice('llurd')),
              L:(r.choice(range(4560,5420,23)),lset,r.choice('lllurd')),S:(r.choice(range(5710,6510,24)),r.choice(('E9','F5','F7','E5','D9')),'l')}
    if eway!='none':stations[E]=(est,espot,r.choice('lllrdu'))
    if sub!=A:
        stations[sub]=(r.choice(range(3400,6740,45)),r.choice(('D9','F7','E9','C6','F5','E5')),r.choice('lllrud'))
    jsp=r.choice(('E5','F7','F5','D9','C6'));stations[J]=(r.choice(range(4420,5870,27)),jsp,'l')
    w1=r.choice((3220,3250,3280,3280,3310,3360,3400,3450));w2=r.choice(range(5610,6430,19))
    m1=r.choice((3900,3950,4000,4060,4060,4120,4210,4380));m2=r.choice(range(7260,8800,24))
    aims={W:w1,M:m1,E:r.choice(range(3100,4070,22)),L:r.choice(range(5350,6070,25)),B:r.choice(range(4670,5140,18)),
          S:r.choice(range(6100,6800,18)),N:3550,T:3970}
    bnext=r.choice(range(6100,7800,33));duration=r.choice((0,0,0,175,250,330));bout=r.choice((0,0,0,5360,5550,5750,6070))
    eret=3261 if eway=='old' else r.choice((0,0,0,3800,4370,4960));mout=r.choice((0,0,0,0,4860,4943,5060,5180))
    depart={M:mout,E:eret,B:bout};priority=r.choice((False,True));strict=r.choice((False,True));bought={};sold=set();last={};used=Counter()
    def add(a):fixed.append(a);b.actions[a['frame']].append(a)
    def tick():
        old();f=b.frame
        if f%3:return
        for u,at in depart.items():
            if at and f>=at and u in b.operators and u not in sold:add(out(f,u));sold.add(u)
        for u,(at,t,di) in sorted(stations.items(),key=lambda z:z[1][0]):
            if f<max(at,b.ready_at[u]) or u in bought or u in b.operators or u==J and not b.inventory.get(J):continue
            if tuple(pos(t).values()) in b.occupied():continue
            cost=40 if u==J else int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
            if cost>b.dp:
                if strict:break
                continue
            add(put(f,u,t,di));bought[u]=f;break
        for u,a in tuple(b.operators.items()):
            if u not in aims or f-last.get(u,-999)<54:continue
            first=aims[u] if not used[u] else {W:w2,M:m2,B:bnext}.get(u,aims[u])
            if f<first:continue
            if u==N:
                h=a.handler
                if h.mode is not None or h.gauge.state.points<h.gauge.state.cost:continue
                cand=b.targets(a,h.cells[0])
                if not cand or priority and sp in b.live and f<5200 and cand[0].id!=sp:continue
            elif not ready(a,f):continue
            add(cast(f,u));used[u]+=1;last[u]=f
            if u==B and duration:add(cast(f+duration,u))
    b.hostile.coroutines=tick;d=b.run();dead={e['target']:e['frame'] for e in d['events'] if e['kind']=='enemy_killed'}
    hp=lambda k:0 if k in dead else round(b.enemies[k].hp/2**32) if k in b.enemies else 95000
    v=dict(i=i,k=d['kills'],f=d['through_frame'],stop=d['stop'],sub=sub,battle=bs,gun=dead.get(gun),drop=dead.get(sp),hs=hp(sp),hg=hp(gun),
           six=sum(k.startswith(('w0-f5-','w0-f6-')) for k in dead),a2=sum(k.startswith('w0-f12-') for k in dead),h=round(sum(e.hp for e in b.live.values())/2**32),
           alive=list(b.operators),j=bought.get(J),ew=eway)
    return v,plan(q,add=fixed)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);r=random.Random(tag);best={};seeds=((0,0),(1674068556,1579515129),(1856439338,1888677746))
    with ProcessPoolExecutor(w) as pool,(here/f'single-mid-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(trial,[(i,r.choice((A,T,N,N)),*r.choice(seeds),r.randrange(2**31)) for i in range(n)],chunksize=5):
            print(json.dumps(v),file=log);key=v['sub'],v['battle'],v['ew'],bool(v['gun']),bool(v['drop'])
            ranks=((v['k'],v['f']),(-v['hg']-v['hs'],v['f']),(v['six'],len(v['alive']),v['k']),(v['f'],v['k']))
            if any(s>best.get((key,j),()) for j,s in enumerate(ranks)):
                (here/f'single-mid-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,s in enumerate(ranks):best[key,j]=max(best.get((key,j),()),s)
