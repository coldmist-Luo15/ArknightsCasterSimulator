"""Withdraw the zero-hit first Volcano early, then pay for a middle and an exit deployment."""
from rolling import *
from pinned_inputs import warm
cache=OrderedDict()
def play(job):
    i,name,out1,lr,sd=job;r=random.Random(sd);key=name,out1,lr
    if key not in cache:
        q=load(name)
        q['actions']=[a for a in q['actions'] if not(a['operator_id']==E and 3080<a['frame']<5400 or a['operator_id']==L and a.get('kind')=='withdraw' and a['frame']<5500)]
        q=plan(q,add=[out(out1,E)]+([out(lr,L)] if lr else []))
        if len(cache)>=12:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,6160)
    q,cp=cache[key];v=deepcopy(q);static=[]
    for a in v['actions']:
        u,k,f=a['operator_id'],a.get('kind','put'),a['frame']
        if f>=6160:
            if u in (E,T,L):continue
            if u in (W,M) and k=='withdraw':continue
        static.append(a)
    v['actions']=static;b=cp.node(static);old=b.hostile.coroutines;ops=[];deployed=Counter();already={};last={};saw={};second_out=False
    pref=r.sample(list(tiles),len(tiles))
    middle=r.choices(('D9','C6','F7','E5','E9'),weights=(5,8,3,1,2))[0]
    final=r.choices(('D9','E9','F7','E5','C6','F11','F5'),weights=(7,7,6,4,2,2,2))[0]
    tsite='D9' if middle!='D9' else r.choice(('C6','E9','F7'))
    early_e=out1+r.choice((3350,3400,3460,3550,3600,3700))
    order=r.choices(((E,T,L),(T,E,L),(E,L,T)),weights=(9,3,2))[0];leave_after=r.choice((25,75,135,195,260,325,410,455))
    at={T:r.choice((6750,6870,7020,7110,7230)),L:r.choice((7910,8130,8290,8510,8790,9030,9120)),E:early_e}
    locL=r.choice(('E5','F7','C6','D9'));dL=r.choice('lldur');dt=r.choice('llurd')
    ewait=r.choice((0,0,0,15,45,95));lastdelay=r.choice((0,0,0,15,45,75));retT=r.choice((0,0,8870,9080,9190,9410,9600))
    def add(a):ops.append(a);b.actions[a['frame']].append(a)
    def tick():
        nonlocal second_out
        old();f=b.frame
        if f%3:return
        for u in order:
            count=deployed[u]
            if u in b.operators or f<at[u] or f<b.ready_at[u] or count>=(2 if u==E else 1):continue
            if count and u==E and not second_out:continue
            cost=int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
            if b.dp<cost:continue
            proposed=(middle if count==0 else final) if u==E else tsite if u==T else locL
            tile=next((s for s in (proposed,*pref) if tuple(pos(s).values()) not in b.occupied()),None)
            if tile:
                add(put(f,u,tile,dt if u==T else dL if u==L else 'l'));deployed[u]+=1;already[u]=f
                saw.pop(u,None);break
        for u,a in tuple(b.operators.items()):
            if u not in b.cards:continue
            if u==E and deployed[E]==1 and not second_out and last.get(E,0)>already.get(E,99999) and f>=last[E]+leave_after:
                add(out(f,E));second_out=True;continue
            if u==T and retT and f==retT+(3-retT%3)%3:
                add(out(f,T));continue
            if u not in (L,T,E) and f<9800:continue
            if f-last.get(u,-999)<120 or not ready(a,f):saw.pop(u,None);continue
            saw.setdefault(u,f)
            if u==E and f-saw[u]<(ewait if deployed[E]==1 else lastdelay):continue
            if u==T and f<7500:continue
            add(cast(f,u));last[u]=f
        if E not in b.operators and deployed[E]==1 and b.ready_at[E]>f+50:second_out=True
    b.hostile.coroutines=tick;d=b.run();es=d['events'];dead={e['target'] for e in es if e['kind']=='enemy_killed'}
    loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),('',0))
    rec=dict(i=i,root=name,k=d['kills'],f=d['through_frame'],stop=d['stop'],h=round(sum(x.hp for x in b.live.values())/2**32)+loss[1],loss=loss,
             gun=sum(f'w0-f11-a{n}-n0' in dead for n in (6,7)),air=sum(k.startswith('w0-f12-') for k in dead),
             ed=[e['frame'] for e in es if e.get('operator_id')==E and e['kind']=='deploy'],
             skills=[e['frame'] for e in es if e.get('operator_id')==E and e['kind']=='skill_pressed'])
    return rec,plan(v,add=ops)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={}
    jobs=[(i,r.choice(roots),r.choice((3058,3075,3120,3200,3320,3450)),r.choice((0,4199,4230,5429)),r.getrandbits(30)) for i in range(n)]
    jobs.sort(key=lambda j:(j[1],j[2],j[3]))
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'three-volcano-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(play,jobs,chunksize=3):
            print(json.dumps(v),file=log);key=v['root'],v['k'],len(v['ed']),len(v['skills']),v['gun'],v['air']
            ranks=((v['f'],-v['h']),(-v['h'],v['f']))
            if any(x>best.get((key,j),()) for j,x in enumerate(ranks)):
                (here/f'three-volcano-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,x in enumerate(ranks):best[key,j]=max(x,best.get((key,j),()))
