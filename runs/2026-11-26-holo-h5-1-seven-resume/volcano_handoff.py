"""Recycle the jammer's tile just before its terminal shell and fund the late Volcano."""
from rolling import *
from pinned_inputs import warm
cache={}
def play(job):
    i,name,ret,sd=job;r=random.Random(sd);key=name,ret
    if key not in cache:
        q=load(name)
        if ret:q=plan(q,add=[out(ret,L)])
        cache[key]=q,Checkpoint(q,7800)
    q,cp=cache[key];v=deepcopy(q)
    v['actions']=[a for a in v['actions'] if a['frame']<7800 or a['operator_id'] not in (L,E)]
    b=cp.node(v['actions']);clock=b.hostile.coroutines;ops=[];at={};last={};sold=set();seen={}
    times={L:r.choices((r.randrange(7820,8870,5),r.randrange(8910,9400,5),r.randrange(9400,10040,5)),weights=(5,6,2))[0],
           E:r.choices((r.randrange(8420,9000,5),r.randrange(9000,9570,5),r.randrange(9570,10220,5),r.randrange(10220,10810,5)),weights=(2,5,6,2))[0]}
    places={L:r.choices(tiles,weights=(7,2,4,6,5,3,2))[0],E:r.choices(tiles,weights=(2,2,7,6,7,7,2))[0]}
    heads={L:r.choice('llrdu'),E:r.choice('lrud')};pref=r.sample(list(tiles),len(tiles))
    wait=r.choice((0,40,100,240,400,5000));dig=r.choice((0,0,1,2));dwell=r.choice((0,0,25,55,110,170,285));lout=r.choice((0,0,0,40,75,135))
    jdelay=r.choice((1,4,9,16,35));protect=r.random()<.75
    def add(a):ops.append(a);b.actions[a['frame']].append(a)
    def tick():
        clock();f=b.frame
        if f%3:return
        dev=next((a for a in b.operators.values() if a.uid==J),None)
        if protect and dev and J not in sold:
            if any(1<=h-f<=jdelay and (dev.row-ctr[0])**2+(dev.col-ctr[1])**2<=(pr['splash']+.05)**2 for h,_,ctr,_,pr in b.hostile.shells):
                add(dict(out(f,J),instance_id=dev.key));sold.add(J)
        for u in sorted((L,E),key=times.get):
            if u in at or u in b.operators or f<max(times[u],b.ready_at[u]):continue
            price=int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
            loc=places[u];xy=tuple(pos(loc).values());who=next((a for a in b.operators.values() if (a.row,a.col)==xy),None)
            if who and (not dig or who.uid not in (J,T,B) or f<((9115 if who.uid==B else 8940) if dig==2 else 9240)):
                if f-max(times[u],b.ready_at[u])<wait:continue
                loc=next((t for t in pref if tuple(pos(t).values()) not in b.occupied()),None)
                if not loc:continue
                who=None
            refund=min(int(who.card['panel_attributes']['cost']),who.paid//2) if who and who.uid not in sold else 0
            if b.dp+refund<price:continue
            if who and who.uid not in sold:
                add(dict(out(f,who.uid),instance_id=who.key));sold.add(who.uid)
            add(put(f,u,loc,heads[u]));at[u]=f;break
        for u,a in tuple(b.operators.items()):
            if u not in b.cards or f-last.get(u,-999)<130 or not ready(a,f):continue
            if u not in at and (f<9630 or any(x['operator_id']==u and x.get('kind')=='skill' and f<=x['frame']<f+360 for x in v['actions'])):continue
            seen.setdefault(u,f)
            if u==E and f-seen[u]<dwell:continue
            add(cast(f,u));last[u]=f
            if u==L and lout:add(out(f+lout,L))
    b.hostile.coroutines=tick;d=b.run();ev=d['events'];dead={e['target'] for e in ev if e['kind']=='enemy_killed'};loss=next(((e['target'],round(e['hp'])) for e in ev if e['kind']=='enemy_escaped'),('',0))
    v0=dict(i=i,root=name,ret=ret,k=d['kills'],f=d['through_frame'],stop=d['stop'],h=round(sum(e.hp for e in b.live.values())/2**32)+loss[1],loss=loss,
            gun=sum(f'w0-f11-a{n}-n0' in dead for n in (6,7)),air=sum(k.startswith('w0-f12-') for k in dead),gr=sum(f'w0-f13-a{n}-n0' in dead for n in range(5)),e=at.get(E),fire=last.get(E),l=at.get(L),j=J in sold)
    return v0,plan(v,add=ops)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={}
    jobs=[(i,r.choice(roots),r.choice((0,0,0,4199,4450,4900,5250)),r.getrandbits(30)) for i in range(n)]
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'volcano-handoff-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(play,jobs,chunksize=4):
            print(json.dumps(v),file=log);key=v['root'],v['k'],v['gun'],v['gr'],v['air']
            ranks=((v['f'],-v['h']),(-v['h'],v['f']))
            if any(x>best.get((key,j),()) for j,x in enumerate(ranks)):
                (here/f'volcano-handoff-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,x in enumerate(ranks):best[key,j]=max(x,best.get((key,j),()))
