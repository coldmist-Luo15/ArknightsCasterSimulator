"""Turn the platform vacated by the first artillery hit into a Volcano firing position."""
from rolling import *
from pinned_inputs import warm
cache={}
def play(job):
    i,root,sd=job;r=random.Random(sd)
    if root not in cache:
        q=load(root);cache[root]=q,Checkpoint(q,3003)
    q,cp=cache[root];v=deepcopy(q)
    esite=r.choices(('F7','E5','F5','E9','F11','D9'),weights=(12,3,2,4,3,2))[0]
    wsite=r.choices([t for t in ('F11','E9','D9','E5','C6') if t!=esite],weights=None)[0] if r.random()<.25 or esite=='F11' else 'F11'
    msite=r.choice([t for t in ('C6','C6','C6','F5','E5','D9','E9') if t not in (wsite,esite)])
    spots={M:msite,W:wsite,E:esite};directions={M:r.choice('lllurr'),W:r.choice('llldru'),E:r.choice('rlud')}
    order=r.choices(((W,E,M),(E,W,M),(M,W,E),(W,M,E),(E,M,W)),weights=(5,6,1,3,2))[0]
    starts={order[j]:r.randrange(3003,3100,6)+r.choice((0,20,65,130))*j for j in range(3)}
    lags={W:r.choice((0,0,0,3,9,24,44)),E:r.choice((0,0,10,35,65,125)),M:r.choice((0,65,200,380,550))}
    off=r.choice(('impact','impact','stay','late',3850,4080,4370,4620));backup=r.choice(('E5','E5','F7','E9','C6','F5','D9'))
    original=[]
    for a in v['actions']:
        u,f,k=a['operator_id'],a['frame'],a.get('kind','put')
        if 3003<=f<=5310 and u in (E,W,M):continue
        if f>=3003 and u==J:continue
        original.append(a)
    v['actions']=original;b=cp.node(original);clock=b.hostile.coroutines;fixed=[];bought={};last={};seen={};ret=False
    def add(a):fixed.append(a);b.actions[a['frame']].append(a)
    def tick():
        nonlocal ret
        clock();f=b.frame
        if f%3:return
        if f<3950:
            for u in order:
                if u in bought or u in b.operators:continue
                if f<starts[u] or b.dp<b.cards[u]['panel_attributes']['cost']:break
                t=spots[u]
                if tuple(pos(t).values()) in b.occupied():continue
                add(put(f,u,t,directions[u]));bought[u]=f;break
        if f>3980 and b.inventory.get(J) and J not in bought and b.dp>=40:
            dest=next((t for t in (backup,'E5','F7','C6','F5','E9','D9','F11') if tuple(pos(t).values()) not in b.occupied()),None)
            if dest:add(put(f,J,dest,'l'));bought[J]=f
        if E in b.operators and f<5300 and not ret:
            a=b.operators[E]
            hit=any(1<=h-f<=5 and (a.row-c[0])**2+(a.col-c[1])**2<=(pr['splash']+.05)**2 for h,_,c,_,pr in b.hostile.shells)
            if (off=='impact' and hit or off=='late' and f>4200 and last.get(E,99999)+435<=f or isinstance(off,int) and f>=off):
                add(out(f,E));ret=True
        for u in (W,E,M):
            a=b.operators.get(u)
            if not a or f-last.get(u,-999)<150 or not ready(a,f):seen.pop(u,None);continue
            seen.setdefault(u,f)
            if f-seen[u]<lags[u]:continue
            if f>6000 and any(x['operator_id']==u and x.get('kind')=='skill' and f<=x['frame']<f+500 for x in original):continue
            add(cast(f,u));last[u]=f
    b.hostile.coroutines=tick;d=b.run();ev=d['events'];dead={e['target']:e['frame'] for e in ev if e['kind']=='enemy_killed'};sp='w0-f4-a0-n0';gun='w0-f0-a9-n0'
    loss=next(((e['target'],round(e['hp'])) for e in ev if e['kind']=='enemy_escaped'),('',0))
    v0=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],drop=dead.get(sp),gun=dead.get(gun),sh=0 if sp in dead else round(b.enemies[sp].hp/2**32),
            six=sum(k.startswith(('w0-f5-','w0-f6-')) for k in dead),h=round(sum(e.hp for e in b.live.values())/2**32)+loss[1],loss=loss,j=bought.get(J),w=next((e['frame'] for e in ev if e['kind']=='release_cruise_wolves'),None))
    return v0,plan(v,add=fixed)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);jobs=[(i,r.choice(roots),r.getrandbits(30)) for i in range(n)];best={}
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'fallback-sponsor-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(play,jobs,chunksize=4):
            print(json.dumps(v),file=log);key=v['root'],bool(v['gun']),bool(v['drop']),v['six']
            scores=((v['k'],v['f']),(-v['sh'],v['k']),(v['f'],-v['h']))
            if any(x>best.get((key,j),()) for j,x in enumerate(scores)):
                (here/f'fallback-sponsor-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,x in enumerate(scores):best[key,j]=max(x,best.get((key,j),()))
