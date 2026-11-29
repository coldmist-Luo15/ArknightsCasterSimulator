"""Protect the eastern squad while Nymph fears the sponsor into the first Lappland skill."""
from rolling import *
cache={}
gun='w0-f0-a9-n0'
sponsor='w0-f4-a0-n0'
def trial(job):
    i,root,seed=job;r=random.Random(seed)
    if root not in cache:
        q=load(root);q['actions']=[a for a in q['actions'] if a['frame']<2451];cache[root]=q,Checkpoint(q,2451)
    q,cp=cache[root];b=cp.node(q['actions'],end=7450);base=b.hostile.coroutines;extra=[]
    wspot=r.choices(('C6','F11','D9','E9','F7'),(6,5,1,3,1))[0]
    mspot=r.choice([x for x in ('E9','E9','D9','D9','F7','E5','F11') if x!=wspot])
    espot=r.choice([x for x in ('F11','E9','D9','E5','F7','C6','F5') if x not in (mspot,wspot)])
    takegun=r.choice([True,True,True,False]);early=r.choice([False,False,True]);keep=r.choice((False,False,True))
    places={W:(r.choice([2510,2580,2635,2661,2661,2690,2735,2780]),wspot,'l'),
            M:(r.choice(range(2835,3490,17)),mspot,'l'),
            E:(r.choice(range(3160,4020,21)) if not early else r.choice(range(2730,3060,12)),espot,r.choice('lllurdr'))}
    outs={T:r.choice([2460,2510,2520,2550,2590,2650]),L:r.choice([0,0,3125,3170,3210,3250,3300,3380,3500])}
    aim={W:r.choice(range(2865,3280,9)),L:r.choice(range(2705,2810,5)),M:r.choice(range(3690,4630,18)),E:r.choice(range(3100,4090,19)),
         S:5400,T:6200,N:r.choice(range(3380,3860,12))}
    js=r.choice(('E5','E5','E5','F5','F7','C6','D9','E9'))
    ss=r.choice([t for t in ('F5','F5','F7','C6','E5') if t!=js])
    places[J]=(r.choice(range(4800,5540,23)),js,'l');places[S]=(r.choice(range(5230,5520,9)),ss,'r')
    places[T]=(r.choice(range(6200,6730,25)),r.choice(('F7','D9','E9','C6')),'l')
    late_n=r.choice((0,0,60,120,210));follow=r.choice([True,True,True,False])
    bought={};sold=set();last={};dark=False;spfirst=None;gust=None;watch={}
    def add(a):extra.append(a);b.actions[a['frame']].append(a)
    def tick():
        nonlocal gust,spfirst
        base();f=b.frame
        if f%3:return
        cannon=b.enemies.get(gun)
        if gust is None and cannon and not cannon.alive:gust=f
        for u,g in outs.items():
            if g and f>=g and u in b.operators and u not in sold:
                if u==L and takegun and not gust:continue
                add(out(f,u));sold.add(u)
        for u,(at,s,di) in sorted(places.items(),key=lambda z:z[1][0]):
            if u in bought or u in b.operators or f<max(at,b.ready_at[u]) or u==J and not b.inventory.get(J):continue
            if u==E and takegun and not early and not gust:continue
            if u==T and u in sold and f<5000:continue
            if tuple(pos(s).values()) in b.occupied():continue
            cost=40 if u==J else int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
            if b.dp<cost:continue
            add(put(f,u,s,di));bought[u]=f;break
        for u,a in tuple(b.operators.items()):
            if u not in aim or f<aim[u] or f-last.get(u,-999)<42:continue
            if u==N:
                h=a.handler
                if h.mode is not None or h.gauge.state.points<h.gauge.state.cost:continue
                targets=b.targets(a,h.cells[0])
                if not targets:continue
                if follow and targets[0].id!=sponsor and f<4980:continue
                if N in last and f-last[N]<late_n:continue
            elif not ready(a,f):continue
            if u==M and keep and b.enemies.get(sponsor) and b.enemies[sponsor].col<3 and f<4650:continue
            add(cast(f,u));last[u]=f
    b.hostile.coroutines=tick;d=b.run()
    dead={e['target']:e['frame'] for e in d['events'] if e['kind']=='enemy_killed'}
    hp=lambda k:0 if k in dead else round(b.enemies[k].hp/2**32) if k in b.enemies else 95000
    rec=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],gun=dead.get(gun),drop=dead.get(sponsor),hg=hp(gun),hs=hp(sponsor),
             six=sum(x.startswith(('w0-f5-','w0-f6-')) for x in dead),alive=list(b.operators),j=bought.get(J),m=mspot,w=wspot,e=espot)
    return rec,plan(q,add=extra)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={}
    with ProcessPoolExecutor(w) as pool,(here/f'nymph-corridor-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(trial,[(i,r.choice(roots),r.randrange(2**31)) for i in range(n)],chunksize=4):
            print(json.dumps(v),file=log)
            key=(v['root'],bool(v['gun']),bool(v['drop']),v['k'],v['six'],v['w'])
            ranks=((-(v['hg']+v['hs']),v['f']),(len(v['alive']),v['f'],-v['hg']-v['hs']),(v['f'],len(v['alive'])))
            if any(s>best.get((key,j),()) for j,s in enumerate(ranks)):
                (here/f'nymph-corridor-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,s in enumerate(ranks):best[key,j]=max(best.get((key,j),()),s)
