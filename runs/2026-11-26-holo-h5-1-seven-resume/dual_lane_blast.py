"""Put the full Marcille chant across both A2 routes and assign the freed platform to Volcano."""
from rolling import *
from pinned_inputs import warm
cache={}
def trial(job):
    i,root,layout,sd=job;r=random.Random(sd)
    if root not in cache:
        q=load(root);cache[root]=q,Checkpoint(q,5410)
    q,cp=cache[root];v=deepcopy(q)
    ss,sd0,bs,bd,ts,td,es,ed,js=layout
    places={S:(ss,sd0),B:(bs,bd),T:(ts,td),E:(es,ed),J:(js,'l')}
    shift=r.choice((0,0,-64,55,120,240,-145))
    full=r.choice(range(7960,8830,9))
    sf=r.choice(range(8180,8915,13));mf=r.choice(range(8110,8780,13))
    wf=r.choice(range(8995,9385,9));tf=r.choice(range(7700,8260,13))
    ey=r.choice(range(7710,9210,19))
    first=r.choices((False,True),weights=(2,6))[0]
    second=r.choices((False,True),weights=(3,5))[0]
    seq=([7305+shift,7461+shift] if first else [])+([7902+shift,8068+shift] if second and 8068+shift+105<full else [])+[full]
    schedule=[]
    for a in v['actions']:
        f,u=a['frame'],a['operator_id']
        if f>=5410:
            if u==L or u==T and a.get('kind')=='withdraw':continue
            if 'row' in a and u in places:
                t,d=places[u];a.update(pos(t),direction=face[d])
                if u==E:a['frame']=ey
            elif a.get('kind')=='skill':
                if u==B:continue
                if u==E:continue
                if u==T and f>7000:a['frame']=tf
                if u==S and f>7000:a['frame']=sf
                if u==M and f>7000:a['frame']=mf
                if u==W and f>8500:a['frame']=wf
        schedule.append(a)
    schedule.extend(cast(f,B) for f in seq)
    v['actions']=sorted(schedule,key=lambda a:a['frame'])
    b=cp.node(v['actions']);old=b.hostile.coroutines;actual=[];last={};bought=set()
    lag=r.choice((0,0,0,12,28,54,90,160,245));seen=None
    ltime=r.choice(range(9080,10420,17)); preferences=r.sample(list(tiles),len(tiles));lpos=r.choice(tiles);ld=r.choice('llrud')
    if r.random()<.6:sale=r.choice((9368,9409,9428,9430,9433,9436,9441,9490))
    else:sale=None
    def add(a):b.actions[a['frame']].append(a);actual.append(a)
    def tick():
        nonlocal seen
        old();f=b.frame
        if sale==f and T in b.operators:add(out(f,T))
        if f%3:return
        if f>ey and E in b.operators and E not in last and ready(b.operators[E],f):
            if seen is None:seen=f
            if f-seen>=lag:add(cast(f,E));last[E]=f
        for u in (L,S,W,M,E,T,B):
            if u!=L and f<9750 or u==L and f<ltime or u in bought or u in b.operators or f<b.ready_at[u]:continue
            cost=int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
            if b.dp<cost:continue
            pref=([lpos]+preferences) if u==L else preferences
            tile=next((t for t in pref if tuple(pos(t).values()) not in b.occupied()),None)
            if tile:
                add(put(f,u,tile,ld if u==L else 'l'));bought.add(u);break
        for u,a in tuple(b.operators.items()):
            if u not in b.cards or u!=L and f<9780 or f-last.get(u,-999)<90:continue
            if ready(a,f):add(cast(f,u));last[u]=f
    b.hostile.coroutines=tick;d=b.run();ee=d['events'];dead={e['target'] for e in ee if e['kind']=='enemy_killed'};loss=next(((e['target'],round(e['hp'])) for e in ee if e['kind']=='enemy_escaped'),('',0))
    hp=lambda k:0 if k in dead else round(b.enemies[k].hp/2**32) if k in b.enemies else 54000
    a2=[f'w0-f12-a{n}-n0' for n in (0,1)];wing=[f'w0-f11-a{n}-n0' for n in (8,9,10)]
    rec=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],h=round(sum(o.hp for o in b.live.values())/2**32)+loss[1],loss=loss,stop=d['stop'],layout=layout,
             low=sum(k in dead for k in wing),a2=sum(k in dead for k in a2),air=sum(hp(k) for k in wing+a2),full=full,fire=last.get(E))
    return rec,plan(v,add=actual)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={};jobs=[]
    for i in range(n):
        bs,bd=r.choices((('C6','l'),('F5','d'),('F7','d'),('D9','l'),('E5','d'),('F7','l')),weights=(6,6,7,5,4,2))[0]
        free=[t for t in ('F5','F7','D9','E5','C6') if t!=bs]
        def pick(wanted):
            t=next((t for t in wanted if t in free),free[0]);free.remove(t);return t
        js=pick(r.choices((('E5','F7','C6'),('F7','E5','C6'),('C6','F7','E5')),weights=(12,3,1))[0])
        ss=pick(r.choices((('F5','F7','C6','E5'),('F7','F5','E5'),('D9','E5','C6')),weights=(12,3,1))[0])
        ts=pick(r.choices((('D9','F7','E5'),('F7','D9','C6'),('C6','F7','D9')),weights=(10,4,2))[0]);es=free[0]
        layout=(ss,r.choice('rrrrlud'),bs,bd,ts,r.choice('lllludr'),es,r.choice('uuuurld') if es=='C6' else r.choice('llud'),js)
        jobs.append((i,r.choice(roots),layout,r.randrange(2**30)))
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'dual-lane-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as outlog:
        for v,q in pool.map(trial,jobs,chunksize=4):
            print(json.dumps(v),file=outlog);key=v['root'],v['layout'][2],v['a2'],v['low'],v['k'];scores=((v['f'],-v['h']),(-v['h'],v['f']),(-v['air'],v['k']))
            if any(val>best.get((key,j),()) for j,val in enumerate(scores)):
                (here/f'dual-lane-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,val in enumerate(scores):best[key,j]=max(val,best.get((key,j),()))
