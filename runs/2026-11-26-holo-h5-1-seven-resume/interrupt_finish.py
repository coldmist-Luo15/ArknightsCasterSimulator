"""Time Marcille's final chant against the northern artillery's first telegraph."""
from rolling import *
from pinned_inputs import warm

cache = {}
north = 'w0-f11-a7-n0'

def play(job):
    index, root, seed = job
    rng = random.Random(seed)
    if root not in cache:
        q = load(root)
        cache[root] = q, Checkpoint(q, 7800)
    q, cp = cache[root]
    first = rng.choice((7840,7880,7902,7902,7940,7980))
    release = rng.choice((8050,8090,8121,8160,8210,8271,8290,8320))
    ideal = rng.choice((8934,8946,8950,8955,8959,8970,9001,9050,9100,9150))
    final = ideal - 467 + rng.randrange(-18,19)
    moves = [cast(first,B),cast(release,B),cast(final,B)]
    if rng.random() < .36:
        short_start = rng.choice((8370,8420,8450,8480,8510))
        moves = [cast(first,B),cast(release,B),cast(short_start,B),cast(ideal-rng.randrange(12,23),B)]
        moves.append(cast(ideal+rng.randrange(110,280),B))
    if rng.random() < .43:
        shift_u = rng.choice((E,T,L,S,W,M))
        shift = rng.choice((-100,-50,-25,-8,12,35,62,112))
    else:
        shift_u,shift = None,0
    kept = []
    for a in q['actions']:
        u,f,k = a['operator_id'],a['frame'],a.get('kind','put')
        if u == B and f >= 7800 and k == 'skill':
            continue
        if u == shift_u and f >= 8350 and k == 'skill':
            a = dict(a,frame=f+shift)
        kept.append(a)
    v = plan(dict(q,actions=kept),add=moves)
    b = cp.node(v['actions'])
    d = b.run()
    es = d['events']
    lock = next((e['frame'] for e in es if e['kind']=='enemy_attack_start' and e['source']==north),0)
    stun = [e['frame'] for e in es if e['kind']=='shard_stun' and e['target']==north]
    loss = next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),('',0))
    hp = round(sum(e.hp for e in b.live.values()) / 2**32)+loss[1]
    last_s = next((e['frame'] for e in es if e['kind']=='operator_defeated' and e['operator_id']==S and e['frame']>7800),d['through_frame'])
    rec = dict(i=index,k=d['kills'],f=d['through_frame'],stop=d['stop'],unresolved=d['combat_unresolved'],life=d['remaining_life'],h=hp,loss=loss,
               root=root,lock=lock,stun=stun[:1],interrupted=any(lock<=f<lock+10 for f in stun),snow=last_s)
    return rec,v

if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]); roots=sys.argv[4:]
    rng=random.Random(tag); best={}
    jobs=[(i,rng.choice(roots),rng.getrandbits(30)) for i in range(n)]
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'interrupt-finish-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(play,jobs,chunksize=4):
            print(json.dumps(v),file=log)
            key=v['root'],v['k'],v['interrupted']
            metrics=((v['f'],-v['h']),(-v['h'],v['f']),(v['snow'],-v['h']))
            if v['stop']=='stage_victory_projected' or any(x>best.get((key,j),()) for j,x in enumerate(metrics)):
                (here/f'interrupt-finish-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,m in enumerate(metrics):best[key,j]=max(m,best.get((key,j),()))
