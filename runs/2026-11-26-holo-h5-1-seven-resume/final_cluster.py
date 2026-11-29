"""Save one burst until both remaining artillery drones turn through F10 with the ground casters."""
from rolling import *
from pinned_inputs import warm
mem={}
def play(job):
    i,root,mode,sd=job;r=random.Random(sd)
    if root not in mem:
        q=load(root);mem[root]=q,Checkpoint(q,8300)
    q,cp=mem[root];v=deepcopy(q);target=r.randrange(9470,10900,11)
    locE=r.choice(('D9','E9','F11','F7','E5','F5','C6'));locL=r.choice(('F7','E9','D9','C6','E5','F5','F11'))
    lm=r.choice(('l','d','u','r'));em=r.choice(('u','l','r','d')); mtime=target if mode=='most' else r.choice((8725,8725,8650,8680,8755,8800,8860))
    ltime=target if mode=='logos' else r.choice((9108,9114,9140,9180,9234,9300,9420,9540,9700))
    new=[]
    for a in v['actions']:
        u=a['operator_id'];f=a['frame'];k=a.get('kind','put')
        if f>=8300:
            if u==L or u==E and mode=='eyja':continue
            if u==M and k=='skill':a['frame']=mtime
            if u==W and k=='skill':a['frame']+=r.choice((-16,-9,0,0,4,10,28,50,90,135,225))
            if u==S and k=='skill':a['frame']+=r.choice((-40,-12,0,0,0,17,55))
            if u==B and k=='skill' and f>8450:a['frame']+=r.choice((-42,-16,-4,0,0,3,13,41))
            if u==M and k=='withdraw' and (mode=='most' or r.random()<.72):continue
            if u==W and k=='withdraw' and r.random()<.82:continue
            if k=='withdraw' and u in (B,T) and r.random()<.32:a['frame']+=r.choice((-22,-9,-3,1,4,10,21))
        new.append(a)
    v['actions']=sorted(new,key=lambda a:a['frame']);b=cp.node(v['actions']);old=b.hostile.coroutines;extra=[];placed={};last={};wait={};ls=r.choice((0,0,0,9,25,55,95,140));eWait=r.choice((0,0,0,15,45,85))
    reserve=r.choice((0,0,0,40,115,255));dig=r.choice((0,0,1))
    priorities=r.sample(list(tiles),len(tiles));safe=r.choice((0,0,0,30,120));marked=set()
    def add(a):extra.append(a);b.actions[a['frame']].append(a)
    def tick():
        old();f=b.frame
        if f%3:return
        if mode=='eyja' and f>=target-220:requests=((E,target-220,locE,em),(L,ltime,locL,lm))
        else:requests=((L,ltime,locL,lm),)
        for u,at,preferred,dr in requests:
            if u in b.operators or u in placed or f<max(at,b.ready_at[u]):continue
            cost=int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
            xy=tuple(pos(preferred).values());who=next((a for a in b.operators.values() if (a.row,a.col)==xy),None)
            if who and (not dig or who.uid not in (T,M,B) or f<9980):
                if f-at<reserve:continue
                preferred=next((t for t in priorities if tuple(pos(t).values()) not in b.occupied()),None)
                if not preferred:continue
                who=None
            if b.dp+(min(who.paid//2,int(who.card['panel_attributes']['cost'])) if who else 0)>=cost:
                if who:add(out(f,who.uid))
                add(put(f,u,preferred,dr));placed[u]=f;break
        for u,a in tuple(b.operators.items()):
            if u not in b.cards or f-last.get(u,-999)<100 or not ready(a,f):continue
            if u not in placed and f<9750 or u==M and f<mtime:continue
            if u not in placed and any(x['operator_id']==u and x['frame']>=f and x.get('kind')=='skill' for x in v['actions']):continue
            wait.setdefault(u,f)
            if f-wait[u]<(ls if u==L else eWait if u==E else safe):continue
            add(cast(f,u));last[u]=f
        if f<10300:return
        for u in (B,E,S,L,M,T,W):
            if u in placed or u in b.operators or f<b.ready_at[u] or u==E and mode=='eyja' and f<target-220:continue
            if b.dp<int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u]))):continue
            tile=next((t for t in priorities if tuple(pos(t).values()) not in b.occupied()),None)
            if tile:add(put(f,u,tile,'l'));placed[u]=f;break
    b.hostile.coroutines=tick;d=b.run();ev=d['events'];dead={e['target'] for e in ev if e['kind']=='enemy_killed'};leak=next(((e['target'],round(e['hp'])) for e in ev if e['kind']=='enemy_escaped'),('',0))
    rec=dict(i=i,root=root,mode=mode,k=d['kills'],f=d['through_frame'],stop=d['stop'],h=round(sum(e.hp for e in b.live.values())/2**32)+leak[1],loss=leak,
             guns=sum(f'w0-f11-a{n}-n0' in dead for n in (6,7)),a2=sum(k.startswith('w0-f12-') for k in dead),low=sum(f'w0-f11-a{n}-n0' in dead for n in (8,9,10)),p={u.split('_')[-1]:f for u,f in placed.items() if f>9500})
    return rec,plan(v,add=extra)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={}
    jobs=[(i,r.choice(roots),r.choices(('logos','most','eyja'),weights=(6,4,4))[0],r.randrange(2**30)) for i in range(n)]
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'final-cluster-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(play,jobs,chunksize=4):
            print(json.dumps(v),file=log);key=v['mode'],v['k'],v['guns'],v['a2'],v['low'];ranks=((v['f'],-v['h']),(-v['h'],v['f']))
            if any(val>best.get((key,j),()) for j,val in enumerate(ranks)):
                (here/f'final-cluster-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,val in enumerate(ranks):best[key,j]=max(val,best.get((key,j),()))
