"""Cancel the first artillery shot by retreat, then stun its next attack windup."""
from rolling import *
cache={}
north='w0-f11-a7-n0'


def test(job):
    i,root,first,offset,place,lag,aim,most,wolf,next_b,direction=job
    if root not in cache:
        q=load(root);cache[root]=q,Checkpoint(q,7980)
    q,cp=cache[root]
    removed=[a['frame'] for a in q['actions'] if a['frame']>=7980 and a['operator_id'] in (S,M,W,B,E)]
    v=plan(q,drop=removed)
    withdraw=8420+offset
    event=[out(withdraw,S),cast(first,B),cast(most,M),cast(wolf,W)]
    if next_b:event.append(cast(next_b,B))
    if place=='E9':event.append(out(withdraw+lag,T))
    event.append(put(withdraw+lag,E,place,direction))
    v=plan(v,add=event)
    b=cp.node(v['actions']);old=b.hostile.coroutines;log=[];seen=None;casted=False;last={}
    def add(a):log.append(a);b.actions[a['frame']].append(a)
    def update():
        nonlocal seen,casted
        old();f=b.frame
        if f%3:return
        a=b.operators.get(E)
        if not casted and a and ready(a,f):
            if seen is None:seen=f
            if f-seen>=aim:add(cast(f,E));casted=True
        if f>9190:
            for u,a in tuple(b.operators.items()):
                if u in b.cards and f-last.get(u,-999)>125 and ready(a,f):
                    add(cast(f,u));last[u]=f
        if f>9650:
            for u in (L,T,B,E,S):
                if u in b.operators or f<b.ready_at[u] or b.dp<int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u]))):continue
                spot=next((t for t in ('F7','E9','D9','F5','C6','F11') if tuple(pos(t).values()) not in b.occupied()),None)
                if spot:add(put(f,u,spot,'l'));break
    b.hostile.coroutines=update;d=b.run();es=d['events'];dead={e['target'] for e in es if e['kind']=='enemy_killed'}
    shots=[e['frame'] for e in es if e['kind']=='artillery_mark' and e['source']==north]
    j=next((e['frame'] for e in es if e['kind']=='operator_defeated' and e['operator_id']==J),d['through_frame'])
    rec=dict(i=i,k=d['kills'],f=d['through_frame'],stop=d['stop'],shots=shots[:3],jend=j,volcano=casted,
             hs=round(b.enemies[north].hp/2**32),h2=sum(round(e.hp/2**32) for e in b.live.values() if e.id.startswith('w0-f12-')),
             h=round(sum(e.hp for e in b.live.values())/2**32),a2=sum(k.startswith('w0-f12-') for k in dead),
             guns=sum(k in dead for k in (north,'w0-f11-a6-n0','w0-f9-a1-n0')),place=place)
    return rec,plan(v,add=log)


if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);root=sys.argv[4];r=random.Random(tag);best={}
    jobs=[]
    for i in range(n):
        first=r.choices((r.randrange(8020,8180,3),r.choice((8104,8106,8108,8110,8112)),8190),weights=(5,7,1))[0]
        site=r.choices(('F5','C6','E9'),weights=(9,3,1))[0]
        jobs.append((i,root,first,r.randrange(10),site,r.choice((0,1,9,20,45,80,130,190)),r.choice((0,0,0,45,90,140)),
                     r.choice((8410,8490,8540,8605,8605,8650,8710,8790)),r.choice((8950,9000,9066,9066,9120,9210)),
                     r.choice((0,0,8780,8840,8940,9040,9180)),r.choice('llurdd')))
    with ProcessPoolExecutor(w) as pool,(here/f'twointerrupt-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as outlog:
        for rec,q in pool.map(test,jobs,chunksize=4):
            key=rec['k'],rec['guns'],rec['a2'],rec['volcano'],rec['place']
            score=rec['f'],-rec['h'],rec['jend']
            if score>best.get(key,()) or rec['stop']=='stage_victory_projected':
                best[key]=score;(here/f'twointerrupt-{tag}-{rec["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
            print(json.dumps(rec),file=outlog)
