"""Keep the surviving eastern caster and use the tile vacated by a cannon hit."""
from rolling import *
from experiment_rows import run_rows
cache=OrderedDict()

def apply(b,p):
    extra_ready,from_frame,north,south,default,policy,advance = p
    old=b.hostile.coroutines
    instructions=[];bought=False;activated=False
    cut={L,M}
    for frame in (9576,9876):
        b.actions[frame]=[a for a in b.actions[frame] if a['operator_id'] not in cut]
    focus_ids={'w0-f11-a9-n0','w0-f11-a10-n0','w0-f11-a6-n0','w0-f11-a7-n0','w0-f13-a4-n0'}
    def add(a):
        b.actions[a['frame']].append(a);instructions.append(a)
    def watch():
        nonlocal bought,activated
        old();f=b.frame
        if (f<from_frame or f%3) and f!=9576 and f!=9876:return
        mons=b.operators; existing=mons.get(L)
        if f>=from_frame and not bought and existing is None and b.ready_at[L]<=f and b.dp>=int(b.cards[L]['panel_attributes']['cost']*1.5):
            alt=None
            if T not in mons:alt=('D9',south)
            if M not in mons:alt=('E9',north)
            if alt is None and advance:
                for tile,dr in [('F7',default),('C6',default)]:
                    if tuple(pos(tile).values()) not in b.occupied() and f>=from_frame+advance:
                        alt=tile,dr;break
            if alt is None and f>=9576:
                alt=('E9','u')
                if M in mons:add(out(f,M))
            if alt:
                add(put(f,L,*alt));bought=True
        if existing and not activated and f>=max(from_frame,extra_ready) and ready(existing,f):
            rows=b.targets(existing,existing.handler.skill_cells)
            if policy=='wait' and f<10100 and not any(e.id in focus_ids for e in rows):return
            if policy=='primary' and f<10200 and (not rows or rows[0].id not in focus_ids):return
            add(cast(f,L));activated=True
    b.hostile.coroutines=watch
    return instructions

def sim(job):
    i,p,a,b=job;key=a,b
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=a,map_random_seed=b)
        if len(cache)>=4:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,9380)
    q,cp=cache[key];instructions=[]
    if cp.playable:
        btl=cp.node(q['actions'])
        if i:instructions=apply(btl,p)
        d=btl.run()
    else:d=cp.prefix_report
    if d['stop']=='stage_victory_projected' and i:
        kept=[e for e in q['actions'] if not(e['operator_id'] in (M,L) and e['frame'] in (9576,9876))]
        v=plan(dict(q,actions=kept),add=instructions)
        (here/f'salvage-{i}-{a}-{b}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],moved=instructions,
                loss=next(((e['target'],round(e['hp'])) for e in d['events'] if e['kind']=='enemy_escaped'),None))

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);rng=random.Random(tag);opts=[()]
    for d9 in 'ludr':
        for start in (9390,9490,9550,9576,9650):
            for policy in ('asap','wait'):
                opts.append((0,start,'u',d9,'r',policy,0))
    for _ in range(25):
        opts.append((rng.choice((0,9790,9876)),rng.choice((9400,9500,9560,9600)),rng.choice('uudd'),rng.choice('uldu'),
                     rng.choice('udr'),rng.choice(('asap','wait','primary')),rng.choice((0,0,30,70,120))))
    rows=[json.loads(l) for l in (here/'pairs-271354.jsonl').read_bytes().splitlines()]
    pool=[(x['battle'],x['map']) for x in rows if x['route']=='nov27-bait-clear-tail' and x['f']>=9470]
    rng.shuffle(pool)
    seeds=list(dict.fromkeys([(1727549616,1664913877),(296761114,1452984730),(589476853,1527080212),*pool[:n]]))
    run_rows(here/f'salvage-east-{tag}.jsonl',sim,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
