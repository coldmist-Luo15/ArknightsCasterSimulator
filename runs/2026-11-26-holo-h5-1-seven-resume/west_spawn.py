"""Aim Marcille's blast at the actual western waiting cells of the last ground casters."""
from rolling import *
from pinned_inputs import warm

cache={}
def play(job):
    i,root,seed=job;r=random.Random(seed)
    if root not in cache:
        q=load(root);cache[root]=q,Checkpoint(q,5400)
    q,cp=cache[root];v=deepcopy(q)
    site=r.choices(('E5','F5'),weights=(7,3))[0]
    late=r.random()<.45;tf=r.choice((6426,6480,6630,6810,7100,7340)) if not late else r.randrange(7410,8700,8)
    fallback=r.choice(('F7','F7','C6','D9')); splace=('F5' if site=='E5' else 'F7')
    if site=='E5':
        jp='E5' if late else r.choice(('F7','C6','D9','F7'))
    else:jp='E5' if r.random()<.8 else 'C6'
    sp=splace if jp!=splace else 'D9'
    if late and site=='F5':sp='F5'
    occ=(site,jp,sp,'E9','F11')
    tsite=next(x for x in r.sample(['D9','C6','F7','F5','E5'],5) if x not in occ)
    esite=next((x for x in ('C6','F7','D9','E5','F5') if x not in (*occ,tsite)),None)
    if not esite:esite=r.choice(('F7','C6','E9'))
    power=r.randrange(max(7820,tf+42),8915,3);prior=[]
    if tf<7460:
        start0=r.randrange(max(tf+45,6780),7520,9);cutoff=start0+r.choice((75,115,165,205,270,360))
        if cutoff+100<power:prior.extend((start0,cutoff))
    if tf<7870 and r.random()<.40:
        s=r.randrange(max(tf+45,7610),7930,6);cutoff=s+r.choice((65,120,185,245))
        if cutoff+100<power and (not prior or s>prior[-1]+100):prior.extend((s,cutoff))
    actions=[]
    for a in v['actions']:
        u,f,k=a['operator_id'],a['frame'],a.get('kind','put')
        if f>=5400:
            if u in (L,B):continue
            if k=='withdraw' and u in (M,W):continue
            if 'row' in a:
                if u in (J,S,T,E):
                    tile={J:jp,S:sp,T:tsite,E:esite}[u];a.update(pos(tile))
                    if u==S:a['direction']=face[r.choice('rrrrlud')]
                    if u==T:a['direction']=face[r.choice('lllrud')]
            if k=='skill' and u in (S,M,W,E,T) and f>7800 and r.random()<.50:a['frame']+=r.choice((-120,-58,-16,7,28,93,160))
        actions.append(a)
    if late and site==jp:actions.append(dict(out(tf-1,J),instance_id=f'{J}#1'))
    if late and site==sp:actions.append(out(tf-1,S))
    actions.append(put(tf,B,site,'l'))
    actions.extend(cast(f,B) for f in (*prior,power))
    v['actions']=sorted(actions,key=lambda a:a['frame']);b=cp.node(v['actions']);old=b.hostile.coroutines
    since={};actual=[];last={};bought={};l_at=r.randrange(8600,9800,9);ld=r.choice('lludr');pref=[fallback,*r.sample(list(tiles),len(tiles))]
    def add(a):actual.append(a);b.actions[a['frame']].append(a)
    def tick():
        old();f=b.frame
        if f%6:return
        for u,a in tuple(b.operators.items()):
            if u not in b.cards or f-last.get(u,-999)<130 or not ready(a,f):continue
            if u!=L and f<max(9500,power+630):continue
            add(cast(f,u));last[u]=f
        for u in (L,E,B,S,T,M,W):
            if f<(l_at if u==L else 10020) or u in b.operators or u in bought or b.ready_at[u]>f:continue
            if int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))>b.dp:continue
            spot=next((x for x in pref if tuple(pos(x).values()) not in b.occupied()),None)
            if spot:add(put(f,u,spot,ld if u==L else 'l'));bought[u]=f;break
    b.hostile.coroutines=tick;d=b.run();ev=d['events'];dead={e['target'] for e in ev if e['kind']=='enemy_killed'}
    loss=next(((e['target'],round(e['hp'])) for e in ev if e['kind']=='enemy_escaped'),('',0))
    ground=[f'w0-f13-a{n}-n0' for n in range(5)]
    hp=lambda k:0 if k in dead else round(b.enemies[k].hp/2**32) if k in b.enemies else 18000
    hit=sum(e['kind']=='marcil_blast' and e.get('target') in ground for e in ev)
    rec=dict(i=i,root=root,site=site,j=jp,k=d['kills'],f=d['through_frame'],stop=d['stop'],h=round(sum(x.hp for x in b.live.values())/2**32)+loss[1],loss=loss,
             ground=sum(k in dead for k in ground),gh=sum(map(hp,ground)),hits=hit,air=sum(k.startswith('w0-f12-') for k in dead),
             low=sum(f'w0-f11-a{n}-n0' in dead for n in (8,9,10)),gun=sum(f'w0-f11-a{n}-n0' in dead for n in (6,7)))
    return rec,plan(v,add=actual)

if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={}
    jobs=[(i,r.choice(roots),r.getrandbits(30)) for i in range(n)]
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'west-spawn-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(play,jobs,chunksize=3):
            print(json.dumps(v),file=log);key=v['root'],v['site'],v['ground'],v['low'],v['air'],v['gun']
            rank=((v['k'],v['f'],-v['h']),(-v['h'],v['f']),(-v['gh'],v['k']))
            if any(x>best.get((key,j),()) for j,x in enumerate(rank)):
                (here/f'west-spawn-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,x in enumerate(rank):best[key,j]=max(x,best.get((key,j),()))
