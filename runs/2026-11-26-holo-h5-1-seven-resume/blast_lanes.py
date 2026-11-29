"""Place Marcille's completed chant across the lower three A1s and two A2s at actual path intersections."""
from rolling import *
cache=OrderedDict()
shapes=(('F7','d','E5','F5'),('C6','l','E5','F5'),('F5','d','E5','F7'),('D9','l','E5','F5'),('E5','d','F7','F5'),('F7','l','E5','F5'))
def trial(job):
    i,root,shape,seed=job;r=random.Random(seed);bs,dr,js,ss=shapes[shape];key=(root,shape)
    if key not in cache:
        q=load(root);q=deepcopy(q)
        for a in q['actions']:
            if 'row' in a and 4600<a['frame']<6200 and a['operator_id'] in (J,S):a.update(pos(js if a['operator_id']==J else ss))
        cp=Checkpoint(q,6400)
        if len(cache)>=18:cache.popitem(last=False)
        cache[key]=q,cp
    q,cp=cache[key]
    if not cp.playable:return None,None
    b=cp.node([]);base=b.hostile.coroutines;fixed=[]
    existing={a.uid for a in b.operators.values()};mspot=next((a for a in b.operators.values() if a.uid==M),None);mpos=(mspot.row,mspot.col) if mspot else None
    tsp=r.choice([s for s in ('D9','D9','E9','C6','F7','F11') if s not in (bs,js,ss) and tuple(pos(s).values())!=mpos])
    bsp=r.choice([6426,6426,6426,6460,6540,6670,6910,7180,7460,7710]) if bs in ('C6','D9','F5') else r.choice((6426,6426,6426,6460,6660,6840))
    if bs=='D9' and mpos==tuple(pos(bs).values()):return None,None
    # The two short chants are optional. The last press has no later input, so its entire mana pool is paid out.
    short1=r.choices((0,7000,7160,7245,7305,7380,7450,7540),weights=(3,1,1,1,3,1,1,1))[0]
    short2=r.choice((0,0,0,7780,7850,7902,7960,8010,8060))
    release=r.choice(range(7935,8850,9));gap1=r.choice((80,125,156,185,215,260));gap2=r.choice((80,125,162,185,215))
    inputs=[f for f in ([short1,short1+gap1] if short1 else [])+([short2,short2+gap2] if short2 and short2+gap2+40<release else [])+[release] if f>=6400]
    for f in sorted(set(inputs)):
        a=cast(f,B);fixed.append(a);b.actions[f].append(a)
    firstW=r.choice((6520,6590,6642,6673,6740));secondW=r.choice(range(8910,9350,12))
    sf=r.choice(range(7810,8890,16));mf=r.choice([0,0,*range(7930,8830,22)])
    twhen=r.choice((6760,6900,7020,7110,7187,7330,7470));tskill=r.choice(range(7420,8020,16))
    et=r.choice(range(7710,9290,24));lt=r.choice(range(7480,9290,25))
    available=[t for t in ('C6','F7','E9','D9','F11','F5','E5') if t!=js];ep=r.sample(available,len(available));lp=r.sample(available,len(available))
    priority=r.choice((E,L));placefar=r.choice((120,260,480,10000));wait=r.choice((0,0,0,60,120))
    stations={B:(bsp,[bs],dr),T:(twhen,[tsp],r.choice('lludd')),E:(et,ep,r.choice('lduur')),L:(lt,lp,r.choice('lurd'))}
    last={};bought={};seen={};fired=Counter();withdrawn=set();shed=r.choice((0,0,0,8500,8560,8620,8740,8890))
    def add(a):fixed.append(a);b.actions[a['frame']].append(a)
    def tick():
        base();f=b.frame
        if f%3:return
        if shed and f>=shed and T in b.operators and T not in withdrawn:add(out(f,T));withdrawn.add(T)
        for u in (B,T,priority,L if priority==E else E):
            at,arr,face1=stations[u]
            if u in bought or u in b.operators or f<max(at,b.ready_at[u]):continue
            cost=int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
            if b.dp<cost:continue
            avail=[t for j,t in enumerate(arr) if (j==0 or f>=at+placefar) and tuple(pos(t).values()) not in b.occupied()]
            if avail:
                add(put(f,u,avail[0],face1));bought[u]=f;break
        for u,a in tuple(b.operators.items()):
            if u in (J,B) or u not in b.cards or f-last.get(u,-999)<180 or not ready(a,f):continue
            mark={S:sf,M:mf or 15000,T:tskill,L:6400,E:6400,W:firstW if not fired[W] else secondW}.get(u,14000)
            if f<mark:continue
            if u==E:
                seen.setdefault(u,f)
                if f-seen[u]<wait:continue
            add(cast(f,u));last[u]=f;fired[u]+=1
    b.hostile.coroutines=tick;d=b.run();dead={e['target'] for e in d['events'] if e['kind']=='enemy_killed'}
    def hp(ids,default):return sum(round(b.enemies[k].hp/2**32) if k in b.enemies else default for k in ids if k not in dead)
    a2=[f'w0-f12-a{x}-n0' for x in (0,1)];lower=[f'w0-f11-a{x}-n0' for x in (8,9,10)];guns=['w0-f9-a1-n0','w0-f11-a6-n0','w0-f11-a7-n0']
    v=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],shape=shape,at=bought.get(B),a2=sum(k in dead for k in a2),h2=hp(a2,54000),low=sum(k in dead for k in lower),tail=hp(lower,24300),
           guns=sum(k in dead for k in guns),hg=hp(guns,96000),hp=round(sum(e.hp for e in b.live.values())/2**32),blasts=sum(e['kind']=='marcil_blast' and e['frame']>8100 and e['target'] in a2+lower for e in d['events']))
    return v,plan(dict(q,actions=[a for a in q['actions'] if a['frame']<6400]),add=fixed)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={}
    with ProcessPoolExecutor(w) as pool,(here/f'blast-lanes-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(trial,[(i,r.choice(roots),r.randrange(len(shapes)),r.randrange(2**31)) for i in range(n)],chunksize=4):
            if v is None:continue
            print(json.dumps(v),file=log);key=v['root'],v['shape'],v['a2'],v['low'],v['guns']
            ranks=((v['k'],v['f']),(-v['h2']-v['tail'],v['k']),(-v['hp'] if v['f']>8500 else -9999999,v['k']),(v['f'],v['k']))
            if any(s>best.get((key,j),()) for j,s in enumerate(ranks)):
                (here/f'blast-lanes-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,s in enumerate(ranks):best[key,j]=max(best.get((key,j),()),s)
