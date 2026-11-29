from rolling import *
from pinned_inputs import warm
cache=OrderedDict()
def simulate(job):
    i,root,ret,sw,sd=job;r=random.Random(sd);key=root,ret
    if key not in cache:
        q=load(root)
        if ret:q=plan(q,add=[out(ret,L)])
        if len(cache)>=4:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,7860)
    q,cp=cache[key];q=deepcopy(q);bk=[]
    shifts={B:r.choice((-155,-84,-36,0,0,17,59)),S:r.choice((-125,-50,0,14,60,120)),W:r.choice((-100,-40,0,0,18,80)),M:r.choice((-150,-75,0,5,42,110))}
    for a in q['actions']:
        f,u,k=a['frame'],a['operator_id'],a.get('kind','put')
        if f>=7860 and u in (E,L):continue
        if k=='skill' and u in shifts and f>=8500:a['frame']+=shifts[u]
        bk.append(a)
    q['actions']=sorted(bk,key=lambda a:a['frame']);b=cp.node(q['actions']);old=b.hostile.coroutines;added=[];bought={};used={};seen={}
    aims={L:r.randrange(7910,8690,5),E:r.choice((9360,9480,9600,9720,9840,9920,10020,10140))}
    places={L:r.choices(('C6','E5','F7'),weights=(18,2,1))[0],E:r.choices(('F7','C6','D9','F5','E5','E9'),weights=(6,3,5,4,3,2))[0]}
    heads={L:r.choice('dduullrr'),E:r.choice('lrud')}
    def add(a):added.append(a);b.actions[a['frame']].append(a)
    def tick():
        old();f=b.frame
        if f%3:return
        for u in (L,E):
            a=b.operators.get(u)
            if a:
                if u not in used and ready(a,f):
                    seen.setdefault(u,f)
                    if f-seen[u]>=(sw if u==L else 0):add(cast(f,u));used[u]=f
                continue
            if u in bought or f<max(aims[u],b.ready_at[u]):continue
            if tuple(pos(places[u]).values()) in b.occupied():continue
            if b.dp<int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u]))):continue
            add(put(f,u,places[u],heads[u]));bought[u]=f
    b.hostile.coroutines=tick;d=b.run();es=d['events']
    dead={e['target'] for e in es if e['kind']=='enemy_killed'}
    leak=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),('',0))
    air=[f'w0-f11-a{j}-n0' for j in (8,9,10)]+[f'w0-f12-a{j}-n0' for j in (0,1)]
    def hp(k):return 0 if k in dead else round(b.enemies[k].hp/2**32) if k in b.enemies else 54000
    v=dict(root=root,i=i,k=d['kills'],f=d['through_frame'],life=d['remaining_life'],stop=d['stop'],unresolved=d['combat_unresolved'],h=round(sum(e.hp for e in b.live.values())/2**32)+leak[1],
           loss=leak,air=sum(k in dead for k in air),costly=sum(map(hp,air)),fire=used.get(E),land=bought.get(E),l=used.get(L),runner=hp('w0-f13-a1-n0'))
    return v,plan(q,add=added)
if __name__=='__main__':
    w,tag=map(int,sys.argv[1:3]);roots=sys.argv[3:];r=random.Random(tag);best={};jobs=[]
    for ret in (4199,4380,4690,0):
        for root in roots:
            for _ in range(110):jobs.append((len(jobs),root,ret,r.choice((0,0,0,9,41,95,175)),r.getrandbits(30)))
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'air-before-exit-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(simulate,jobs,chunksize=4):
            print(json.dumps(v),file=log);key=v['root'],v['air'],bool(v['fire'])
            ranks=((v['k'],-v['h']),(-v['costly']-v['h']*.2,v['k']),(v['f'],-v['h']),(-v['runner']-v['h']*.1,v['f']))
            if v['stop']=='stage_victory_projected' or any(s>best.get((key,j),()) for j,s in enumerate(ranks)):
                (here/f'air-before-exit-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,s in enumerate(ranks):best[key,j]=max(s,best.get((key,j),()))
