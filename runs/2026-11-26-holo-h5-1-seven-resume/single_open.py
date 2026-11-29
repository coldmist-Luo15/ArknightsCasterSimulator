"""Explore the 61-enemy contract with the opening Phalanx skill and a targeted second deployment."""
from rolling import *
cache={}
gun='w0-f0-a9-n0';sponsor='w0-f4-a0-n0'
def run_open(job):
    i,sub,bs,ms,sd=job;r=random.Random(sd);key=sub,bs,ms
    if key not in cache:
        q=load('single_artillery')
        if sub!=A:q=plan(q,squad={A:dict(operator_id=sub,skill=2 if sub==N else 3,module='Y' if sub==N else 'X')})
        q.update(battle_random_seed=bs,map_random_seed=ms,actions=[a for a in q['actions'] if a['frame']<1280])
        cache[key]=q,Checkpoint(q,1280)
    q,cp=cache[key];b=cp.node(q['actions'],end=7450);old=b.hostile.coroutines;fixed=[]
    first=r.choices((E,L,T if sub==T else B,B,W,N if sub==N else L),weights=(5,5,3,4,3,1))[0]
    second=r.choice([u for u in (W,M,E,B,L,sub) if u!=first and u!=A])
    others=[u for u in (W,M,E,B,L,sub) if u not in (first,second,A)];r.shuffle(others)
    order=[first,second]+others
    spots={W:('F11','F11','F11','E9','D9','C6'),M:('E9','D9','C6','F5','F7'),E:('F7','F5','E5','C6','D9','F11','E9'),
           L:('F7','E5','F5','F11','C6','E9'),B:('E5','F5','F7','E9','D9','C6'),T:('E5','F5','C6','D9','F7'),N:('E5','F5','F7','D9','E9','C6')}
    if r.random()<.74:others.sort(key=lambda u:r.random()*1.5+(0 if u in (M,W) else 1))
    order=[first,second]+others
    loc={u:r.choice(spots[u]) for u in order}
    dr={u:r.choice('lllrud') for u in order};dr[W]='l'
    begin={u:r.choice(range(1400,2160,24)) if ix==0 else r.choice(range(2000,2980,36)) if ix==1 else r.choice(range(2800,3840,40)) if ix==2 else r.choice(range(3200,4980,64)) for ix,u in enumerate(order)}
    activate={u:r.choice(range(1780,2520,30)) if u==first else r.choice(range(2490,3440,32)) if u==second else r.choice(range(3100,4300,39)) for u in order}
    sdexit=r.choice((0,1980,2030,2080,2135,2180,2250,2320,2450,2600))
    surrender={u:r.choice((0,0,0,200,340,410,460,540)) if u in (E,B,T) or u==L and r.random()<.4 else 0 for u in order}
    dur=r.choice((0,0,0,0,0,135,225,325)); want_j=r.choice((False,True,True));js=r.choice(('E5','F5','F7','C6','D9'))
    slip=r.choice((True,False));bought={};used=Counter();ret={};last={};sold=set();saved=set()
    def add(a):fixed.append(a);b.actions[a['frame']].append(a)
    def tick():
        old();f=b.frame
        if f%3:return
        if sdexit and f>=sdexit and S in b.operators and S not in sold:add(out(f,S));sold.add(S)
        for u,at in tuple(ret.items()):
            if f>=at and u in b.operators and u not in sold:add(out(f,u));sold.add(u)
        lineup=order.copy()
        if want_j and b.inventory.get(J):lineup.insert(0,J)
        if S in sold and f>=b.ready_at[S]:lineup.insert(0,S)
        for u in lineup:
            if u in bought or u in b.operators or f<max(begin.get(u,0),b.ready_at[u]):continue
            price=40 if u==J else int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
            if b.dp<price:
                if not slip:break
                continue
            t=js if u==J else 'F5' if u==S else loc[u]
            if tuple(pos(t).values()) in b.occupied():continue
            add(put(f,u,t,dr.get(u,'r')));bought[u]=f;break
        for u,a in tuple(b.operators.items()):
            if u not in b.cards or u==A or (u!=S and u not in bought) or f<activate.get(u,0) or f-last.get(u,-1000)<75:continue
            if u==N:
                h=a.handler
                if h.mode is not None or h.gauge.state.points<h.gauge.state.cost or not b.targets(a,h.cells[0]):continue
            elif not ready(a,f):continue
            add(cast(f,u));last[u]=f;used[u]+=1
            if u==B and dur:add(cast(f+dur,u))
            if surrender.get(u) and used[u]==1:ret[u]=f+surrender[u]
    b.hostile.coroutines=tick;d=b.run();ds={e['target']:e['frame'] for e in d['events'] if e['kind']=='enemy_killed'}
    hp=lambda k:0 if k in ds else round(b.enemies[k].hp/2**32) if k in b.enemies else 95000
    er=[f'w0-f0-a{x}-n0' for x in (1,2,3,9)];h=sum(hp(x) for x in er)
    rec=dict(i=i,k=d['kills'],f=d['through_frame'],stop=d['stop'],front=sum(x.startswith(('w0-f0-','w0-f1-','w0-f2-','w0-f3-')) for x in ds),
             ice=h,gun=ds.get(gun),hg=hp(gun),drop=ds.get(sponsor),hs=hp(sponsor),six=sum(x.startswith(('w0-f5-','w0-f6-')) for x in ds),
             alive=list(b.operators),dp=b.dp,sub=sub,battle=bs,map=ms,first=first)
    return rec,plan(q,add=fixed)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);r=random.Random(tag);best={}
    seeds=[(0,0),(1674068556,1579515129),(833391439,602028003)]
    jobs=[]
    for i in range(n):
        sub=r.choices((T,N,A),weights=(6,3,1))[0];bs,ms=r.choice(seeds)
        jobs.append((i,sub,bs,ms,r.randrange(2**31)))
    with ProcessPoolExecutor(w) as pool,(here/f'single-open-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(run_open,jobs,chunksize=5):
            print(json.dumps(v),file=log)
            key=v['sub'],v['battle'],bool(v['drop']),bool(v['gun']),v['first']
            ranks=((v['k'],v['f']),(v['front'],-v['ice'],v['f']),(-(v['hs']+v['hg']),v['f']), (v['six'],len(v['alive']),v['k']),(v['f'],v['k'],len(v['alive'])))
            if any(s>best.get((key,j),()) for j,s in enumerate(ranks)):
                (here/f'single-open-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,s in enumerate(ranks):best[key,j]=max(best.get((key,j),()),s)
