"""Test spending the earlier Logos deployment in place of the second Volcano or Mantra, retaining that card for the exit."""
from rolling import *
from pinned_inputs import warm

memo={}
def run_trial(job):
    i,root,ret,swap,front,late,tile,direction,choice,sd=job
    rng=random.Random(sd)
    key=root,ret
    if key not in memo:
        q=load(root)
        if ret:q=plan(q,add=[out(ret,L)])
        memo[key]=q,Checkpoint(q,6380)
    q,cp=memo[key]
    if not cp.playable:return None,None
    replacement=(E,T,B)[swap]
    fixed=[a for a in q['actions'] if a['frame']<6380 or a['operator_id'] not in (replacement,L)]
    v=dict(q,actions=fixed)
    b=cp.node(fixed);old=b.hostile.coroutines;paid={};last={};added=[];withdrawn=set();pref=choice
    lag=rng.choice((0,0,0,12,35,75,110,175));lag2=rng.choice((0,0,0,20,55,90,145))
    locdelay=rng.choice((0,100,300,1800)); allowed=rng.random()<.37; pl=[L,replacement]
    if front>late:pl.reverse()
    at={L:front,replacement:late};seen={}; first=0; bx=rng.choice((0,0,0,150,280))
    def add(a):added.append(a);b.actions[a['frame']].append(a)
    def clock():
        old();f=b.frame
        if f%3:return
        for u in pl:
            if u in paid or u in b.operators or f<max(at[u],b.ready_at[u]):continue
            sites=([tile]+[x for x in pref if x!=tile]) if u==L else list(pref)
            price=int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
            site=None;who=None
            for t in (sites if f-at[u]>=locdelay else sites[:1]):
                xy=tuple(pos(t).values())
                a=next((a for a in b.operators.values() if (a.row,a.col)==xy),None)
                if not a:site=t;break
                if allowed and f>9000 and f-at[u]>60 and a.uid in (B,T,S) and not getattr(a.handler,'active',False):
                    who=a;site=t;break
            if site and b.dp+(min(who.paid//2,int(who.card['panel_attributes']['cost'])) if who else 0)>=price:
                if who:add(out(f,who.uid));withdrawn.add(who.uid)
                add(put(f,u,site,direction if u==L else ('u' if site=='C6' else 'l') if rng.random()<.6 else rng.choice('ldru')));paid[u]=f;break
        for u,a in tuple(b.operators.items()):
            if u not in b.cards or (u not in pl and f<9620) or f-last.get(u,-999)<90:continue
            if not ready(a,f):
                seen.pop(u,None);continue
            seen.setdefault(u,f)
            if f-seen[u]<(lag if u==L else lag2 if u==replacement else 0):continue
            add(cast(f,u));last[u]=f
            if u==B and bx and u not in withdrawn and f<8500:
                add(cast(f+bx,u));withdrawn.add(B)
        if f<10100:return
        for u in (S,M,E,T,B,W,L):
            if u in b.operators or u in paid or f<b.ready_at[u]:continue
            cost=int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
            if b.dp<cost:continue
            free=next((t for t in pref if tuple(pos(t).values()) not in b.occupied()),None)
            if free:add(put(f,u,free,'l'));paid[u]=f;break
    b.hostile.coroutines=clock;d=b.run();ev=d['events']
    leak=next(((e['target'],round(e['hp'])) for e in ev if e['kind']=='enemy_escaped'),('',0))
    dead={e['target'] for e in ev if e['kind']=='enemy_killed'}
    short=lambda u:u.split('_')[-1]
    rec=dict(i=i,root=root,ret=ret,swap=short(replacement),k=d['kills'],f=d['through_frame'],stop=d['stop'],leak=leak,
        h=round(sum(e.hp for e in b.live.values())/2**32)+leak[1],a2=sum(k.startswith('w0-f12-') for k in dead),p={short(k):f for k,f in paid.items()},
        ls=last.get(L),rs=last.get(replacement),lgen=tile,remaining=len(b.operators))
    return rec,plan(v,add=added)

if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);jobs=[];best={}
    for i in range(n):
        # Earlier withdrawals free the next card before the A1 reaches C6.
        ret=r.choice((4174,4210,4400,4610,4780,4920,5000,5080,5150,5250,0))
        swap=r.choices((0,1,2),weights=(6,3,2))[0]
        late=r.choice(range(8370,10250,13)) if swap!=2 else r.choice(range(7580,9620,19))
        front=r.randrange(7200,9290,17)
        tile=r.choice(('C6','F7','D9','E9','E5','F5','F7','D9','C6'))
        jobs.append((i,r.choice(roots),ret,swap,front,late,tile,r.choice('lludr'),r.sample(list(tiles),len(tiles)),r.randrange(2**30)))
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'reserve-card-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as outlog:
        for rec,q in pool.map(run_trial,jobs,chunksize=4):
            if rec is None:continue
            print(json.dumps(rec),file=outlog);key=rec['root'],rec['swap'],rec['a2'],rec['k'],bool(rec['ls']),bool(rec['rs'])
            ranks=((rec['f'],-rec['h']),(-rec['h'],rec['f']),(rec['remaining'],rec['f']))
            if any(val>best.get((key,j),()) for j,val in enumerate(ranks)):
                (here/f'reserve-card-{tag}-{rec["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,val in enumerate(ranks):best[key,j]=max(val,best.get((key,j),()))
