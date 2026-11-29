"""Fit a second Mantra S3 and its palsy grants before the D9/E9 artillery impact."""
from rolling import *
from pinned_inputs import warm
import os
divert=os.environ.get('ARK_SEVEN_DIVERT_CANNON')=='1'
cache={}
def run_one(job):
    i,root,one,two,withdraw,ld,wl,rngseed=job;r=random.Random(rngseed)
    if root not in cache:
        q=load(root);cache[root]=q,Checkpoint(q,6980 if divert else 7180)
    q,cp=cache[root];v=deepcopy(q);acts=[]
    swap=divert and r.random()<.43
    lt=r.choices(('C6','E5','D9','F7','F5'),weights=(10,4,3,2,1))[0]
    lf=r.choices((r.randrange(9061,9290,5),r.randrange(9280,9490,3),r.randrange(9480,9590,3)),weights=(3,6,2))[0]
    lface=r.choice('rrlud');leave_l=r.choice((False,False,True))
    for a in v['actions']:
        u,f,k=a['operator_id'],a['frame'],a.get('kind','put')
        if divert and u==L and f>8900:continue
        if swap and k=='put' and ((u==T and f>6900) or (u==E and f>8000)):
            a.update(pos('C6' if u==T else 'D9'))
            if u==T:a['direction']=face[r.choice('lllurdd')]
        if u==T and f>=7180 and k in ('skill','withdraw'):continue
        if u==L and k in ('skill','withdraw') and f>9000:a['frame']+=ld
        if u==W and k=='skill' and f>8700:a['frame']+=wl
        acts.append(a)
    v['actions']=sorted(acts,key=lambda a:a['frame']);b=cp.node(v['actions']);clock=b.hostile.coroutines;added=[];times=[];seen=None;reached=None;ret=False;logged=False;pressed=False
    def add(a):added.append(a);b.actions[a['frame']].append(a)
    def tick():
        nonlocal seen,ret,reached,logged,pressed
        clock();f=b.frame;a=b.operators.get(T)
        if divert and f>=lf and f%2==0:
            la=b.operators.get(L)
            if not logged and not la and f>=b.ready_at[L] and b.dp>=int(b.cards[L]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[L]))) and tuple(pos(lt).values()) not in b.occupied():
                add(put(f,L,lt,lface));logged=True
            if la and not pressed and ready(la,f):
                add(cast(f,L));pressed=True
            if la and leave_l and any(2<=hit-f<=5 and (ctr[0]-la.row)**2+(ctr[1]-la.col)**2<.02 for hit,_,ctr,_,_ in b.hostile.shells):add(out(f,L))
        if not a:return
        if f>=8900 and withdraw=='telegraph':
            for hit,src,center,_,profile in b.hostile.shells:
                if 3<=hit-f<=6 and (center[0]-a.row)**2+(center[1]-a.col)**2<.02 and (len(times)>=2 or f>=9450):
                    add(out(f,T));ret=True;return
        if withdraw!='stay' and isinstance(withdraw,int) and reached and f>=reached+withdraw and not ret:
            add(out(f,T));ret=True;return
        if f%2 or times and f-times[-1]<100:return
        if not ready(a,f):seen=None;return
        if seen is None:seen=f
        if not times:
            if f<one:return
        elif len(times)==1:
            if f<seen+two:return
        else:return
        add(cast(f,T));times.append(f)
        if len(times)==2:reached=f
    b.hostile.coroutines=tick;d=b.run();es=d['events'];dead={e['target'] for e in es if e['kind']=='enemy_killed'};leak=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),('',0))
    v0=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],h=round(sum(e.hp for e in b.live.values())/2**32)+leak[1],loss=leak,swap=swap,lt=lt if divert else None,
        uses=times,mid=next((e['frame'] for e in es if e['kind']=='operator_defeated' and e.get('operator_id')==M),None),
        gun=sum(f'w0-f11-a{n}-n0' in dead for n in (6,7)),air=sum(k.startswith('w0-f12-') for k in dead),gr=sum(f'w0-f13-a{n}-n0' in dead for n in range(5)))
    return v0,plan(v,add=added)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={};jobs=[]
    for i in range(n):
        one=r.randrange(7180,7560,4);two=r.choices((0,4,18,36,70,115,185),weights=(7,2,2,2,2,1,1))[0]
        jobs.append((i,r.choice(roots),one,two,r.choices(('stay','telegraph',18,55,95,165,310),weights=(6,5,1,2,1,2,1))[0],
            r.choices((0,-100,-45,-16,-4,4,20,55,97,160),weights=(14,2,2,1,1,1,1,2,2,1))[0],r.choice((0,0,0,0,-32,-10,6,26)),r.getrandbits(30)))
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'mantra-second-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(run_one,jobs,chunksize=4):
            print(json.dumps(v),file=log);key=v['root'],v['k'],len(v['uses']),v['gun'],v['air'],v['gr']
            ranks=((v['f'],-v['h']),(-v['h'],v['f']))
            if any(x>best.get((key,j),()) for j,x in enumerate(ranks)):
                (here/f'mantra-second-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,x in enumerate(ranks):best[key,j]=max(x,best.get((key,j),()))
