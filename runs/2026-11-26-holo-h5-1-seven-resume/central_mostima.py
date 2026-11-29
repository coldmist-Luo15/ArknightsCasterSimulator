from sponsor_window import *

if __name__=='__main__':
 n,w,tag=map(int,sys.argv[1:]);rng=random.Random(tag);jobs=[];best={}
 for i in range(n):
  bs,ms,clear=rng.choice(((1674068556,1579515129,3052),(1674068556,1579515129,3052),(833391439,602028003,3058)))
  wt,mt,et=rng.choices((('F11','F7','E9'),('F11','F7','D9'),('F11','F5','E9'),('F11','E5','F7'),
            ('F11','C6','E9'),('F11','F7','F5'),('D9','F7','E9'),('E9','F7','F11')),weights=(12,5,4,3,2,3,3,3))[0]
  jt=rng.choice([j for j in ('E5','E5','F5','F7','E9','D9') if j not in (wt,mt)])
  st=rng.choice([j for j in ('F5','F5','F7','E9','D9','F11','E5') if j not in (wt,mt,jt)])
  p=(wt,mt,et,rng.choice(('l','l','l','d','r','u')),rng.choice((8,13,17,26,35,60,85)),
    rng.choice((6,16,56,90,130,160)),rng.choice((4,8,10,34,70)),rng.choice(range(3260,3790,12)),rng.choice(range(3270,3600,12)),
    rng.choice((0,0,1,2)),rng.choice(range(3820,4900,23)),rng.choice((320,410,455,510)),jt,rng.choice(range(4310,5320,25)),
    rng.choice(range(5346,5480,15)),st,6100,6450,rng.choice(range(205,560,21)),7030)
  jobs.append((i,bs,ms,clear,p))
 with ProcessPoolExecutor(w) as pool,(here/f'centerma-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as s:
  for r,v in pool.map(sim,jobs,chunksize=5):
   print(json.dumps(r),file=s)
   if not r['drop']:continue
   sig=(r['battle'],tuple(r['p'][:3]),r['k'],r['six'],tuple(r['alive']))
   val=(r['f'],-r['drop'],r['dp'])
   if val>best.get(sig,()):
    best[sig]=val;(here/f'centerma-{tag}-{r["i"]}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
 print('完成',n,len(best),flush=True)
