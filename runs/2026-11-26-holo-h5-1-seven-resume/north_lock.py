"""Withdraw Logos when the sponsor is down so S2 is available to lock the northern artillery from F5."""
from rolling import *
cache={}
north='w0-f11-a7-n0'; sponsor='w0-f4-a0-n0'
def trial(job):
    i,root,seed=job;r=random.Random(seed);cut=4172
    if root not in cache:
        q=load(root);cache[root]=q,Checkpoint(q,cut)
    q,cp=cache[root]
    st=r.choices(('F5','F7','E5'),weights=(5,3,2))[0]
    jt='E5' if st!='E5' else r.choice(('F5','F7','C6'))
    lt='F5' if jt!='F5' else 'E5'
    if lt in (st,jt):lt=r.choice(('F5','F7','E5','C6'))
    if st=='F5':lt='F5'
    if lt==jt:lt='F5' if st!='F5' and jt!='F5' else 'C6'
    bs=r.choice([s for s in ('F7','F7','D9','C6','F5') if s not in (st,jt,lt)])
    ts=r.choice([s for s in ('D9','D9','F7','C6','F5') if s not in (jt,st,lt,bs)] or ['D9'])
    es=r.choice(('C6','D9','E9','F7','F5','F11'))
    buff=r.choice((0,0,0,0,90,170,240,330))
    timing={L:r.choice(range(7750,8800,15)),B:r.choice(range(6870,8300,20)),T:r.choice(range(7350,8230,22)),
            W:r.choice((6530,6600,6642,6670,6750)),M:r.choice(range(7940,8890,21)),E:r.choice(range(8150,9430,24))}
    bfirst=r.choice((0,0,7080,7240,7305,7380))
    later=r.choice((8190,8370,8460,8530,8600,8634,8700,8800,8920))
    ssecond=r.choice(range(7590,8980,40))
    b=cp.node([]);base=b.hostile.coroutines;fixed=[]
    for a in q['actions']:
        if cut<=a['frame']<5410 and a['operator_id']!=L:b.actions[a['frame']].append(a);fixed.append(a)
    spawn_at=r.choice(range(5350,5520,12));rut=r.choice((0,0,0,30,80,160,260,420,600,750))
    spots={J:(r.choice((5330,5380,5436,5470,5550)),jt,'l'),S:(spawn_at,st,r.choice('rrdul')),B:(r.choice(range(6418,6760,12)),bs,r.choice('lllud')),
           T:(r.choice(range(6710,7490,21)),ts,r.choice('llldu')),E:(r.choice(range(8130,9340,22)),es,r.choice('llrdud'))}
    shed=r.choice((6060,6160,6300,6410,6580,6900,7180,7450,7720,7850,8100)) if st==lt else 0
    lwhen=r.choice(range(7400,8550,20));third=r.choice(('F5','F7','C6','D9','E9','E5','F11'))
    firsts=r.choice((5660,5736,5800,5860,5910));wolf=r.choice(range(8890,9350,18))
    lockpref=r.choice(('gun','gun','any','any'));inc=r.choice((True,False))
    bought={};removed=False;off=False;used=Counter();last={};thirdput=False
    def add(a):fixed.append(a);b.actions[a['frame']].append(a)
    def tick():
        nonlocal removed,off,thirdput
        base();f=b.frame
        if f%3:return
        sp=b.enemies.get(sponsor)
        if not removed and L in b.operators and sp and not sp.alive and f>=cut+rut:
            add(out(f,L));removed=True
        if shed and not off and f>=shed and S in b.operators:
            add(out(f,S));off=True
        if removed and L not in bought:spots[L]=(max(lwhen,b.ready_at[L]),lt,'l')
        for u,(at,t,dr) in sorted(spots.items(),key=lambda z:z[1][0]):
            if u in bought or u in b.operators or f<max(at,b.ready_at[u]) or u==J and not b.inventory.get(J):continue
            if tuple(pos(t).values()) in b.occupied():continue
            cost=40 if u==J else int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
            if cost<=b.dp:add(put(f,u,t,dr));bought[u]=f;break
        if off and not thirdput and f>=b.ready_at[S] and S not in b.operators and tuple(pos(third).values()) not in b.occupied() and b.dp>=44:
            add(put(f,S,third,'l'));thirdput=True
        for u,a in tuple(b.operators.items()):
            if u not in b.cards or f-last.get(u,-999)<150 or not ready(a,f):continue
            if u==L and u not in bought:continue
            if u==S:target=firsts if used[S]==0 else ssecond
            elif u==W:target=timing[W] if used[W]==0 else wolf
            elif u==M:
                if f<6400:continue
                target=timing[M]
            elif u==B:target=(bfirst or timing[B]) if used[B]==0 else later
            else:target=timing.get(u,100000)
            if f<target:continue
            if u==L and lockpref=='gun' and f<8990:
                if not (arr:=b.targets(a,a.handler.base_cells)) or arr[0].id!=north:continue
            add(cast(f,u));used[u]+=1;last[u]=f
            if u==B and buff:add(cast(f+buff,u))
    b.hostile.coroutines=tick;d=b.run();dead={e['target'] for e in d['events'] if e['kind']=='enemy_killed'}
    hp=lambda k:0 if k in dead else round(b.enemies[k].hp/2**32) if k in b.enemies else 96000
    a2=[f'w0-f12-a{x}-n0' for x in (0,1)]
    v=dict(i=i,k=d['kills'],f=d['through_frame'],stop=d['stop'],root=root,released=removed,l=bought.get(L),place=lt,ls=used[L],st=st,
           north=north in dead,hg=hp(north),a2=sum(k in dead for k in a2),h2=sum(hp(k) for k in a2),
           hp=round(sum(e.hp for e in b.live.values())/2**32),j=bought.get(J),third=thirdput)
    return v,plan(dict(q,actions=[a for a in q['actions'] if a['frame']<cut]),add=fixed)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={}
    with ProcessPoolExecutor(w) as pool,(here/f'north-lock-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(trial,[(i,r.choice(roots),r.randrange(2**31)) for i in range(n)],chunksize=4):
            print(json.dumps(v),file=log);key=v['root'],v['st'],v['place'],v['north'],v['a2'],bool(v['l'])
            ranks=((v['k'],v['f']),(-v['hg'],v['k']),(-v['hp'] if v['f']>8800 else -9999999,v['f']),(v['f'],v['k']))
            if any(s>best.get((key,j),()) for j,s in enumerate(ranks)):
                (here/f'north-lock-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,s in enumerate(ranks):best[key,j]=max(best.get((key,j),()),s)
