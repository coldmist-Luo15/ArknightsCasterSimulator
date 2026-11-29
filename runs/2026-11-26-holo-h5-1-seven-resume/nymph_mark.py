"""Branch directly before the artillery's second mark in the F11 Lappland / C6 Volcano route."""
from rolling import *
cache={}
gun='w0-f0-a9-n0';sp='w0-f4-a0-n0'
def trial(job):
    i,root,seed=job;r=random.Random(seed);cut=3180 if root.endswith('697') else 2900
    if root not in cache:
        q=load(root);cache[root]=q,Checkpoint(q,cut)
    q,cp=cache[root];b=cp.node([],end=6500);old=b.hostile.coroutines;fixed=[]
    es=r.choice(('D9','E9','F11','F7'));ws='F11' if root.endswith('697') else 'C6'
    mt=r.choice(('D9','D9','E9','E9','E5','F7','F7','F11','C6'))
    if mt==ws:mt='D9'
    start=r.choice(range(3190,3810,13));waitgun=r.choice((False,False,False,True));mfirst=r.choice(range(3860,4740,19))
    wstart=r.choice((3180,3186,3195,3210,3240,3270));wskill=r.choice(range(3130,3790,11)) if ws=='F11' else r.choice(range(2900,3450,11))
    nfirst=r.choice(range(3180,3750,13)) if ws=='F11' else r.choice(range(3120,3830,14))
    nb=r.choice((0,0,0,60,120,180,270));target=r.choice(('sp','sp','mixed','any'));eret=r.choice((0,0,3470,3510,3555,3610,3680,3770,3900))
    jspot=r.choice(('E5','E5','F5','F7','C6','D9'));ss=r.choice([t for t in ('F5','F5','F7','E5','C6','D9') if t!=jspot])
    jt=r.choice(range(4380,5400,21));st=r.choice(range(5235,5470,12))
    protect=r.choice((False,False,True));sellN=r.choice((0,0,0,3890,3950,3995,4040))
    secondwind=r.choice((0,0,0,55,100));fixed=[];bought={};last={};sold=set();firstlock={}
    def add(a):fixed.append(a);b.actions[a['frame']].append(a)
    def tick():
        old();f=b.frame
        if f%3:return
        for u,t in ((E,eret),(N,sellN)):
            if t and f>=t and u in b.operators and u not in sold:add(out(f,u));sold.add(u)
        g=b.enemies.get(gun)
        if protect and g and g.alive and (c:=b.hostile.states.get(gun)) and c.release and 0<c.release-f<=4:
            for a in c.targets:
                if a.uid in (M,L) and a.alive and a.uid not in sold:add(out(f,a.uid));sold.add(a.uid)
        lineup=[(W,wstart,ws,'l'),(M,start,mt,'l'),(J,jt,jspot,'l'),(S,st,ss,'r'),(T,6150,es,'l')]
        if ws=='C6':lineup.append((E,3575,es,'r'))
        for u,at,t,dr in lineup:
            if u in bought or u in sold or u in b.operators or f<max(b.ready_at[u],at) or u==J and not b.inventory.get(J):continue
            if u==M and waitgun and g and g.alive:continue
            if tuple(pos(t).values()) in b.occupied():continue
            cost=40 if u==J else int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
            if cost<=b.dp:add(put(f,u,t,dr));bought[u]=f;break
        for u,a in tuple(b.operators.items()):
            if u not in b.cards or u in sold or f-last.get(u,-999)<44:continue
            mark={N:nfirst,W:wskill,M:mfirst,E:3500 if ws=='C6' else 5000,L:3950,S:5550,T:6400}.get(u,10000)
            if f<mark:continue
            if u==N:
                h=a.handler
                if h.mode is not None or h.gauge.state.points<h.gauge.state.cost:continue
                arr=b.targets(a,h.cells[0])
                if not arr or last.get(N) and f-last[N]<nb:continue
                if target in ('sp','mixed') and f<4850 and arr[0].id!=sp and (target=='sp' or f>3480):continue
            elif not ready(a,f):continue
            if u in (M,W) and secondwind and u not in last:
                firstlock.setdefault(u,f)
                if f-firstlock[u]<secondwind:continue
            add(cast(f,u));last[u]=f
    b.hostile.coroutines=tick;d=b.run();dead={e['target']:e['frame'] for e in d['events'] if e['kind']=='enemy_killed'}
    hp=lambda k:0 if k in dead else round(b.enemies[k].hp/2**32)
    v=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],gun=dead.get(gun),drop=dead.get(sp),hg=hp(gun),hs=hp(sp),
           m=mt,six=sum(k.startswith(('w0-f5-','w0-f6-')) for k in dead),alive=list(b.operators),j=bought.get(J),dp=b.dp,
           wend=next((e['frame'] for e in d['events'] if e['kind']=='operator_defeated' and e['operator_id']==W),d['through_frame']),
           mend=next((e['frame'] for e in d['events'] if e['kind']=='operator_defeated' and e['operator_id']==M),d['through_frame'] if M in b.operators else 0))
    return v,plan(dict(q,actions=[a for a in q['actions'] if a['frame']<cut]),add=fixed)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={}
    with ProcessPoolExecutor(w) as pool,(here/f'nymph-mark-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(trial,[(i,r.choice(roots),r.randrange(2**31)) for i in range(n)],chunksize=5):
            print(json.dumps(v),file=log);key=v['root'],v['m'],bool(v['gun']),bool(v['drop'])
            ranks=((v['k'],v['f']),(-v['hg']-v['hs'],v['f']),(v['six'],v['wend']+v['mend'],v['k']),(v['f'],v['k']))
            if any(s>best.get((key,j),()) for j,s in enumerate(ranks)):
                (here/f'nymph-mark-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,s in enumerate(ranks):best[key,j]=max(best.get((key,j),()),s)
