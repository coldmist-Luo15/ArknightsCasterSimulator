from sponsor_window import *

if __name__=='__main__':
 n,w,tag=map(int,sys.argv[1:]);rng=random.Random(tag);jobs=[];best={}
 for i in range(n):
  bs,ms,clear=rng.choice(((1674068556,1579515129,3052),(833391439,602028003,3058),(938817957,2011755660,3070)))
  # F146, F158, etc. are video seconds. These input ranges use the HUD cost clock instead.
  mt='E9' if i%6 else 'D9';et='F7';wt='F11';j='E5';sc='F5'
  p=(wt,mt,et,rng.choice(('l','l','d','r','u')),rng.choice(range(3,110,6)),
     rng.choice(range(4,161,9)),rng.choice(range(55,228,9)),rng.choice(range(3660,4050,9)),
     rng.choice(range(3390,3575,8)),rng.choice((0,0,1,2)),rng.choice(range(4830,5005,9)),
     rng.choice((390,430,448,459,482,510)),j,rng.choice(range(5100,5400,15)),
     rng.choice(range(5346,5455,9)),sc,8120,7040,rng.choice(range(480,680,15)),7030)
  jobs.append((i,bs,ms,clear,p))
 with ProcessPoolExecutor(w) as pool,(here/f'moviewin-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as s:
  for r,v in pool.map(sim,jobs,chunksize=5):
   print(json.dumps(r),file=s)
   if not r['drop']:continue
   sig=(r['battle'],r['k'],r['six'],r['a2'],tuple(r['alive']));val=(r['f'],-r['drop'],r['dp'])
   if val>best.get(sig,()):
    best[sig]=val;(here/f'moviewin-{tag}-{r["i"]}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
 print('完成',n,len(best),flush=True)
