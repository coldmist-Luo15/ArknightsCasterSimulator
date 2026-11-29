from study import *
from concurrent.futures import ProcessPoolExecutor
import random

def rerun(job):
 i,root,bs,ms,end=job;q=load(root);q.update(battle_random_seed=bs,map_random_seed=ms,end_frame=end)
 b=RecalBattle(tables,q);d=b.run();es=d['events'];k={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
 cannon='w0-f0-a9-n0';early={e.id:round(e.hp/2**32) for e in b.live.values() if e.id.startswith(('w0-f0-','w0-f1-','w0-f2-','w0-f3-'))}
 r=dict(i=i,root=root,battle=bs,map=ms,k=d['kills'],f=d['through_frame'],stop=d['stop'],kc=k.get(cannon),drop=k.get('w0-f4-a0-n0'),early=early,
  alive=list(b.operators),dp=d['dp'],six=sum(x.startswith(('w0-f5-','w0-f6-')) for x in k),deaths=[(e['frame'],e['operator_id']) for e in es if e['kind']=='operator_defeated'])
 return r
if __name__=='__main__':
 n,w,tag,end=map(int,sys.argv[1:5]);roots=sys.argv[5:];rng=random.Random(tag)
 seeds=[(rng.randrange(2**31),rng.randrange(2**31)) for _ in range(n)]
 jobs=[(i,root,bs,ms,end) for i,(bs,ms) in enumerate(seeds) for root in roots]
 with ProcessPoolExecutor(w) as pool,(here/f'earlyseeds-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as s:
  for r in pool.map(rerun,jobs,chunksize=2):print(json.dumps(r),file=s)
 print('完成',len(jobs),flush=True)
