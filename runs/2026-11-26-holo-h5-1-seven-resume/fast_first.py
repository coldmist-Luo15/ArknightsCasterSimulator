from burst_first import *

if __name__=='__main__':
 n,w,bs,ms,tag,end=map(int,sys.argv[1:]);rng=random.Random(tag);ops=[];best={}
 for i in range(n):
  u=rng.choices((E,B,S),weights=(8,4,3))[0];v=rng.choices([a for a in (S,L,W,B,E,M) if a!=u],weights=[5 if a in (S,L) else 2 for a in (S,L,W,B,E,M) if a!=u])[0]
  z=rng.choice([a for a in (S,L,E,W,B,M,T) if a not in (u,v)])
  site=rng.choice(('E5','F5','F7','C6','E9','D9','F11'));q=rng.choices((None,'leader','emppnt_more_2','airforce_lazerd_2'),weights=(14,2,1,1))[0]
  start={E:271,S:361,B:422}[u]*(2 if q not in (None,'leader') else 1)+rng.choice((0,0,0,3,10,23,35,55))
  wait=rng.choice((0,0,0,0,160,213,240,260,285,310,330)) if u in (S,E) else rng.choice((32,37,42,48,66,79,95))
  params=(q,u.split('_')[-1],site,rng.choice(('r','l','u','d')),3,start,wait,rng.choice((0,50,70,91,118,145,195)) if u==B else 0,
     rng.choice((0,0,0,0,0,960,1050,1170,1285,1490)),v.split('_')[-1],rng.choice(tiles),rng.choice(('l','r','d','u')),rng.choice((550,670,735,780,840,900,965,1040)),rng.choice((0,0,40,100,220,320)),rng.choice((0,0,0,0,1590,1890,2290,2600)),
     z.split('_')[-1],rng.choice(tiles),rng.choice(('r','u','l','d')),rng.choice((1150,1280,1420,1550,1660,1820,2060)),rng.choice((0,0,60,140,260,320,450)),rng.choice((2,2,3)),rng.choice((1,3,3)),rng.choice((80,150,230)))
  ops.append((i,bs,ms,tag,params,'a',rng.choice(('X','X','Y')),end))
 with ProcessPoolExecutor(w) as pool,(here/f'fastopen-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as s:
  for r,v in pool.map(tryline,ops,chunksize=6):
   print(json.dumps(r),file=s);sig=(r['p'][0],r['p'][1],r['p'][9],r['p'][16],tuple(r['alive']),r['p'][2]);value=(r['f'],r['k'],-sum(r['early'].values()),r['dp'])
   if r['f']>=1100 and value>best.get(sig,()):
    best[sig]=value;name=f'fastopen-{tag}-{r["i"]}';(here/(name+'-request.json')).write_text(json.dumps(v,indent=2),encoding='utf8')
 print('完成',n,len(best),flush=True)
