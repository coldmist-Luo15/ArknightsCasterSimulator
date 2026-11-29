"""Target the mid A1 in the E9 Mostima branch before it hits the east platforms."""
from rolling import *
cache={}
wing='w0-f9-a7-n0'


def test(job):
    i,name,seed=job;r=random.Random(seed)
    if name not in cache:
        q=load(name);q=dict(q,actions=[a for a in q['actions'] if a['frame']<6050])
        cache[name]=q,Checkpoint(q,6050)
    q,cp=cache[name];b=cp.node(q['actions']);old=b.hostile.coroutines
    # B must detonate along the C5 -> C7 route or T must intercept along D9 -> E9.
    bsite=r.choices(('F7','D9','E9','C6','E5','F5'),weights=(10,7,1,4,1,1))[0]
    tsite=r.choice([t for t in ('D9','F7','C6','D9') if t!=bsite])
    esite=r.choice(('D9','D9','F7','C6','E9','F5','F11'))
    tf=r.choice((6063,6085,6150,6220,6252,6345,6730,7220,7770))
    bf=r.choice((6425,6480,6620,6790,6920,6992,7075,7190))
    ef=r.choice(range(7490,8610,17))
    sites={T:(tf,tsite,r.choice('lluld')),B:(bf,bsite,r.choice('ldddl' if bsite=='F7' else 'llurr')),E:(ef,esite,r.choice('llur'))}
    wolf=r.choice(range(6130,6910,15));msecond=r.choice(range(7770,8670,17))
    btime=r.choice(range(6680,7440,11));stop=r.choice((0,0,0,85,165,245,332,385))
    tfire=r.choice(range(6550,7580,13));sfire=r.choice(range(7750,8160,15));ewait=r.choice((0,0,0,35,80,130))
    sacrifice=r.choice((False,True,True));retain_b=r.choice((True,True,False))
    fixed=[];bought={};used=Counter();seen={};last={};sold=set()
    def add(a):fixed.append(a);b.actions[a['frame']].append(a)
    def tick():
        old();f=b.frame
        if f%3:return
        for u,(at,t,dr) in sorted(sites.items(),key=lambda p:p[1][0]):
            if u in bought or u in b.operators or f<max(at,b.ready_at[u]):continue
            dest=tuple(pos(t).values())
            occ=next((a for a in b.operators.values() if (a.row,a.col)==dest),None)
            if occ and (u!=E or not sacrifice or occ.uid not in (B,T,S) or occ.uid==B and retain_b):continue
            price=int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
            if b.dp+(occ.paid//2 if occ else 0)<price:continue
            if occ:add(out(f,occ.uid));sold.add(occ.uid)
            add(put(f,u,t,dr));bought[u]=f;break
        if f>=9130:
            for u in (L,B,T,S,E):
                if u in b.operators or u in sold or f<b.ready_at[u] or b.dp<int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u]))):continue
                t=next((t for t in ('F7','E9','D9','F5','C6','E5','F11') if tuple(pos(t).values()) not in b.occupied()),None)
                if t:add(put(f,u,t,'l'));sold.add(u);break
        for u,a in tuple(b.operators.items()):
            if u not in b.cards or f-last.get(u,-999)<150 or not ready(a,f):continue
            at={M:msecond,W:wolf if not used[W] else wolf+2100,S:sfire,T:tfire,
                B:btime if not used[B] else max(btime+600,7900),L:0,E:0}[u]
            if f<at:continue
            seen.setdefault(u,f)
            if u==E and f-seen[u]<ewait:continue
            add(cast(f,u));last[u]=f;used[u]+=1;seen.pop(u,None)
            if u==B and stop:add(cast(f+stop,B))
    b.hostile.coroutines=tick;d=b.run();es=d['events'];dead={e['target'] for e in es if e['kind']=='enemy_killed'}
    def loss(u):
        return next((e['frame'] for e in es if e['frame']>=6050 and e['kind']=='operator_defeated' and e['operator_id']==u),d['through_frame'])
    rec=dict(i=i,root=name,k=d['kills'],f=d['through_frame'],stop=d['stop'],keykill=wing in dead,winghp=round(b.enemies[wing].hp/2**32),
             most=loss(M),device=loss(J),wolf=loss(W),a2=sum(x.startswith('w0-f12-') for x in dead),
             guns=sum(k in dead for k in ('w0-f9-a1-n0','w0-f11-a6-n0','w0-f11-a7-n0')),
             hp=round(sum(e.hp for e in b.live.values())/2**32),bs=bsite,ts=tsite,es=esite)
    return rec,plan(q,add=fixed)


if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={}
    with ProcessPoolExecutor(w) as pool,(here/f'eastsecond-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as file:
        for rec,q in pool.map(test,[(i,r.choice(roots),r.randrange(2**31)) for i in range(n)],chunksize=4):
            sig=rec['root'],rec['k'],rec['keykill'],rec['guns'],rec['a2'],rec['bs']
            score=(rec['f'],rec['most']+rec['device'],-rec['winghp'],-rec['hp'])
            if score>best.get(sig,()) or rec['stop']=='stage_victory_projected':
                best[sig]=score;(here/f'eastsecond-{tag}-{rec["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
            print(json.dumps(rec),file=file)
