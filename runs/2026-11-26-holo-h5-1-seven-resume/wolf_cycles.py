"""Couple the middle wolf skill to the final cycle and save both actual SP-ready button presses."""
from rolling import *
from pinned_inputs import warm
cache={}
def simulate(job):
    i,root,second,hold,variant,sd=job;r=random.Random(sd)
    if root not in cache:
        q=load(root);cache[root]=q,Checkpoint(q,6100)
    q,cp=cache[root]
    original=[a.copy() for a in q['actions'] if not(a['frame']>=6100 and a['operator_id']==W and a.get('kind')=='skill')]
    change={u:r.randint(-v,v) for u,v in ((S,155),(M,170),(B,200),(E,105),(T,130))}
    raw=sorted(a['frame'] for a in original if a['operator_id']==B and a.get('kind')=='skill' and 8300<a['frame']<9000)
    for a in original:
        u=a['operator_id'];f=a['frame']
        if variant and (u in (M,S,T) and f>7500 and a.get('kind')=='skill' or u==B and raw and f==raw[-1] or u==E and f>8000):a['frame']+=change[u]
    if variant==2:
        early=r.choice((0,0,-145,-70,100,220));raw=next((a for a in original if a['operator_id']==B and a['frame']==7902),None)
        if raw:raw['frame']+=early
    v=dict(q,actions=sorted(original,key=lambda a:a['frame']));b=cp.node(v['actions']);old=b.hostile.coroutines;extra=[];times=[];first=None;last={};seen={};bought={}
    def add(a):b.actions[a['frame']].append(a);extra.append(a)
    def clock():
        nonlocal first
        old();f=b.frame
        if f%3:return
        a=b.operators.get(W)
        if a and ready(a,f) and (not times or f-times[-1]>1500):
            if first is None:first=f
            when=second if not times else first+hold if len(times)==1 else first
            if f>=when:
                add(cast(f,W));times.append(f);first=None
        if f<9330:return
        for u,a in list(b.operators.items()):
            if u not in b.cards or u==W or u!=L and f<9750 or f-last.get(u,-999)<120:continue
            if ready(a,f):add(cast(f,u));last[u]=f
        if f<10100:return
        for u in (E,B,L,S,M,T,W):
            if u in b.operators or u in bought or f<b.ready_at[u]:continue
            cost=int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
            if b.dp<cost:continue
            t=next((s for s in ('E9','D9','C6','F7','F5','E5','F11') if tuple(pos(s).values()) not in b.occupied()),None)
            if t:add(put(f,u,t,'l'));bought[u]=f;break
    b.hostile.coroutines=clock;d=b.run();ev=d['events'];dead={e['target'] for e in ev if e['kind']=='enemy_killed'};loss=next(((e['target'],round(e['hp'])) for e in ev if e['kind']=='enemy_escaped'),('',0))
    rec=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],wolf=times,a2=sum(k.startswith('w0-f12-') for k in dead),low=sum(f'w0-f11-a{n}-n0' in dead for n in (8,9,10)),h=round(sum(x.hp for x in b.live.values())/2**32)+loss[1],loss=loss)
    return rec,plan(v,add=extra)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={}
    jobs=[(i,r.choice(roots),r.randrange(6130,7550,7),r.choices((0,9,24,55,90,160,240,320),weights=(6,2,2,2,2,2,1,1))[0],r.choice((0,1,1,2)),r.randrange(2**30)) for i in range(n)]
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'wolf-cycles-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as out:
        for v,q in pool.map(simulate,jobs,chunksize=4):
            print(json.dumps(v),file=out);key=v['root'],v['k'],v['a2'],v['low'],len(v['wolf']);scores=((v['f'],-v['h']),(-v['h'],v['f']))
            if any(s>best.get((key,j),()) for j,s in enumerate(scores)):
                (here/f'wolf-cycles-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,s in enumerate(scores):best[key,j]=max(s,best.get((key,j),()))
