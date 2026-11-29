"""Time Logos S3 for the initial artillery's approach, then protect the next unit through its first skill."""
from rolling import *
cache={}
gun='w0-f0-a9-n0';sp='w0-f4-a0-n0'
def trial(job):
    i,bs,ms,seed=job;r=random.Random(seed)
    if (bs,ms) not in cache:
        q=load('nov27-logos-s3-reference');q.update(battle_random_seed=bs,map_random_seed=ms)
        q['actions']=[a for a in q['actions'] if a['frame']<1300];cache[bs,ms]=q,Checkpoint(q,1300)
    q,cp=cache[bs,ms];b=cp.node(q['actions'],end=6900);old=b.hostile.coroutines;fixed=[]
    start_l=r.choice(range(1390,2400,12));t0=r.choice((1920,1938,1948,1975,2010))
    sor=r.choice((1625,1650,1670,1688,1705,1760));bor=r.choice((1640,1662,1680,1710,1740))
    b0=r.choice((1950,2000,2020,2060,2100,2170,2210));b1=r.choice(range(2280,2620,16));b2=r.choice(range(2720,3060,12))
    rt=r.choice((0,2590,2660,2700,2750,2820,2930));retb=r.choice((0,2980,3040,3100,3190,3320))
    tloc=r.choice(('E5','E5','E5','F5','C6'));bloc=r.choice([x for x in ('F5','F5','E5','F7','C6') if x!=tloc])
    asp=r.choice(('C6','C6','E9','D9','F5','F11','E5'));wsp=r.choice([x for x in ('F11','F11','F11','E9','D9','C6') if x!=asp])
    msp=r.choice([x for x in ('E9','E9','D9','C6','F7','F5') if x not in (asp,wsp)])
    drops={B:(bor,bloc,'r'),T:(t0,tloc,r.choice('lllr')),W:(r.choice(range(2720,3250,19)),wsp,'l'),
           E:(r.choice(range(2540,3330,19)),asp,r.choice('llurdu')),M:(r.choice(range(2900,3620,20)),msp,'l')}
    js=r.choice(('E5','E5','F5','C6','F7','D9'));ss=r.choice([s for s in ('F5','F7','F5','E5','C6') if s!=js])
    drops[J]=(r.choice(range(4790,5490,20)),js,'l');drops[S]=(sor+3675,ss,'r')
    aims={L:start_l,T:r.choice(range(2190,2410,12)),W:r.choice(range(3180,3770,21)),E:r.choice(range(2990,3600,15)),M:r.choice(range(3730,4860,24)),S:5430}
    scheduled=[out(sor,S),cast(b0,B),cast(b1,B),cast(b2,B)]
    if r.random()<.7:scheduled.append(cast(b1+r.choice((40,105,160,215)),B))
    if rt:scheduled.append(out(rt,T))
    if retb:scheduled.append(out(retb,B))
    for a in scheduled:b.actions[a['frame']].append(a)
    bought={};last={};sold=set();protect=r.choice((False,True,True));le=r.choice((False,True));erec=r.choice((0,0,360,445,510));eout=None
    def add(a):fixed.append(a);b.actions[a['frame']].append(a)
    def tick():
        nonlocal eout
        old();f=b.frame
        if f%3:return
        if protect and 2550<=f<3900:
            c=b.hostile.states.get(gun)
            if c and c.release and 0<c.release-f<=4:
                for a in c.targets:
                    if a.uid in (T,E) or a.uid==L and le:
                        if a.alive and a.uid not in sold:add(out(f,a.uid));sold.add(a.uid)
        if eout and f>=eout and E in b.operators and E not in sold:add(out(f,E));sold.add(E)
        for u,(at,t,dr) in sorted(drops.items(),key=lambda z:z[1][0]):
            if u in bought or u in b.operators or f<max(b.ready_at[u],at) or u==J and not b.inventory.get(J):continue
            if tuple(pos(t).values()) in b.occupied():continue
            cost=40 if u==J else int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
            if b.dp>=cost:add(put(f,u,t,dr));bought[u]=f;break
        for u,a in tuple(b.operators.items()):
            if u not in aims or u==S and u not in bought or f<aims[u] or f-last.get(u,-999)<150 or not ready(a,f):continue
            add(cast(f,u));last[u]=f
            if u==E and erec:eout=f+erec
    b.hostile.coroutines=tick;d=b.run();dead={e['target']:e['frame'] for e in d['events'] if e['kind']=='enemy_killed'}
    hp=lambda k:0 if k in dead else round(b.enemies[k].hp/2**32) if k in b.enemies else 95000
    early=[f'w0-f0-a{x}-n0' for x in (1,2,3,9)]
    v=dict(i=i,k=d['kills'],f=d['through_frame'],stop=d['stop'],battle=bs,map=ms,gun=dead.get(gun),drop=dead.get(sp),hs=hp(sp),hg=hp(gun),ice=sum(hp(k) for k in early),
           six=sum(k.startswith(('w0-f5-','w0-f6-')) for k in dead),front=sum(k.startswith(('w0-f0-','w0-f1-','w0-f2-','w0-f3-')) for k in dead),alive=list(b.operators),dp=b.dp)
    return v,plan(q,add=scheduled+fixed)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);r=random.Random(tag);best={}
    seeds=((1674068556,1579515129),(1073240171,1888116969),(1856439338,1888677746))
    with ProcessPoolExecutor(w) as pool,(here/f'logos-field-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(trial,[(i,*r.choice(seeds),r.randrange(2**31)) for i in range(n)],chunksize=5):
            print(json.dumps(v),file=log);key=v['battle'],v['front'],bool(v['gun']),bool(v['drop'])
            ranks=((v['k'],v['f']),(-v['ice']-v['hs'],v['f']),(v['six'],len(v['alive']),v['k']),(len(v['alive']),v['f'],v['dp']))
            if any(s>best.get((key,j),()) for j,s in enumerate(ranks)):
                (here/f'logos-field-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,s in enumerate(ranks):best[key,j]=max(best.get((key,j),()),s)
