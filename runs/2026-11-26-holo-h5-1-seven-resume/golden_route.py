from sponsor_window import *
from arkengine.caster_drone_chain_mystic import GG

if __name__=='__main__':
 n,w,tag=map(int,sys.argv[1:]);rng=random.Random(tag);jobs=[];best={}
 for i in range(n):
  bs,ms,clear=rng.choices(((1674068556,1579515129,3052),(833391439,602028003,3058),(938817957,2011755660,3070)),weights=(4,2,2))[0]
  m=rng.choice(('F7','F7','D9','E9','E9','F11'))
  e=rng.choice([t for t in ('E9','E9','F7','D9','F11','F5') if t!=m])
  g=rng.choice([t for t in ('F11','F11','E9','D9','F7','F5','C6') if t not in (m,e)])
  p=(g,m,e,rng.choice(('l','l','d','u','r')),rng.choice(range(3,195,9)),rng.choice(range(3,180,9)),rng.choice(range(3,171,6)),
     rng.choice(range(3350,4370,17)),rng.choice(range(3280,3750,11)),rng.choice((0,0,1,2)),rng.choice(range(3870,4810,22)),
     rng.choice((235,310,400,449,480,535,640)),rng.choice(('E5','E5','F7','C6','D9')),rng.choice(range(4690,5560,32)),
     rng.choice(range(5346,5640,21)),rng.choice(('F5','F5','E5','F7')),rng.choice((6063,6220,6400,6570)),max(clear+3370,6470),rng.choice(range(275,610,23)),7050)
  jobs.append((i,bs,ms,clear,p,GG))
 with ProcessPoolExecutor(w) as pool,(here/f'goldsearch-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as s:
  for r,v in pool.map(sim,jobs,chunksize=4):
   if not r:continue
   print(json.dumps(r),file=s)
   sig=(r['battle'],r['six'],r['ground'],r['a2'],bool(r['drop']),tuple(r['alive']));val=(r['k'],r['f'],-r['sponsor'],r['dp'])
   if val>best.get(sig,()):
    best[sig]=val;(here/f'goldsearch-{tag}-{r["i"]}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
 print('完成',len(jobs),len(best),flush=True)
