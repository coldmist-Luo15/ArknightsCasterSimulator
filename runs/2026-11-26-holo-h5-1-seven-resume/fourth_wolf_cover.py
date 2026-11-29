"""Cover the F8074 leak while the early second wolf skill recovers for casts three and four."""
from rolling import *
from pinned_inputs import warm
cache={}
def play(job):
    i,root,seed=job;r=random.Random(seed)
    if root not in cache:
        q=load(root);cache[root]=q,Checkpoint(q,5600)
    q,cp=cache[root];book=[]
    for a in q['actions']:
        u,f,k=a['operator_id'],a['frame'],a.get('kind','put')
        if f>=5600 and u==W and k=='skill':continue
        if f>=7180 and u==B and k=='skill':continue
        if f>=7800 and u in (M,S,E) and k=='skill':continue
        if f>7900 and u==E and k=='put':continue
        if f>7900 and u==E and k=='withdraw':continue
        book.append(a)
    early=r.choice((0,0,1,2))
    if early==0:book.extend([cast(r.randrange(7300,7580,6),B),cast(r.randrange(8420,8790,6),B)])
    elif early==1:
        book.extend([cast(7305,B),cast(r.choice((7390,7430,7461)),B),cast(r.randrange(7570,7920,7),B),cast(r.randrange(8460,8780,6),B)])
    else:book.extend([cast(r.randrange(7110,7390,8),B),cast(r.randrange(7630,7860,8),B),cast(r.randrange(8450,8780,7),B)])
    cover=r.choice((S,S,B,E,E,M))
    aims={S:r.randrange(7760,8090,4) if cover==S else r.randrange(8320,9080,9),
          M:r.randrange(7880,8180,4) if cover==M else r.randrange(8530,9320,7),
          E:r.randrange(7820,8050,6) if cover==E else r.randrange(8270,8630,7)}
    ecast=r.choice((0,0,0,25,60,110,210))
    wtwo=r.choices((5640,5763,5820,5890,5990,6090,6230),weights=(5,8,2,2,1,1,1))[0]
    whold=r.choices((0,3,12,30,60,120,180),weights=(8,2,2,2,1,1,1))[0]
    v=dict(q,actions=sorted(book,key=lambda a:a['frame']))
    b=cp.node(v['actions']);old=b.hostile.coroutines;ops=[];done={};wuses=[];wr=None;eborn=None;esince=None
    def add(a):ops.append(a);b.actions[a['frame']].append(a)
    def tick():
        nonlocal wr,eborn,esince
        old();f=b.frame
        if f%3:return
        a=b.operators.get(W)
        if a and ready(a,f) and (not wuses or f-wuses[-1]>1500):
            if wr is None:wr=f
            if f>=(wtwo if not wuses else wr+(whold if len(wuses)==1 else 0)):
                add(cast(f,W));wuses.append(f);wr=None
        for u in (S,M):
            a=b.operators.get(u)
            if a and f>=aims[u] and u not in done and ready(a,f):
                add(cast(f,u));done[u]=f
        if f>=aims[E] and eborn is None and E not in b.operators and f>=b.ready_at[E] and b.dp>=int(b.cards[E]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[E]))) and tuple(pos('C6').values()) not in b.occupied():
            add(put(f,E,'C6','l'));eborn=f
        a=b.operators.get(E)
        if a and eborn and E not in done and ready(a,f):
            if esince is None:esince=f
            if f>=esince+ecast:add(cast(f,E));done[E]=f
    b.hostile.coroutines=tick;d=b.run();es=d['events'];dead={e['target'] for e in es if e['kind']=='enemy_killed'}
    leak=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),('',0))
    rec=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],unresolved=d['combat_unresolved'],life=d['remaining_life'],
             h=round(sum(e.hp for e in b.live.values())/2**32)+leak[1],loss=leak,w=wuses,cover=cover,uses=done,land=eborn,
             air=sum(e.startswith('w0-f12-') for e in dead),gun=sum(f'w0-f11-a{n}-n0' in dead for n in (6,7)))
    return rec,plan(v,add=ops)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={}
    jobs=[(i,r.choice(roots),r.getrandbits(30)) for i in range(n)]
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'fourth-cover-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(play,jobs,chunksize=3):
            print(json.dumps(v),file=log);key=v['root'],len(v['w']),v['cover'],v['gun'],v['air']
            ranks=((v['k'],-v['h']),(v['f'],-v['h']),(-v['h'],v['f']))
            if v['stop']=='stage_victory_projected' or any(s>best.get((key,j),()) for j,s in enumerate(ranks)):
                (here/f'fourth-cover-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,s in enumerate(ranks):best[key,j]=max(s,best.get((key,j),()))
