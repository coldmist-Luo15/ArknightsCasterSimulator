"""Free Pramanix after the first swordsmen so she can return for the first A1 strafe."""
from rolling import *
cache={}


def test(job):
    i,root,seed=job;r=random.Random(seed)
    if root not in cache:
        q=load(root);q=dict(q,actions=[a for a in q['actions'] if a['frame']<1070])
        cache[root]=q,Checkpoint(q,1070)
    q,cp=cache[root];b=cp.node(q['actions'],end=6550)
    ret=r.choice(range(1080,1441,12));bt=r.choice(('F5','F5','F5','E5','C6'))
    tt=r.choice([t for t in ('E5','E5','E5','F5','C6') if t!=bt])
    wp='F11';mt=r.choice(('E9','E9','E9','D9'));ep=r.choice([t for t in ('D9','E9','F7','F5','C6') if t!=mt])
    order=r.choices(((B,T,W),(T,B,W),(W,B,T),(T,W,B),(B,W,T)),weights=(6,5,1,2,2))[0]
    positions={L:('F7','r'),B:(bt,r.choices('rdlu',weights=(9,2,2,1))[0]),T:(tt,r.choices('ldur',weights=(8,2,2,2))[0]),
               W:(wp,'l'),M:(mt,'l'),E:(ep,r.choice('lllud'))}
    starts={u:a for u,a in zip(order,[r.choice((1120,1210,1290,1390,1500)),r.choice((1450,1530,1650,1780)),r.choice((1790,1940,2040,2160,2320))])}
    starts.update({E:r.choice((2980,3030,3060,3130,3180)),M:r.choice((3030,3060,3110,3175))})
    bpress=r.choice(range(1620,2110,10))
    bnext=r.choice(range(2160,2411,10))
    tpress=r.choice(range(1650,2291,15))
    wpress=r.choice(range(2600,3780,32))
    first={T:tpress,B:bpress,W:wpress,E:r.choice(range(3280,3620,12)),M:r.choice(range(4220,4850,23)),
           L:r.choice((1238,1238,1250,1310,1400))}
    future={T:r.choice((2650,2920,3400)),L:r.choice(range(2600,2860,13)),B:bnext,W:r.choice(range(5050,6480,41)),M:8000,E:9000}
    ret_t=r.choice(range(2340,2770,24));ret_l=r.choice(range(2980,3140,11));ret_b=r.choice(range(2980,3170,11))
    manual_b=r.choice((0,0,0,60,90,140,200,300,347));ret_e=r.choice((365,415,442,456,515,600))
    sp=ret+3675+r.choice((0,0,2,20,45,90));stile=r.choice(('F5','F5','E5','F7','D9'))
    jtile=r.choice([t for t in ('F5','F7','E5','E5','C6','D9','E9') if t!=stile])
    second_s=r.choice((172,188,205,236,299,360,440));jtime=r.choice(range(4520,5350,17))
    bought={};casts=Counter();last={};sold=set();extra=[];old=b.hostile.coroutines;exit_times={S:ret,T:ret_t,B:ret_b,L:ret_l}
    def add(a):extra.append(a);b.actions[a['frame']].append(a)
    def place(f,u,at,t,d):
        if f<max(at,b.ready_at[u]) or u in bought or u in b.operators or u==J and not b.inventory.get(J):return False
        if tuple(pos(t).values()) in b.occupied():return False
        price=40 if u==J else int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
        if b.dp<price:return False
        add(put(f,u,t,d));bought[u]=f;return True
    def tick():
        old();f=b.frame
        if f%3:return
        for u,at in exit_times.items():
            if f>=at and u in b.operators and u not in sold:
                add(out(f,u));sold.add(u)
        for u in (*order,M,E):
            if place(f,u,starts[u],*positions[u]):break
        else:
            if not place(f,S,sp,stile,'r'):place(f,J,jtime,jtile,'l')
        for u,a in tuple(b.operators.items()):
            if u==S:
                if u not in bought or casts[u] or f<bought[u]+second_s:continue
            elif u not in first or f<(first[u] if not casts[u] else future[u]):continue
            if f-last.get(u,-999)<120 or not ready(a,f):continue
            add(cast(f,u));last[u]=f;casts[u]+=1
            if u==B and manual_b:add(cast(f+manual_b,B))
            if u==E and u not in sold:exit_times[E]=f+ret_e
    b.hostile.coroutines=tick;d=b.run();es=d['events'];dead={e['target'] for e in es if e['kind']=='enemy_killed'}
    front=sum(x.startswith(('w0-f0-','w0-f1-','w0-f2-','w0-f3-')) for x in dead)
    r=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],front=front,drop='w0-f4-a0-n0' in dead,
           firstgun='w0-f0-a9-n0' in dead,sponsor=round(b.enemies['w0-f4-a0-n0'].hp/2**32) if 'w0-f4-a0-n0' in b.enemies else 95000,
           alive=[a.uid for a in b.operators.values()],ret=ret,snow=bought.get(S),most=mt,six=sum(x.startswith(('w0-f5-','w0-f6-')) for x in dead),
           h=round(sum(e.hp for e in b.live.values())/2**32))
    return r,plan(q,add=extra)


if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={}
    with ProcessPoolExecutor(w) as pool,(here/f'earlyguard-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as file:
        for rec,q in pool.map(test,[(i,r.choice(roots),r.randrange(2**31)) for i in range(n)],chunksize=5):
            sig=rec['root'],rec['firstgun'],rec['drop'],rec['front'],rec['six'],tuple(rec['alive'])
            score=rec['f'],rec['k'],-rec['sponsor'],-rec['h']
            if score>best.get(sig,()):
                best[sig]=score;(here/f'earlyguard-{tag}-{rec["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
            print(json.dumps(rec),file=file)
