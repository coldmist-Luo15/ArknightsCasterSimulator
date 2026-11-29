from concurrent.futures import ProcessPoolExecutor
import random
from endsearch import sample,here,sys,json

def work(job):
    return sample(*job)

if __name__=='__main__':
    cfg,count,workers,code=map(int,sys.argv[1:])
    rng=random.Random(code)
    possibilities=[]
    while len(possibilities)<count:
        j,s,e,keep=rng.choices([('F9','D9','F11',False),('E8','E9','F7',True),('F7','E9','F11',False)],
                                weights=[7,2,1])[0]
        if (j,s)==('F9','D9'):
            values=(rng.randrange(1,95,3),rng.randrange(35,176,5),rng.randrange(6939,7110,8),
                    rng.randrange(241,417,5),rng.randrange(7298,7650,8))
        else:
            values=(rng.randrange(1,100,4),rng.randrange(1,190,5),rng.randrange(6939,7350,8),
                    rng.randrange(241,441,5),rng.randrange(7298,7650,8))
        o=(j,s,e,*values,keep)
        if o not in possibilities:possibilities.append(o)
    with ProcessPoolExecutor(workers) as pool,(here/f'tune-{cfg}-{code}.jsonl').open('w',encoding='utf8',buffering=1) as out:
        for i,(r,q) in enumerate(pool.map(work,[(cfg,o) for o in possibilities],chunksize=5)):
            print(json.dumps(r,ensure_ascii=False),file=out)
            if r['f']>=8002 or r['k']>35 or r['stop']=='stage_victory_projected':
                n=f'tune-{cfg}-{code}-{i}'
                (here/(n+'-request.json')).write_text(json.dumps(q,ensure_ascii=False,indent=2),encoding='utf8')
                print(n,r['k'],r['f'],r['l'],flush=True)
    print('完成',len(possibilities),flush=True)
