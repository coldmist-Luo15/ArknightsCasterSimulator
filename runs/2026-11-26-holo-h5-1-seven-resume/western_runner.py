"""Shoot the lethal caster during its roughly thousand-frame wait at E2, using E5 facing left."""
from rolling import *
from pinned_inputs import warm
cache=OrderedDict()
runner='w0-f13-a1-n0'
def trial(job):
    i,root,ret,who,swap,lag,other_time,side,mode,early=job
    key=root,ret
    if key not in cache:
        q=load(root)
        if ret:q=plan(q,add=[out(ret,L)])
        if len(cache)>=4:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,7630)
    q,cp=cache[key];other=E if who==L else L
    actions=[a for a in q['actions'] if a['frame']<7630 or a['operator_id'] not in (L,E)]
    if early:
        for j,a in enumerate(actions):
            if a['operator_id'] in (S,M) and a.get('kind')=='skill' and 8500<=a['frame']<8800:
                actions[j]=dict(a,frame=a['frame']+early)
    v=dict(q,actions=sorted(actions,key=lambda a:a['frame']))
    b=cp.node(v['actions']);old=b.hostile.coroutines;ops=[];at={};sp={};ready_since={};sold=False
    def add(a):ops.append(a);b.actions[a['frame']].append(a)
    def tick():
        nonlocal sold
        old();f=b.frame
        for u,when,tile in ((who,swap,'E5'),(other,other_time,side)):
            if u in at or u in b.operators or f<max(when,b.ready_at[u]):continue
            if f%3:continue
            occupants={(a.row,a.col):a for a in b.operators.values()}
            occupant=occupants.get(tuple(pos(tile).values()))
            if occupant and (u!=who or occupant.uid!=J):continue
            price=int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
            bonus=min(int(occupant.card['panel_attributes']['cost']),occupant.paid//2) if occupant else 0
            if b.dp+bonus<price:continue
            if occupant:
                add(dict(out(f,J),instance_id=occupant.key));sold=True
            add(put(f,u,tile,'l' if u==who or side=='C6' else 'd'));at[u]=f;break
        for u in (who,other):
            a=b.operators.get(u)
            if not a or u not in at or u in sp or not ready(a,f):continue
            if u not in ready_since:ready_since[u]=f
            if f<ready_since[u]+(lag if u==who else 0):continue
            if u==who and mode and f<8940:
                es=b.targets(a,a.handler.cells) if hasattr(a.handler,'cells') else []
                if not any(e.id==runner for e in es):continue
            add(cast(f,u));sp[u]=f
    b.hostile.coroutines=tick;d=b.run();ev=d['events']
    leak=next(((e['target'],round(e['hp'])) for e in ev if e['kind']=='enemy_escaped'),('',0))
    dead={e['target'] for e in ev if e['kind']=='enemy_killed'}
    rh=0 if runner in dead else round(b.enemies[runner].hp/2**32) if runner in b.enemies else 18000
    dmg=sum(e.get('damage',0) for e in ev if e.get('target')==runner and e.get('operator_id')==who)
    rec=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],life=d['remaining_life'],unresolved=d['combat_unresolved'],who=who,ret=ret,
             h=round(sum(e.hp for e in b.live.values())/2**32)+leak[1],loss=leak,runner=rh,dmg=round(dmg),sold=sold,at=at,sp=sp,
             air=sum(e.startswith('w0-f12-') for e in dead),gun=sum(f'w0-f11-a{n}-n0' in dead for n in (6,7)))
    return rec,plan(v,add=ops)
if __name__=='__main__':
    w,tag=map(int,sys.argv[1:3]);roots=sys.argv[3:];r=random.Random(tag);jobs=[];best={}
    for ret in (4199,4370,4750,5100,0):
        for root in roots:
            for j in range(105):
                who=r.choices((L,E),weights=(7,4) if ret else (1,12))[0]
                swap=r.randrange(7750,8770,7);lag=r.choice((0,0,0,0,9,28,60,105,165))
                other_time=r.choices((r.randrange(8320,8580,3),r.randrange(8550,9200,5),r.randrange(9220,10300,5)),weights=(12,3,2))[0]
                side=r.choices(('C6','F7','D9','F5'),weights=(17,3,2,1))[0]
                jobs.append((len(jobs),root,ret,who,swap,lag,other_time,side,r.randrange(2),r.choice((0,0,0,-120,-48,36,95))))
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'western-runner-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(trial,jobs,chunksize=4):
            print(json.dumps(v),file=log);key=v['root'],v['who'],v['runner']==0,v['gun'],v['air']
            ranks=((v['k'],-v['h']),(-v['runner']-.12*v['h'],v['f']),(v['dmg'],v['k']),(v['f'],-v['h']))
            if v['stop']=='stage_victory_projected' or any(s>best.get((key,j),()) for j,s in enumerate(ranks)):
                (here/f'western-runner-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,s in enumerate(ranks):best[key,j]=max(s,best.get((key,j),()))
