"""Test Goldenglow alongside Lappland, using the stronger opening's other five schedules."""
from rolling import *
from pinned_inputs import warm
from arkengine.caster_drone_chain_mystic import GG

cache={}
def trial(job):
    i,root,replaced,seed=job
    rng=random.Random(seed)
    cut=1820 if replaced==T else 3005
    key=root,replaced
    if key not in cache:
        q=plan(load(root),squad={replaced:dict(operator_id=GG,skill=3,module='X')})
        q['actions']=[a for a in q['actions'] if a['operator_id']!=replaced]
        cache[key]=q,Checkpoint(q,cut)
    q,cp=cache[key]
    b=cp.node(q['actions']);tick=b.hostile.coroutines;ops=[];bought=[];used=[];settled=False
    first= rng.choice((1840,1938,2080,2190,2310)) if replaced==T else rng.choice((3040,3153,3350,3650,4150,4700,5400,6400,7300))
    tile=rng.choices(tiles,weights=(5,2,8,2,3,2,1) if replaced==T else (8,4,1,2,6,3,1))[0]
    facing=rng.choice('lrud')
    release=rng.choice((0,0,0,2520,2700,2880,3050,3300,4000)) if replaced==T else rng.choice((0,0,0,3816,4100,4400,4653,5040,5400))
    wait=rng.choice((0,0,30,105,180,300))
    second=rng.choice((6200,7000,7650,8100,8420,8760,9200,9650,10020))
    tile2=rng.choice(tiles);facing2=rng.choice('lrud')
    def add(a):
        ops.append(a);b.actions[a['frame']].append(a)
    def watch():
        nonlocal settled
        tick();f=b.frame
        if f%3:return
        gg=b.operators.get(GG)
        if gg:
            if not settled and release and f>=release and f>bought[0]+150:
                add(out(f,GG));settled=True;return
            if ready(gg,f) and f-bought[-1]>=wait and (not used or f-used[-1]>135):
                add(cast(f,GG));used.append(f)
            return
        if len(bought)>=2:return
        want,cell,head=(first,tile,facing) if not bought else (second,tile2,facing2)
        if f<max(want,b.ready_at[GG]) or tuple(pos(cell).values()) in b.occupied():return
        price=int(b.cards[GG]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[GG])))
        if b.dp>=price:
            add(put(f,GG,cell,head));bought.append(f)
            if len(bought)==2:settled=True
    b.hostile.coroutines=watch;d=b.run();es=d['events']
    leak=next(((a['target'],round(a['hp'])) for a in es if a['kind']=='enemy_escaped'),('',0))
    rec=dict(i=i,root=root,slot=replaced,k=d['kills'],f=d['through_frame'],stop=d['stop'],unresolved=d['combat_unresolved'],life=d['remaining_life'],
             h=round(sum(e.hp for e in b.live.values())/2**32)+leak[1],leak=leak,drop=next((a['frame'] for a in es if a['kind']=='token_gained'),None),put=bought,uses=used)
    return rec,plan(q,add=ops)

if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];rng=random.Random(tag);best={}
    jobs=[(i,rng.choice(roots),rng.choice((T,E)),rng.getrandbits(30)) for i in range(n)]
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'remote-support-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(trial,jobs,chunksize=3):
            print(json.dumps(v),file=log)
            key=v['root'],v['slot'],bool(v['drop']),len(v['uses']),len(v['put'])
            ranks=((v['k'],v['f']),(v['f'],-v['h']),(-v['h'],v['k']))
            if v['stop']=='stage_victory_projected' or any(x>best.get((key,j),()) for j,x in enumerate(ranks)):
                (here/f'remote-support-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,x in enumerate(ranks):best[key,j]=max(x,best.get((key,j),()))
