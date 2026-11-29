"""Keep all damage before Logos' last deployment fixed, and choose where his full lock can land."""
from rolling import *
from pinned_inputs import warm
cache={}
def trial(job):
    i,name,sd=job;r=random.Random(sd)
    if name not in cache:
        q=load(name);cut=max(9020,min(a['frame'] for a in q['actions'] if a['frame']>8800 and a['operator_id']==L and 'row' in a)-2)
        cache[name]=q,Checkpoint(q,cut),cut
    q,cp,cut=cache[name];v=deepcopy(q);mode=r.choice(('prox','prox','late','late','move','hold'))
    time0=next(a['frame'] for a in q['actions'] if a['operator_id']==L and 'row' in a and a['frame']>=cut)
    land= time0+r.choice((0,0,0,2,5,15,32,59,100)) if mode in ('prox','hold') else r.randrange(max(cut,9150),10950 if mode=='late' else 9800,6)
    tile=r.choices(tiles,weights=(3,3,7,5,7,6,3))[0] if mode!='hold' else 'E5'
    face0=r.choice('lrud');delay=r.choice((0,0,0,6,18,35,70,138,210,350))
    off=r.choices((0,30,65,110,175,260,370,520,770),weights=(15,2,2,2,1,1,1,1,1))[0]
    prior=r.choice((False,False,False,True));alts=r.sample(list(tiles),len(tiles))
    sell=r.choice((None,None,None,'hold',max(cut+1,9160),9270,9350,9460,9580))
    static=[]
    for a in v['actions']:
        if a['frame']>=cut:
            if a['operator_id']==L:continue
            if a['operator_id']==T and a.get('kind')=='withdraw' and sell is not None:
                if sell=='hold':continue
                a['frame']=sell
        static.append(a)
    v['actions']=sorted(static,key=lambda a:a['frame']);b=cp.node(v['actions']);clock=b.hostile.coroutines;fixed=[];at=None;cast0=None;seen=None
    def add(a):fixed.append(a);b.actions[a['frame']].append(a)
    def tick():
        nonlocal at,cast0,seen
        clock();f=b.frame
        if (f-land)%3 or f<land:return
        if at is None and L not in b.operators and f>=b.ready_at[L]:
            used=b.occupied();ct=tile
            if tuple(pos(ct).values()) in used:
                if not prior or f<land+100:return
                ct=next((s for s in alts if tuple(pos(s).values()) not in used),None)
            if ct and b.dp>=int(b.cards[L]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[L]))):
                add(put(f,L,ct,face0));at=f
        a=b.operators.get(L)
        if a and cast0 is None and ready(a,f):
            if seen is None:seen=f
            if f-seen>=delay:
                add(cast(f,L));cast0=f
                if off:add(out(f+off,L))
    b.hostile.coroutines=tick;d=b.run();ev=d['events'];dead={e['target'] for e in ev if e['kind']=='enemy_killed'}
    leak=next(((e['target'],round(e['hp'])) for e in ev if e['kind']=='enemy_escaped'),('',0))
    rec=dict(i=i,root=name,k=d['kills'],f=d['through_frame'],stop=d['stop'],hp=round(sum(e.hp for e in b.live.values())/2**32)+leak[1],
             loss=leak,gun=sum(f'w0-f11-a{n}-n0' in dead for n in (6,7)),air=sum(k.startswith('w0-f12-') for k in dead),
             gr=sum(f'w0-f13-a{n}-n0' in dead for n in range(5)),at=at,cast=cast0,t=tile,mode=mode,delay=delay)
    return rec,plan(v,add=fixed)

if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={}
    jobs=[(i,r.choice(roots),r.getrandbits(32)) for i in range(n)]
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'late-logos-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(trial,jobs,chunksize=5):
            print(json.dumps(v),file=log);key=v['root'],v['k'],v['gun'],v['gr'],v['air'],bool(v['cast'])
            rank=((v['f'],-v['hp']),(-v['hp'],v['f']))
            if any(x>best.get((key,j),()) for j,x in enumerate(rank)):
                (here/f'late-logos-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,x in enumerate(rank):best[key,j]=max(x,best.get((key,j),()))
