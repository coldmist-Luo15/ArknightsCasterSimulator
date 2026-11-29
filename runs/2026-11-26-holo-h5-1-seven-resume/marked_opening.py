"""When the opening artillery has marked Logos, refund him and cover the sponsor with Volcano."""
from rolling import *
from experiment_rows import run_rows

cache = OrderedDict()
gun_id = 'w0-f0-a9-n0'
sponsor = 'w0-f4-a0-n0'


def apply_rescue(b, p):
    tile, facing, touchdown, burst, remove, wolf, most = p
    original = b.hostile.coroutines
    active = []

    def watch():
        original()
        f = b.frame
        if active or not 2700 < f <= 2899:
            return
        if not any(e.id == gun_id and center == (5,6) and end - f <= 85
                   for end,e,center,atk,profile in b.hostile.shells):
            return
        active.append(f)
        for n in (2899,2953,3152,3296):
            b.actions[n] = [a for a in b.actions[n] if a['operator_id'] not in (E,W,M)]
        b.actions[f].append(out(f,L))
        for a in (put(touchdown,E,tile,facing),put(wolf,W,'F11','l'),put(most,M,'E9','l'),
                  cast(burst,E),out(remove,E)):
            b.actions[a['frame']].append(a)
        for n in range(wolf+160,3441,10):
            b.actions[n].append(cast(n,W))
        for n in range(burst+10,burst+131,10):
            b.actions[n].append(cast(n,E))
    b.hostile.coroutines = watch
    return active


def sim(job):
    i,p,war,nav = job
    if (war,nav) not in cache:
        q=load('nov27-bait-clear-tail')
        q.update(battle_random_seed=war,map_random_seed=nav)
        if len(cache)>=4:cache.popitem(last=False)
        cache[war,nav]=q,Checkpoint(q,2695)
    q,cp=cache[war,nav]
    b=cp.node(q['actions'],end=5399)
    acted=apply_rescue(b,p) if p else []
    d=b.run();es=d['events'];killed={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None)
    return dict(i=i,params=p,battle=war,map=nav,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                sponsor=killed.get(sponsor),health=round(b.enemies[sponsor].hp/2**32) if sponsor in b.enemies else None,
                gun=killed.get(gun_id),acted=acted,loss=loss,
                attacks=sum(e.get('damage',0) for e in es if e.get('target')==sponsor and e.get('operator_id')==E),
                wolf=W in b.operators,most=M in b.operators,dp=b.dp)


if __name__=='__main__':
    w,tag,num,settings=map(int,sys.argv[1:5])
    rows=[json.loads(l) for l in (here/'guard-probability-271331.jsonl').read_bytes().splitlines()]
    seeds=[(v['battle'],v['map']) for v in rows if v['i']==0 and any(f<=2894 and u==L for f,u in v['shots'])]
    seeds=seeds[:num]
    rng=random.Random(tag);opts=[()]
    for tile,face in [('F7','r'),('E5','r'),('D9','u')]:
        opts.append((tile,face,3030,3780,4250,3060,3296))
    while len(opts)<settings:
        tile,face=rng.choice([('F7','r'),('F7','r'),('E5','r'),('D9','u'),('D9','l'),('F5','r')])
        p=(tile,face,rng.choice((3010,3040,3058,3090,3130,3190,3260,3300)),
           rng.choice((3460,3550,3650,3730,3780,3870,3940,4010)),rng.choice((4100,4200,4280,4350)),
           rng.choice((2980,3030,3070,3100,3152)),rng.choice((3296,3350,3405,3450,3500)))
        if p not in opts:opts.append(p)
    jobs=[(i,p,war,nav) for war,nav in seeds for i,p in enumerate(opts)]
    run_rows(here/f'marked-opening-{tag}.jsonl',sim,jobs,w)
