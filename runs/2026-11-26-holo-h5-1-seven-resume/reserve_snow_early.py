"""Cycle out Snow as soon as the first drone crossing is safe so she can return before the last ground wave."""
from late_reserve_slot import *

if __name__=='__main__':
    w,tag=map(int,sys.argv[1:]);opts=[()]
    for leave in (6030,6110,6190,6310,6440,6560):
        for tail,heading in [('F5','r'),('E5','d'),('F7','r'),('C6','u')]:
            for w3 in (8940,9031):
                opts.append((S,leave,leave+3680,tail,heading,180,w3,9550,0))
    rows=[json.loads(l) for l in (here/'pairs-271354.jsonl').read_bytes().splitlines()]
    pool=[(x['battle'],x['map']) for x in rows if x['route']=='nov27-bait-clear-tail' and x['f']>=9250]
    random.Random(tag).shuffle(pool)
    seeds=list(dict.fromkeys([(299196511,1672095373),(499045565,1816409424),(1727549616,1664913877),*pool[:15]]))
    run_rows(here/f'reserve-snow-{tag}.jsonl',evaluate,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
