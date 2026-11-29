"""Fit a fourth wolf skill or a third Key of Chronology before the final ground leak."""
from rolling import *
from pinned_inputs import warm

cache = {}

def play(job):
    i, root, pair, seed = job
    r = random.Random(seed)
    if root not in cache:
        q = load(root)
        cache[root] = q, Checkpoint(q, 3490)
    q, cp = cache[root]
    v = deepcopy(q)
    targets = {W: (r.choice((5450,5580,5690,5780,5900,6000,6120,6300,6420,6642)), 
                   r.choice((0,0,0,35,90,145,220,330,450,620)), 0),
               M: (r.choice((3610,3720,3850,4010,4180,4350,4490,4640,4770,4900)),
                   r.choice((0,0,0,60,120,200,340,515,700)), 0)}
    others = r.choice((False,False,True))
    unchanged = [a for a in v['actions'] if a['frame'] < 3490]
    for a in v['actions']:
        u,f,k = a['operator_id'],a['frame'],a.get('kind','put')
        if f<3490 or u in (W,M) and k=='withdraw':continue
        if u in pair and k=='skill':continue
        if others and f>7800 and k=='skill' and u in (S,B,E,T) and r.random()<.36:
            a['frame'] += r.choice((-77,-36,-15,-3,2,9,25,55,105))
        unchanged.append(a)
    v['actions']=sorted(unchanged,key=lambda a:a['frame'])
    b=cp.node(v['actions']);clock=b.hostile.coroutines
    acts=[];seen={};times={W:[],M:[]};last={};inv={};off={};spare=[]
    reserve=r.choice((False,False,True)); tiles0=r.sample(list(tiles),len(tiles))
    def add(a):
        b.actions[a['frame']].append(a)
        acts.append(a)
    def step():
        clock();f=b.frame
        if f%3:return
        for u in (W,M):
            actor=b.operators.get(u)
            if not actor or not ready(actor,f):
                seen.pop(u,None);continue
            seen.setdefault(u,f)
            if f-last.get(u,-999)<120:continue
            if u in pair:
                n=len(times[u])
                at=targets[u][0] if n==0 else seen[u]+targets[u][min(n,2)]
                if f<at:continue
            elif f<9950:continue
            add(cast(f,u));times[u].append(f);last[u]=f
        if f<9700 or f%9:return
        for u,a in tuple(b.operators.items()):
            if u not in b.cards or u in (M,W) or f-last.get(u,-999)<120 or not ready(a,f):continue
            if any(p['operator_id']==u and p.get('kind')=='skill' and f<=p['frame']<f+150 for p in v['actions']):continue
            add(cast(f,u));last[u]=f
        if reserve and f>10100:
            for u in (E,B,L,S,T,M,W):
                if u in b.operators or u in inv or f<b.ready_at[u]:continue
                if b.dp<int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u]))):continue
                t=next((t for t in tiles0 if tuple(pos(t).values()) not in b.occupied()),None)
                if t:add(put(f,u,t,'l'));inv[u]=f;break
    b.hostile.coroutines=step
    d=b.run();ev=d['events'];dead={e['target'] for e in ev if e['kind']=='enemy_killed'}
    loss=next(((e['target'],round(e['hp'])) for e in ev if e['kind']=='enemy_escaped'),('',0))
    applied={u:[e['frame'] for e in ev if e['kind']=='skill_pressed' and e.get('operator_id')==u] for u in (W,M)}
    rec=dict(i=i,root=root,mode=''.join(x.split('_')[-1] for x in pair),k=d['kills'],f=d['through_frame'],stop=d['stop'],loss=loss,
             h=round(sum(a.hp for a in b.live.values())/2**32)+loss[1],wolf=applied[W],most=applied[M],
             guns=sum(f'w0-f11-a{n}-n0' in dead for n in (6,7)),a2=sum(k.startswith('w0-f12-') for k in dead),
             low=sum(f'w0-f11-a{n}-n0' in dead for n in (8,9,10)),drop=next((e['frame'] for e in ev if e['kind']=='token_gained'),None))
    return rec,plan(v,add=acts)

if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={}
    jobs=[(i,r.choice(roots),r.choices(((W,M),(W,),(M,)),weights=(5,3,3))[0],r.randrange(2**30)) for i in range(n)]
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'extra-cycle-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(play,jobs,chunksize=3):
            print(json.dumps(v),file=log)
            key=(v['root'],v['mode'],len(v['wolf']),len(v['most']),v['a2'],v['low'],v['guns'])
            scores=((v['k'],v['f'],-v['h']),(-v['h'],v['f']))
            if any(x>best.get((key,j),()) for j,x in enumerate(scores)):
                (here/f'extra-cycle-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,x in enumerate(scores):best[key,j]=max(x,best.get((key,j),()))
