"""Reposition the earned jammer and reschedule legal purchases around its drain."""
from rolling import *
from pinned_inputs import warm

cache = {}
def evaluate(job):
    i, root, ground, mute, target, place, row, col, wait, heal, sd = job
    r = random.Random(sd)
    key = root, ground, mute
    if key not in cache:
        changes = {}
        if ground: changes['token_build_b'] = 'token_build_a'
        if mute: changes['enemy_silenceImmue_a'] = 'enemy_silenceImmue_b'
        q = plan(load(root), runes=changes)
        cache[key] = q, Checkpoint(q, 4190)
    q, cp = cache[key]
    v = deepcopy(q)
    v['actions'] = [a for a in q['actions'] if a['frame'] < 4190]
    original = [a for a in q['actions'] if a['frame'] >= 4190 and a['operator_id'] != J]
    pending = [a.copy() for a in original]
    pending.append(put(place,J,chr(65+row)+str(col+1),'l'))
    pending.sort(key=lambda a:a['frame'])
    b = cp.node([]); tick = b.hostile.coroutines; done = set(); fixed = []; timers={}; once=set()
    def add(f,a):
        action = dict(a,frame=f)
        fixed.append(action); b.actions[f].append(action)
    def play():
        tick(); f=b.frame
        # Timed input takes precedence. Unaffordable cards can be paid on a later tick.
        for k,a in enumerate(pending):
            if k in done or a['frame']>f:continue
            u=a['operator_id']; age=f-a['frame']
            if 'row' in a:
                if age%5 or u in b.operators:continue
                tile=(a['row'],a['col'])
                if tile in b.occupied():
                    if age<wait or u==J:continue
                    available=[t for t in target if tuple(pos(t).values()) not in b.occupied()]
                    if not available:continue
                    a.update(pos(available[0]))
                cost=40 if u==J else int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
                if b.dp<cost or b.ready_at[u]>f or u==J and not b.inventory[u]:continue
                add(f,a);done.add(k)
                break
            elif a.get('kind')=='skill':
                op=b.operators.get(u)
                if op and (u==B or ready(op,f)) and (age==0 or age%5==0):
                    add(f,a);timers[u]=f;done.add(k)
                elif age>wait:done.add(k)
            elif age==0:
                add(f,a);done.add(k)
        if f<heal or f%9:return
        for u,a in tuple(b.operators.items()):
            if u in b.cards and f-timers.get(u,-999)>90 and ready(a,f):
                add(f,cast(f,u));timers[u]=f
        for u in (E,S,L,B,M,W,T):
            if u in b.operators or u in once or f<b.ready_at[u]:continue
            cost=int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
            if b.dp<cost:continue
            tile=next((t for t in target if tuple(pos(t).values()) not in b.occupied()),None)
            if tile:
                add(f,put(f,u,tile,r.choice('llrud')));once.add(u);break
    b.hostile.coroutines=play;d=b.run(); es=d['events']
    leak=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),('',0))
    rec=dict(i=i,root=root,g=ground,m=mute,t=[row,col],at=place,k=d['kills'],f=d['through_frame'],stop=d['stop'],loss=leak,h=round(sum(x.hp for x in b.live.values())/2**32)+leak[1],j=next((e['frame'] for e in es if e['kind']=='deploy' and e['operator_id']==J),0))
    return rec,plan(v,add=fixed)

if __name__=='__main__':
    warm()
    n,w,tag=map(int,sys.argv[1:4]);root=sys.argv[4];r=random.Random(tag);jobs=[];best={}
    q=plan(load(root),runes={'token_build_b':'token_build_a'});scene=RecalBattle(tables,q)
    spots=[(row,col) for row in range(scene.rows) for col in range(scene.cols) if scene.scene.tile(row,col)['buildableType'] in scene.scene.recal.token_cards[J]['buildable']]
    for i in range(n):
        g=r.random()<.72;m=r.random()<.49
        high=[tuple(pos(t).values()) for t in tiles]
        options=[s for s in spots if s not in high] if g else high
        weights=[1+5*(2<=col<=8 and 1<=row<=5) for row,col in options]
        row,col=r.choices(options,weights=weights)[0]
        start=r.choice((4180,4260,4630,4920,5200,5436,5436,5760,6100,6440,6950,7380,7940))+r.randint(-35,35)
        jobs.append((i,root,g,m,r.sample(list(tiles),len(tiles)),max(4190,start),row,col,r.choice((35,130,310,600)),r.choice((8500,9000,9420,9800,10100)),r.getrandbits(30)))
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'device-field-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as out:
        for v,q in pool.map(evaluate,jobs,chunksize=3):
            print(json.dumps(v),file=out);key=v['g'],v['m'],v['k'];score=(v['f'],-v['h'])
            if score>best.get(key,()) or v['stop']=='stage_victory_projected':
                best[key]=score
                (here/f'device-field-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
