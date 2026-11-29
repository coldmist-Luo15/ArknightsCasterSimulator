"""Test the eastern position's two artillery releases and keep enough damage on the three last A1s."""
from rolling import *
cache={}
north='w0-f11-a7-n0'
lower='w0-f9-a1-n0'

def simulate(job):
    i,root,seed=job;r=random.Random(seed)
    if root not in cache:
        q=load(root);q['actions']=[a for a in q['actions'] if a['frame']<8200]
        cache[root]=q,Checkpoint(q,8200)
    q,cp=cache[root];b=cp.node(q['actions']);base=b.hostile.coroutines;fixed=[]
    mfirst=r.choice(list(range(8200,8650,12))+[8530,8550,8561,8570,8630,8700,8790,8910])
    sfirst=r.choice([8632,8632,8610,8585,8660,8690,8720,8750,8800,8830,8900])
    bfirst=r.choice([8380,8460,8500,8530,8570,8615,8634,8634,8650,8690,8730,8780,8830,8890])
    dur=r.choice([0,0,0,0,130,180,235,290,335]);wfirst=r.choice([8930,8980,9048,9048,9090,9140,9200,9270,9350])
    save_t=r.choice([True,True,True,False]); save_s=r.choice([False,False,True])
    backup=r.choice([E,E,L]);other=L if backup==E else E
    near={'D9':'llluu','E9':'llluud','C6':'rruu','F7':'ddlll','F5':'lddr','E5':'ulur','F11':'lld'}
    spots=list(near);r.shuffle(spots);which=r.choice(['D9','C6','E9','F7','F5','E5'])
    stations={backup:(r.choice([8250,8400,8500,8563,8590,8660,8780,8900,9000,9080]),[which]+spots),
              other:(r.choice([8610,8820,8950,9020,9130,9190,9350]),r.sample(spots,len(spots)))}
    dirs={u:{t:r.choice(d) for t,d in near.items()} for u in stations}
    last={}; placed={};aim={M:mfirst,S:sfirst,B:bfirst,W:wfirst,E:8200,L:8200}
    waits={E:r.choice([0,0,0,25,50,95]),L:r.choice([0,0,0,45,100])}
    first={};sold=set();delayed=r.choice((False,True))
    def add(a):
        b.actions[a['frame']].append(a);fixed.append(a)
    def tick():
        base();f=b.frame
        for id,flag,u in ((lower,save_t,T),(north,save_s,S)):
            if not flag or u in sold or u not in b.operators:continue
            c=b.hostile.states.get(id)
            if c and c.release and 1<=c.release-f<=4 and any(a.uid==u for a in c.targets):
                if (u==T and f>=8510) or (u==S and f>=8860):
                    add(out(f,u));sold.add(u)
        if f%3:return
        for u,(begin,opts) in stations.items():
            if f<max(begin,b.ready_at[u]) or u in placed or u in b.operators:continue
            price=int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
            if b.dp<price:continue
            for j,t in enumerate(opts):
                if delayed and j and f<begin+220:break
                if tuple(pos(t).values()) in b.occupied():continue
                add(put(f,u,t,dirs[u][t]));placed[u]=f;break
            if placed.get(u)==f:break
        for u,a in tuple(b.operators.items()):
            if u not in aim or u in sold or f<aim[u] or f-last.get(u,-999)<150 or not ready(a,f):continue
            first.setdefault(u,f)
            if f-first[u]<waits.get(u,0):continue
            add(cast(f,u));last[u]=f
            if u==B and dur:add(cast(f+dur,u))
    b.hostile.coroutines=tick;d=b.run()
    dead={e['target'] for e in d['events'] if e['kind']=='enemy_killed'}
    remain=lambda ids:sum(round(b.enemies[k].hp/2**32) if k in b.enemies else 54000 for k in ids if k not in dead)
    a2=[f'w0-f12-a{x}-n0' for x in (0,1)];w=[f'w0-f11-a{x}-n0' for x in (8,9,10)];gun=[north,lower,'w0-f11-a6-n0']
    rec=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],a2=sum(n in dead for n in a2),h2=remain(a2),
             tail=remain(w),guns=remain(gun),total=round(sum(e.hp for e in b.live.values())/2**32),m=next((e['frame'] for e in d['events'] if e['kind']=='operator_defeated' and e['operator_id']==M),None),
             loss=next(((e['target'],round(e['hp'])) for e in d['events'] if e['kind']=='enemy_escaped'),None))
    return rec,plan(q,add=fixed)

if __name__=='__main__':
    count,workers,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={}
    with ProcessPoolExecutor(workers) as pool,(here/f'eastern-fire-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for rec,q in pool.map(simulate,[(i,r.choice(roots),r.randrange(2**31)) for i in range(count)],chunksize=5):
            print(json.dumps(rec),file=log)
            keys=[((rec['root'],j,rec['k'],rec['a2']),s) for j,s in enumerate(((rec['f'],-rec['total']),(-rec['h2'],-rec['tail']),(-rec['total'],rec['f']),(-rec['tail'],-rec['h2'])))]
            if any(score>best.get(key,()) for key,score in keys):
                (here/f'eastern-fire-{tag}-{rec["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for key,score in keys:best[key]=max(best.get(key,()),score)
