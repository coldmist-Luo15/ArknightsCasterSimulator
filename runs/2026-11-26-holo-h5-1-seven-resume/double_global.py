"""Keep both global attackers after the first sixteen kills."""
from rolling import *

GG = 'char_377_gdglow'
cache = {}
FLIERS = 'w0-f4-a0-n0'


def trial(job):
    i, name, seed = job
    r = random.Random(seed)
    if name not in cache:
        q = load(name)
        cache[name] = q, Checkpoint(q,3055)
    q, cp = cache[name]
    b = cp.node(q['actions'])
    third = M if M in b.cards else E
    remote = GG if GG in b.cards else N
    wspot = r.choice(('F11','F11','F11','F11','E9','D9'))
    gspot = r.choice([t for t in ('E9','D9','F11','F7','E9','D9','C6') if t!=wspot and tuple(pos(t).values()) not in b.occupied()])
    tspot = r.choice([t for t in ('E9','E9','D9','F7','F7','F5','C6') if t not in (wspot,gspot) and tuple(pos(t).values()) not in b.occupied()])
    jspot = r.choice([t for t in ('E5','E5','F5','F7','C6','D9') if t not in (wspot,gspot,tspot)])
    sspot = r.choice([t for t in ('F5','F5','E5','F7','C6','E9') if t not in (wspot,gspot,tspot,jspot)])
    places={W:(r.choice((3055,3060,3070,3095,3170,3220)),wspot,'l'),
            remote:(r.choice((3055,3060,3075,3110,3150,3250)),gspot,r.choice('llud')),
            third:(r.choice((3055,3070,3130,3160,3210)),tspot,r.choice('llllurd')),
            J:(r.choice(range(4640,5600,23)),jspot,'l'),S:(r.choice(range(5345,5600,11)),sspot,'r')}
    for u,at in ((B,6420),(T,6060),(L,6730)):
        places[u] = (at+r.choice((0,120,275,425,630,930)),r.choice(('E9','D9','F7','C6','F5')),r.choice('lllrud'))
    floor={W:r.choice(range(3380,3930,18)),remote:r.choice(range(3260,4340,19)),M:r.choice(range(3890,4970,17)),
           E:r.choice(range(3290,3620,12)),S:r.choice(range(5550,6090,12)),B:r.choice(range(6720,8320,22)),
           T:r.choice(range(6450,7930,21)),L:r.choice(range(7000,7900,22))}
    second={W:r.choice(range(5930,6830,19)),remote:r.choice(range(4790,6020,23)),M:r.choice(range(7400,8750,27)),
            S:r.choice(range(7310,8170,29)),E:0,B:0,T:0,L:0}
    if remote==N:
        floor[L]=r.choice(range(3590,4170,17))
        second[N]=0
    gap=r.choice((0,45,130,230))
    ehold=r.choice((0,0,0,410,457,500))
    bcut=r.choice((0,0,0,115,245))
    fixed=[]
    placed={}
    used=Counter()
    previous={}
    release={}
    normal=b.hostile.coroutines

    def add(a):
        fixed.append(a)
        b.actions[a['frame']].append(a)

    def tick():
        normal()
        f=b.frame
        if f%3:return
        for u,t in tuple(release.items()):
            if f>=t:
                if u in b.operators:add(out(f,u))
                del release[u]
        for u,(at,t,dr) in sorted(places.items(),key=lambda x:x[1][0]):
            if u in placed or u in b.operators or f<max(at,b.ready_at[u]):continue
            if u==J and not b.inventory.get(J):continue
            if tuple(pos(t).values()) in b.occupied():
                if u in (W,remote,third,J,S) or f<at+230:continue
                t=next((x for x in ('F7','E9','F5','D9','C6','E5','F11') if tuple(pos(x).values()) not in b.occupied()),None)
                if t is None:continue
            cost=40 if u==J else int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
            if cost<=b.dp:
                add(put(f,u,t,dr));placed[u]=f
                break
        for u,a in tuple(b.operators.items()):
            if u not in floor or f<(floor[u] if used[u]==0 else second[u]) or f-previous.get(u,-999)<max(155,gap):continue
            if u==N:
                if a.handler.mode is not None or a.handler.gauge.state.points<a.handler.gauge.state.cost:continue
                if a.handler.slot==2 and not b.targets(a,a.handler.cells[0]):continue
            elif not ready(a,f):continue
            add(cast(f,u));previous[u]=f;used[u]+=1
            if u==E and used[u]==1 and ehold:release[E]=f+ehold
            if u==B and bcut:add(cast(f+bcut,B))
    b.hostile.coroutines=tick
    d=b.run()
    dead={e['target'] for e in d['events'] if e['kind']=='enemy_killed'}
    sponsor=b.enemies.get(FLIERS)
    record=dict(i=i,root=name,k=d['kills'],f=d['through_frame'],stop=d['stop'],drop=FLIERS in dead,
                sponsor=round(sponsor.hp/2**32) if sponsor else 95000,six=sum(k.startswith(('w0-f5-','w0-f6-')) for k in dead),
                mid=sum(k.startswith('w0-f7-') for k in dead),late=sum(k.startswith('w0-f12-') for k in dead),
                hp=round(sum(e.hp for e in b.live.values())/2**32),alive=[a.uid for a in b.operators.values()])
    return record,plan(q,add=fixed)


if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);r=random.Random(tag);roots=sys.argv[4:];keep={}
    jobs=[(i,r.choice(roots),r.randrange(2**31)) for i in range(n)]
    with ProcessPoolExecutor(w) as pool,(here/f'doubleglobal-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as stream:
        for rec,q in pool.map(trial,jobs,chunksize=4):
            key=rec['root'],rec['drop'],rec['six'],rec['mid'],rec['late'],tuple(rec['alive'])
            score=rec['k'],rec['f'],-rec['sponsor'],-rec['hp']
            if score>keep.get(key,()) or rec['stop']=='stage_victory_projected':
                keep[key]=score
                (here/f'doubleglobal-{tag}-{rec["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
            print(json.dumps(rec),file=stream)
