"""Bank a third paid deployment by withdrawing one middle-wave caster, retaining the other six fixed schedules."""
from rolling import *
from pinned_inputs import warm
cache={}
def candidate(job):
    i,root,u,retL,sd=job;r=random.Random(sd);key=root,retL
    if key not in cache:
        q=load(root)
        if retL:q=plan(q,add=[out(retL,L)])
        cache[key]=q,Checkpoint(q,5970)
    q,cp=cache[key]
    if not cp.playable:return None,None
    template=deepcopy(q['actions']);release={S:r.randint(6040,7170),B:r.randint(6530,7370),T:r.randint(6570,7480)}[u]
    home={S:'F5',B:'F7',T:'D9'}[u];early=r.randrange(6060,6265,4);stand=r.choice(('D9','C6','F7'));bfull=r.randrange(6430,6620,7)
    for a in template:
        if a['frame']<5970:continue
        if u==T and a['operator_id']==T:
            if 'row' in a:a.update(frame=early,**pos(stand))
            elif a.get('kind')=='skill':a['frame']=max(early+272, min(a['frame'],release-4))
        elif u==B and a['operator_id']==B and 'row' in a:a['frame']=6426
    template=[a for a in template if not(a['frame']>=5970 and (a['operator_id']==L or a['operator_id']==u and a['frame']>=release))]
    template.append(out(release,u))
    if u==B:
        template.append(cast(bfull,B))
        if release<bfull+475:template.append(cast(max(bfull+47,release-55),B))
    if r.random()<.7:
        for a in template:
            if a['frame']>7500 and a['operator_id'] in (S,M,E,B,T,W) and a.get('kind')=='skill' and r.random()<.32:a['frame']+=r.randint(-90,90)
    v=dict(q,actions=sorted(template,key=lambda a:a['frame']));b=cp.node(v['actions']);old=b.hostile.coroutines;actual=[];placed={};last={};presswait=r.choice((0,0,12,45,145));seen={}
    firstL=r.randrange(7700,9200,9);third=r.choice((0,0,0,45,130,220));lp=r.choice((home,'D9','C6','F5','E9','F7'))
    t3=r.choice(('E9','D9','C6','F7','F5','E5','F11'));dpref=r.choice('llurd');lface=r.choice('ldur');pref=r.sample(list(tiles),len(tiles))
    def add(a):actual.append(a);b.actions[a['frame']].append(a)
    def clock():
        old();f=b.frame
        if f%3:return
        for uid,start,site,d in ((L,firstL,lp,lface),(u,release+110,t3,dpref)):
            if uid in placed or uid in b.operators:continue
            if f<max(start,b.ready_at[uid]+(third if uid==u else 0)) or uid==u and b.paid_count[u]<2:continue
            cost=int(b.cards[uid]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[uid])))
            if b.dp<cost:continue
            xy=tuple(pos(site).values())
            if xy in b.occupied():
                if f<max(start,b.ready_at[uid])+90:continue
                site=next((t for t in pref if tuple(pos(t).values()) not in b.occupied()),None)
                if not site:continue
            add(put(f,uid,site,d));placed[uid]=f;break
        for uid,a in tuple(b.operators.items()):
            if uid not in b.cards or (uid not in placed and f<9820) or f-last.get(uid,-999)<100:continue
            if not ready(a,f):seen.pop(uid,None);continue
            seen.setdefault(uid,f)
            if f-seen[uid]<presswait:continue
            add(cast(f,uid));last[uid]=f
    b.hostile.coroutines=clock;d=b.run();ev=d['events'];dead={e['target'] for e in ev if e['kind']=='enemy_killed'};loss=next(((e['target'],round(e['hp'])) for e in ev if e['kind']=='enemy_escaped'),('',0))
    rec=dict(i=i,root=root,u=u,ret=release,third=placed.get(u),skill=last.get(u),k=d['kills'],f=d['through_frame'],stop=d['stop'],a2=sum(x.startswith('w0-f12-') for x in dead),low=sum(f'w0-f11-a{n}-n0' in dead for n in (8,9,10)),h=round(sum(x.hp for x in b.live.values())/2**32)+loss[1],loss=loss)
    return rec,plan(v,add=actual)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag)
    jobs=[(i,r.choice(roots),r.choices((S,B,T),weights=(6,4,3))[0],r.choice((0,0,0,4174,4900,5150)),r.randrange(2**30)) for i in range(n)];best={}
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'late-resupply-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as outlog:
        for v,q in pool.map(candidate,jobs,chunksize=4):
            if v is None:continue
            print(json.dumps(v),file=outlog);key=v['u'],v['root'],v['k'],v['a2'],v['low'],bool(v['third']);scores=((-v['h'],v['f']),(v['f'],-v['h']))
            if any(x>best.get((key,j),()) for j,x in enumerate(scores)):
                (here/f'late-resupply-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,x in enumerate(scores):best[key,j]=max(x,best.get((key,j),()))
