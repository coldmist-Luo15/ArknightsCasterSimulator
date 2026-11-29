"""Test the opening with Saint Pramanix staying on E5 after her first skill."""
from rolling import *

cache = {}


def evaluate(job):
    index, root, seed = job
    rng = random.Random(seed)
    if root not in cache:
        request = load(root)
        cache[root] = request, Checkpoint(request, 1665)
    request, checkpoint = cache[root]
    removed = {a['frame'] for a in request['actions'] if a['frame'] >= 1665 and
               (a['operator_id'] in (S, T, J) or a['frame'] > 3054)}
    q = plan(request, drop=removed)
    battle = checkpoint.node(q['actions'], end=4100)
    actions = []
    placed = {}
    casted = Counter()
    current = battle.hostile.coroutines
    opening = rng.choice(('C6', 'F11', 'D9', 'E9'))
    direction = rng.choice(('l','l','u','d','r'))
    withdraw = rng.choice((0, 2700, 2890, 3048, 3150))
    buy = rng.choice((1850, 1938, 2020, 2110, 2230))
    snow_times = [rng.choice(range(2720,3360,16)), rng.choice(range(4900,5560,20)),
                  rng.choice(range(7300,7960,22)), 9630]
    press = rng.choice(range(2170,2640,16))
    wolf = 'F11' if opening != 'F11' or withdraw else 'E9'
    most = 'D9' if opening != 'D9' or withdraw else 'F7'
    eyja = next(t for t in ('E9','F7','D9','F5') if t not in (wolf, most) and (t!=opening or withdraw))
    late_schedules = {W:(3069,wolf,'l'),M:(3183,most,'l'),E:(3063,eyja,'l')}

    def add(a):
        actions.append(a)
        battle.actions[a['frame']].append(a)

    def place(u, min_frame, tile, dr):
        if u in placed or u in battle.operators or f < max(min_frame,battle.ready_at[u]):return
        cost=int(battle.cards[u]['panel_attributes']['cost']*(1+.5*min(2,battle.paid_count[u])))
        if battle.dp >= cost and tuple(pos(tile).values()) not in battle.occupied():
            add(put(f,u,tile,dr))
            placed[u] = f

    f = 0
    def tick():
        nonlocal f
        current()
        f = battle.frame
        if f%3:return
        if f<2700:place(T,buy,opening,direction)
        if withdraw and f >= withdraw and T in battle.operators and 'ret' not in placed:
            add(out(f,T))
            placed['ret']=f
        if f>=3055:
            for u, setup in sorted(late_schedules.items(),key=lambda e:e[1][0]):
                place(u,*setup)
        buttons = {S:snow_times,T:[press],W:[3567],E:[3399],M:[4560]}
        for u,times in buttons.items():
            a = battle.operators.get(u)
            if a and casted[u]<len(times) and f >= times[casted[u]] and ready(a,f):
                add(cast(f,u))
                casted[u]+=1

    battle.hostile.coroutines=tick
    d=battle.run()
    enemies = {e['target'] for e in d['events'] if e['kind']=='enemy_killed'}
    rec=dict(i=index,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],first=sum(key.startswith(('w0-f0-','w0-f1-','w0-f2-','w0-f3-')) for key in enemies),
             h=round(sum(e.hp for e in battle.live.values())/2**32),actors=list(battle.operators),
             dp=battle.dp,tile=opening,casts=dict(casted))
    return rec, plan(q,add=actions)


if __name__=='__main__':
    n,workers,tag=map(int,sys.argv[1:4])
    roots=sys.argv[4:]
    rng=random.Random(tag)
    jobs=[(i,rng.choice(roots),rng.randrange(2**31)) for i in range(n)]
    keep={}
    with ProcessPoolExecutor(workers) as pool,(here/f'snowstays-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as stream:
        for rec,q in pool.map(evaluate,jobs,chunksize=4):
            print(json.dumps(rec),file=stream)
            sig=(rec['root'],rec['tile'],tuple(rec['actors']),rec['first'])
            score=rec['k'],rec['f'],-rec['h'],rec['dp']
            if score>keep.get(sig,()):
                keep[sig]=score
                (here/f'snowstays-{tag}-{rec["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
