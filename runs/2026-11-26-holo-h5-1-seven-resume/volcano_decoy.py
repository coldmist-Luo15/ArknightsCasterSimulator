"""Reserve Logos 2–10 seconds before his first defeat and use D9 to draw the lower A1 off Volcano."""
from rolling import *
cache=OrderedDict()
def preload_tables():
    from pinned_inputs import warm
    warm()
def trial(job):
    i,root,ret,seed=job;r=random.Random(seed);key=(root,ret)
    if key not in cache:
        q=load(root)
        if ret:q=plan(q,add=[out(ret,L)])
        if len(cache)>=16:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,8000)
    q,cp=cache[key]
    if not cp.playable:return None,None
    b=cp.node([]);orig=b.hostile.coroutines;fixed=[]
    et=r.choice((0,0,0,-55,-30,30,60,100,-105));bump=r.choice((0,0,0,-18,18,45,-45));shift=r.choice((0,0,0,0,-24,24,-50))
    origin_e=next(a['frame'] for a in q['actions'] if a['operator_id']==E and 'row' in a and a['frame']>=8000)
    for a0 in q['actions']:
        if a0['frame']<8000:continue
        a=dict(a0);u=a['operator_id'];f=a['frame']
        if u==L or u==T and a.get('kind')=='withdraw' or u==E and a.get('kind')=='skill':continue
        if u==E and 'row' in a:a['frame']+=et
        if u==B and a.get('kind')=='skill' and f>8350:a['frame']+=bump
        if u==S and a.get('kind')=='skill' and f>8300:a['frame']+=shift
        fixed.append(a);b.actions[a['frame']].append(a)
    earliest=r.choice(range(8720,9050,8));take=r.choice(('D9','D9','D9','D9','E9','F11','E5'));direction=r.choice('llldduru')
    firelag=r.choice((0,0,0,0,15,35,60,95));waitfor=r.choice(('at','at','at','windup','windup','aftergun'))
    observed=None;fired=None;deployed=None;ls=False;wind=0;aftergun=None
    def add(a):b.actions[a['frame']].append(a);fixed.append(a)
    def tick():
        nonlocal observed,fired,deployed,ls,wind,aftergun
        orig();f=b.frame
        if f<8200:return
        e=b.operators.get(E)
        if e and not fired and ready(e,f):
            if observed is None:observed=f
            if f>=observed+firelag:add(cast(f,E));fired=f
        source=b.enemies.get('w0-f11-a8-n0');c=b.hostile.states.get('w0-f11-a8-n0')
        if c and c.release and any(a.uid==E for a in c.targets):wind=f
        tg=b.hostile.states.get('w0-f11-a6-n0')
        if tg and f>=8780 and tg.release:aftergun=tg.release
        if f>=earliest and not deployed and L not in b.operators and f>=b.ready_at[L]:
            if waitfor=='windup' and wind==0 and f<earliest+170:return
            if waitfor=='aftergun' and (aftergun is None or f<=aftergun) and f<earliest+120:return
            xy=tuple(pos(take).values());occ=next((a for a in b.operators.values() if (a.row,a.col)==xy),None)
            if occ and occ.uid not in (T,M,W):return
            cost=int(b.cards[L]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[L])))
            if b.dp+(min(occ.paid//2,int(occ.card['panel_attributes']['cost'])) if occ else 0)<cost:return
            if occ:add(out(f,occ.uid))
            add(put(f,L,take,direction));deployed=f
        if deployed and not ls and L in b.operators and ready(b.operators[L],f):add(cast(f,L));ls=True
    b.hostile.coroutines=tick;d=b.run();es=d['events'];dead={e['target'] for e in es if e['kind']=='enemy_killed'}
    a2=[f'w0-f12-a{x}-n0' for x in (0,1)];tail=[f'w0-f11-a{x}-n0' for x in (8,9,10)]
    hp=lambda k:0 if k in dead else round(b.enemies[k].hp/2**32) if k in b.enemies else 54000
    hurt=next((e['frame'] for e in es if e['kind']=='operator_defeated' and e['operator_id']==E and e['frame']>=origin_e+et),d['through_frame'])
    rec=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],ret=ret,tile=take,place=deployed,lf=ls,ef=fired,ed=hurt,
             a2=sum(k in dead for k in a2),h2=sum(hp(k) for k in a2),low=sum(k in dead for k in tail),tail=sum(hp(k) for k in tail),
             hp=round(sum(e.hp for e in b.live.values())/2**32)+sum(round(e['hp']) for e in es if e['kind']=='enemy_escaped'),
             loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None))
    return rec,plan(dict(q,actions=[a for a in q['actions'] if a['frame']<8000]),add=fixed)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={}
    returns=(4850,4990,5090,5150,5185,5215,5250,5300)
    path=here/f'volcano-decoy-{tag}.jsonl'
    done={json.loads(line)['i'] for line in path.open(encoding='utf8')} if path.exists() else set()
    jobs=[(i,r.choice(roots),r.choice(returns),r.randrange(2**31)) for i in range(n)]
    with ProcessPoolExecutor(w, initializer=preload_tables) as pool,path.open('a',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(trial,[job for job in jobs if job[0] not in done],chunksize=4):
            if v is None:continue
            print(json.dumps(v),file=log);key=v['root'],v['tile'],v['a2'],v['low'],bool(v['place'])
            ranks=((v['k'],v['f']),(-v['hp'],v['k']),(-v['h2']-v['tail'],v['f']),((v['ed']-(v['ef'] or v['ed'])),v['k']))
            if any(s>best.get((key,j),()) for j,s in enumerate(ranks)):
                (here/f'volcano-decoy-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,s in enumerate(ranks):best[key,j]=max(best.get((key,j),()),s)
