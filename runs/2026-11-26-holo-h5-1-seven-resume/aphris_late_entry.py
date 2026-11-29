"""Deploy the C6 beam after the middle cannon has moved beyond it."""
from aphris_straight_south import *

if __name__=='__main__':
    w,tag=map(int,sys.argv[1:]);r=random.Random(tag);opts=[()]
    for z in (root0,root1):
        for land in (8080,8220,8330,8430,8510):
            for charge in (160,215,290):
                for turn in (0,9500):
                    opts.append((z,land,land+charge,land+charge+35,turn,8640,8656,7940,7480,'u'))
    while len(opts)<83:
        z=r.choice((root0,root1));e=r.choice((7760,7900,8030,8200));f=r.choice((8120,8220,8310,8390,8480))
        opts.append((z,f,f+r.choice((170,190,235,275)),r.choice((0,8710,8850,8940)),
                     r.choice((0,0,9250,9390,9550,9700)),e+r.choice((230,310,420,490)),r.choice((8270,8380,8656,8780)),
                     e,r.choice((7340,7410,7480,7570)),r.choice('uud')))
    rows=[json.loads(l) for l in (here/'aphris-turn-271398.jsonl').read_bytes().splitlines() if l.endswith(b'}')]
    seeds=list(dict.fromkeys([(v['battle'],v['map']) for v in rows if v['i'] in (13,21) and v['drop']]))
    run_rows(here/f'aphris-late-{tag}.jsonl',solve,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
