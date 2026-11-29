"""Trade Mostima's map-wide slow for her alternate range and SP recovery on the east."""
from sponsor_window import *
from arkengine.caster_catalog import caster_loadout_options, pick_caster

if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);r=random.Random(tag);jobs=[];best={}
    module=pick_caster(caster_loadout_options(tables),M,3,branch='SPC-X')['module']
    for i in range(n):
        bs,ms,clear=r.choice(((1674068556,1579515129,3052),(833391439,602028003,3058),(938817957,2011755660,3070)))
        wt='F11';mt=r.choices(('E9','D9','F7','F5'),weights=(6,6,3,1))[0]
        et=r.choice([t for t in ('F7','F7','E9','E9','C6','D9','F5') if t!=mt])
        jt=r.choice([t for t in ('E5','E5','F5','F7','C6') if t!=mt])
        ss=r.choice([t for t in ('F5','F5','E5','F7','C6') if t not in (jt,mt)])
        p=(wt,mt,et,r.choice('lludr'),r.choice((3,8,16,37,85,120)),r.choice((4,12,25,65,120,145)),r.choice((3,7,15,45,120)),
           r.choice(range(3310,3810,13)),r.choice(range(3210,3650,11)),r.choice((0,0,1,2)),r.choice(range(3720,4910,19)),
           r.choice((310,410,448,457,525,615)),jt,r.choice(range(4620,5490,17)),r.choice(range(5346,5520,12)),ss,
           r.choice(range(6063,6680,27)),r.choice(range(6420,6920,27)),r.choice(range(185,590,13)),14000)
        jobs.append((i,bs,ms,clear,p,W,module))
    with ProcessPoolExecutor(w) as pool, (here/f'mostrecovery-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for rec,q in pool.map(sim,jobs,chunksize=4):
            if not rec:continue
            key=(rec['battle'],rec['k'],bool(rec['drop']),rec['six'],tuple(rec['alive']))
            score=rec['f'],-rec['sponsor'],rec['dp']
            if score>best.get(key,()) or rec['stop']=='stage_victory_projected':
                best[key]=score;(here/f'mostrecovery-{tag}-{rec["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
            print(json.dumps(rec),file=log)
