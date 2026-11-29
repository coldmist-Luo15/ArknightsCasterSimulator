"""Move the two long-staying casters together with the platforms their teammates later need."""
from rolling import *
from pinned_inputs import warm
from itertools import permutations,product
cache={}
def play(job):
    i,name,sites,dest,dm,dw,wm=job
    if name not in cache:
        q=load(name);cache[name]=q,Checkpoint(q,3053)
    q,cp=cache[name];v=deepcopy(q);layout=dict(zip(sites,dest));acts=[]
    for a in v['actions']:
        u,f,k=a['operator_id'],a['frame'],a.get('kind','put')
        if f>=3053:
            if 'row' in a:
                old=chr(65+a['row'])+str(a['col']+1)
                if old in layout:a.update(pos(layout[old]))
                if u==M:a['direction']=face[dm]
                if u==W:a['direction']=face[dw]
            if u in (M,W) and k=='withdraw' and f>9000:continue
            if u==T and k=='withdraw' and f>9000 and i%3==1:continue
            if u==E and i%5==2 and k=='skill' and 3100<f<3800:a['frame']=4180
            if u==E and i%5==2 and k=='withdraw' and 3550<f<4200:a['frame']=4600
        acts.append(a)
    acts.sort(key=lambda a:a['frame']);v['actions']=acts;b=cp.node(acts);tick=b.hostile.coroutines;added=[];last={};placed={};present=Counter()
    def add(a):added.append(a);b.actions[a['frame']].append(a)
    def loop():
        tick();f=b.frame
        if f%9 or f<9200:return
        for u in (M,W):
            if u in b.operators:present[u]+=9
        for u,a in tuple(b.operators.items()):
            if u not in b.cards or f-last.get(u,-999)<110 or not ready(a,f):continue
            if any(x['operator_id']==u and x.get('kind')=='skill' and f<=x['frame']<f+400 for x in acts):continue
            if f<9800 and u not in (M,W,L,T):continue
            add(cast(f,u));last[u]=f
        if f<10020:return
        for u in (E,L,B,S,T,W,M):
            if u in placed or u in b.operators or b.ready_at[u]>f:continue
            cost=int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
            if b.dp<cost:continue
            cell=next((t for t in ('D9','E9','F7','C6','F5','F11','E5') if tuple(pos(t).values()) not in b.occupied()),None)
            if cell:add(put(f,u,cell,wm));placed[u]=f;break
    b.hostile.coroutines=loop;d=b.run();ev=d['events'];dead={e['target'] for e in ev if e['kind']=='enemy_killed'}
    loss=next(((e['target'],round(e['hp'])) for e in ev if e['kind']=='enemy_escaped'),('',0))
    rec=dict(i=i,root=name,k=d['kills'],f=d['through_frame'],stop=d['stop'],h=round(sum(e.hp for e in b.live.values())/2**32)+loss[1],
             loss=loss,ms=layout.get('E9','E9'),ws=layout.get('F11','F11'),md=dm,wd=dw,air=sum(k.startswith('w0-f12-') for k in dead),
             low=sum(f'w0-f11-a{n}-n0' in dead for n in (8,9,10)),gun=sum(f'w0-f11-a{n}-n0' in dead for n in (6,7)),
             gr=sum(f'w0-f13-a{n}-n0' in dead for n in range(5)),lifeM=present[M],lifeW=present[W],
             wuse=sum(e['kind']=='skill_pressed' and e.get('operator_id')==W for e in ev),
             muse=sum(e['kind']=='skill_pressed' and e.get('operator_id')==M for e in ev))
    return rec,plan(v,add=added)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);config=[]
    grid=('F11','E9','D9','C6')
    for root,p,dm,dw in product(roots,permutations(grid),'lrud',('l','d')):
        config.append((root,grid,p,dm,dw,'l'))
    for _ in range(n):
        subset=tuple(r.sample(['F5','E5','F11','E9','D9','C6'],r.choice((3,4,5,6))))
        dest=tuple(r.sample(subset,len(subset)))
        if not any(a in ('F11','E9') and a!=b for a,b in zip(subset,dest)):continue
        config.append((r.choice(roots),subset,dest,r.choice('llrdu'),r.choice('lldur'),r.choice('llur')))
    r.shuffle(config);jobs=[(i,*x) for i,x in enumerate(config[:n])];best={}
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'starting-posts-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(play,jobs,chunksize=3):
            print(json.dumps(v),file=log);key=v['root'],v['ms'],v['ws'],v['air'],v['low'],v['gun']
            ranks=((v['k'],v['f'],-v['h']),(-v['h'],v['f']),(v['wuse']+v['muse'],v['lifeW']+v['lifeM'],v['k']))
            if any(x>best.get((key,j),()) for j,x in enumerate(ranks)):
                (here/f'starting-posts-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,x in enumerate(ranks):best[key,j]=max(x,best.get((key,j),()))
