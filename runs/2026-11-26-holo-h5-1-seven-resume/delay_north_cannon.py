"""Hold Snow's ten-second attraction until it overlaps the cannon's approach and keeps the jammer alive."""
from rolling import *
from experiment_rows import run_rows
cache=OrderedDict()

def change(q,p):
    snow,ewait,wolf,mantra,most,shift=p
    edited=[]
    for a in q['actions']:
        f,u=a['frame'],a['operator_id']
        if u==S and f==8637:a=cast(snow,S)
        if u==E and f==8473 and shift:a=put(shift,E,'C6','l')
        if u==E and f==8708:a=cast(ewait,E)
        if u==W and f==9031:a=cast(wolf,W)
        if u==T and f==9550:a=cast(mantra,T)
        if u==M and f==8656:a=cast(most,M)
        edited.append(a)
    for f,u in ((ewait,E),(wolf,W),(mantra,T),(most,M)):
        edited.extend(cast(f+d,u) for d in (10,23,37,57,82,118))
    return plan(dict(q,actions=edited))

def sim(job):
    i,p,war,nav=job;key=war,nav
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=war,map_random_seed=nav)
        if len(cache)>=4:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,7810)
    q,cp=cache[key];v=change(q,p) if i else q
    if cp.playable:d=cp.node(v['actions']).run()
    else:d=cp.prefix_report
    es=d['events'];deaths={e['operator_id']:e['frame'] for e in es if e['kind']=='operator_defeated' and e['frame']>5000}
    kills={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    if i and d['stop']=='stage_victory_projected':
        (here/f'delay-north-{i}-{war}-{nav}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
    return dict(i=i,params=p,battle=war,map=nav,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                north=kills.get('w0-f11-a7-n0'),device=deaths.get(J),snow=deaths.get(S),mantra=deaths.get(T),
                loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None))

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);rg=random.Random(tag);opts=[()]
    for snow in (8640,8750,8800,8840,8870,8895,8910,8930,8940,8950):
        for ey in (8708,8835):
            opts.append((snow,ey,9031,9550,8656,0))
    while len(opts)<56:
        opts.append((rg.randrange(8760,8954,7),rg.choice((8660,8708,8760,8845,8920)),rg.choice((8990,9031,9060,9100,9170)),
                     rg.choice((9540,9550,9590)),rg.choice((8215,8340,8470,8570,8656,8710)),rg.choice((0,0,8000,8100,8250,8390))))
    rows=[json.loads(l) for l in (here/'pairs-271354.jsonl').read_bytes().splitlines()]
    pool=[(x['battle'],x['map']) for x in rows if x['route']=='nov27-bait-clear-tail' and x['f']>=8500]
    rg.shuffle(pool);seeds=list(dict.fromkeys([(1727549616,1664913877),(299196511,1672095373),(304125712,365853692),*pool[:n]]))
    run_rows(here/f'delay-north-{tag}.jsonl',sim,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
