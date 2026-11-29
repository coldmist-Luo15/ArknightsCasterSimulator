"""Try the faster, lower-HP/lower-ATK mandatory movement choice with the first caster at the exit."""
from rolling import *
from pinned_inputs import warm
states={}
def try_open(job):
    i,root,u,t,dir,first,sd=job;r=random.Random(sd)
    if root not in states:
        q=load(root);q['actions']=[];q=plan(q,runes={'enemy_speed_b':'enemy_speed_a'})
        states[root]=q,Checkpoint(q,150)
    q,cp=states[root];b=cp.node([]);old=b.hostile.coroutines;fixed=[];seen={};last={};bought={};casts=Counter()
    squad=[s['operator_id'] for s in q['squad']]
    order=r.sample(squad,len(squad));order.remove(u)
    if r.random()<.72:
        nxt=r.choice([x for x in (E,S,L,W) if x!=u]);order.remove(nxt);order.insert(0,nxt)
    order=[u,*order]
    sites={v: (t if v==u else r.choice(tiles),dir if v==u else r.choice('llrdu')) for v in order}
    after={x:r.randrange(0,185,9) for x in order};delays={x:r.choice((0,0,0,35,95,170,235)) for x in order};delays[u]=first
    offset=r.choice((0,0,0,3,15,33,69));endB=r.choice((0,0,90,190,310))
    def add(a):fixed.append(a);b.actions[a['frame']].append(a)
    def tick():
        old();f=b.frame
        if f%3:return
        for idx,x in enumerate(order):
            if x in bought or x in b.operators or f<b.ready_at[x]:continue
            price=int(b.cards[x]['panel_attributes']['cost'])
            if b.dp<price:break
            if x==u and f<max(150,round((price-10)*30)+offset):break
            tile,orient=sites[x]
            if tuple(pos(tile).values()) in b.occupied():
                tile=next((w for w in ('F7','D9','E9','F5','E5','C6','F11') if tuple(pos(w).values()) not in b.occupied()),None)
            if not tile:break
            add(put(f,x,tile,orient));bought[x]=f;break
        if b.inventory.get(J) and J not in bought and b.dp>=40:
            tile=next((w for w in ('E5','F7','D9','E9','F5','C6','F11') if tuple(pos(w).values()) not in b.occupied()),None)
            if tile:add(put(f,J,tile,'l'));bought[J]=f
        for x,a in tuple(b.operators.items()):
            if x not in b.cards or f-last.get(x,-999)<130:continue
            if not ready(a,f):seen.pop(x,None);continue
            seen.setdefault(x,f)
            if f-seen[x]<delays[x]:continue
            add(cast(f,x));last[x]=f;casts[x]+=1
            if x==B and endB and casts[x]<=2:add(cast(f+endB,x))
    b.hostile.coroutines=tick;d=b.run();ev=d['events'];loss=next(((e['target'],round(e['hp'])) for e in ev if e['kind']=='enemy_escaped'),('',0))
    early=[e for e in b.enemies.values() if e.id.startswith('w0-f1-')];r0=dict(i=i,u=u,t=t,dir=dir,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],loss=loss,h=sum(round(e.hp/2**32) for e in early if e.hp>0),first=first)
    return r0,plan(q,add=fixed)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);jobs=[];best={}
    for i in range(n):
        x=r.choices((S,E,W,L,T,B,M),weights=(7,8,5,3,2,1,.8))[0];tile=r.choice(('F5','E5','F7','D9','E9','F11','C6','E9','F7'))
        jobs.append((i,r.choice(roots),x,tile,r.choice('lrud'),r.choice((0,0,3,9,24,45,75,115,165)),r.getrandbits(30)))
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'swift-open-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as out:
        for v,q in pool.map(try_open,jobs,chunksize=4):
            print(json.dumps(v),file=out);key=v['u'],v['root'],v['t'],v['k'];val=(v['f'],-v['loss'][1],-v['h'])
            if val>best.get(key,()):
                best[key]=val;(here/f'swift-open-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
