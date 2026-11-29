"""Retune the last hits on the sponsor and deploy its newly earned interference device."""
from rolling import *
from pinned_inputs import warm
cache={}
def play(job):
    i,name,sd=job;r=random.Random(sd)
    if name not in cache:
        q=load(name);cache[name]=q,Checkpoint(q,3003)
    q,cp=cache[name];v=deepcopy(q);acts=[];target={};jtime=r.choice((0,0,4350,4640,4880,5100,5360))
    for a in v['actions']:
        f,u,k=a['frame'],a['operator_id'],a.get('kind','put')
        if u==J:continue
        if 3003<=f<4800 and u in (M,E,W):
            if k=='skill':
                lim=125 if u==M else 75 if u==E else 55
                target[u]=f+r.choice((-lim,-lim//2,-14,-5,0,0,2,7,19,lim//2,lim));continue
            if 'row' in a:
                if r.random()<.42:
                    a['frame']+=r.choice((-36,-12,-5,0,4,11,20,40))
                    a['frame']=max(3003,a['frame'])
                if r.random()<(0.42 if u in (M,E) else .15):a['direction']=face[r.choice('lrud')]
            if k=='withdraw' and r.random()<.5:a['frame']+=r.choice((-12,-3,3,12,60,115))
        if k=='put' and u==S and f>5000:a['frame']+=r.choice((-48,-24,0,0,0,18,45))
        acts.append(a)
    v['actions']=sorted(acts,key=lambda a:a['frame']);b=cp.node(v['actions']);old=b.hostile.coroutines;extra=[];used={};last={};token=False;placed=set()
    js=r.choices(('E5','F7','F5','E9','D9','C6'),weights=(12,4,4,3,2,3))[0]
    ps=r.sample(list(tiles),len(tiles))
    def add(a):extra.append(a);b.actions[a['frame']].append(a)
    def tick():
        nonlocal token
        old();f=b.frame
        if f<3003:return
        if f<4800:
            for u in (W,M,E):
                if u in used or f<target.get(u,0):continue
                a=b.operators.get(u)
                if a and ready(a,f):
                    add(cast(f,u));used[u]=f;last[u]=f
        if f%4:return
        if not token and f>=jtime and b.inventory.get(J) and b.dp>=40:
            site=next((s for s in (js,'E5','F7','F5','D9','C6','E9','F11') if tuple(pos(s).values()) not in b.occupied()),None)
            if site:add(put(f,J,site,'l'));token=True
        if f>=4770:
            for u,a in tuple(b.operators.items()):
                if u not in b.cards or f-last.get(u,-999)<120 or not ready(a,f):continue
                if any(x['operator_id']==u and x.get('kind')=='skill' and f<=x['frame']<f+190 for x in v['actions']):continue
                add(cast(f,u));last[u]=f
        if token and f>=5920:
            for u in (T,B,L,E,S,M,W):
                if u in b.operators or u in placed or f<b.ready_at[u]:continue
                if b.dp<int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u]))):continue
                tile=next((t for t in ps if tuple(pos(t).values()) not in b.occupied()),None)
                if tile:add(put(f,u,tile,'l'));placed.add(u);break
    b.hostile.coroutines=tick;d=b.run();es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'};sp='w0-f4-a0-n0'
    leak=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),('',0))
    a=dict(i=i,root=name,k=d['kills'],f=d['through_frame'],stop=d['stop'],h=round(sum(e.hp for e in b.live.values())/2**32)+leak[1],loss=leak,
           drop=dead.get(sp),sh=0 if sp in dead else round(b.enemies[sp].hp/2**32),six=sum(k.startswith(('w0-f5-','w0-f6-')) for k in dead),token=token)
    return a,plan(v,add=extra)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);jobs=[(i,r.choice(roots),r.getrandbits(30)) for i in range(n)];best={}
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'sponsor-finish-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(play,jobs,chunksize=4):
            print(json.dumps(v),file=log);key=v['root'],bool(v['drop']),v['six'],v['token']
            ranks=((v['k'],v['f']),(-v['sh'],v['k']),(-v['h'],v['f']))
            if any(x>best.get((key,j),()) for j,x in enumerate(ranks)):
                (here/f'sponsor-finish-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,x in enumerate(ranks):best[key,j]=max(x,best.get((key,j),()))
