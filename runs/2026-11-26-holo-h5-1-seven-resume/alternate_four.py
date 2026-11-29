"""Try a different fourth caster or Logos skill while retaining the three late burst cards."""
from rolling import *
memo={}
def test(job):
 i,bs,ms,kind,seed=job;rng=random.Random(seed);key=bs,ms,kind
 if key not in memo:
  q=load('four-available');q.update(battle_random_seed=bs,map_random_seed=ms)
  changes={T:dict(operator_id=N,skill=2,module='X')} if kind=='noT' else ({L:dict(operator_id=N,skill=2,module='X')} if kind=='noL' else {L:dict(operator_id=L,skill=3,module='D')})
  q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>=900],squad=changes);memo[key]=q,Checkpoint(q,900)
 q,cp=memo[key];b=cp.node(q['actions'],end=3460);tick=b.hostile.coroutines;extra=[];placed={};steps=Counter();seen={};last={}
 order=([L,B,N] if kind=='noT' else ([N,B,T] if kind=='noL' else [L,B,T]))
 if rng.random()<.25:order[0],order[2]=order[2],order[0]
 if rng.random()<.14:order[1],order[2]=order[2],order[1]
 spots={L:rng.choice((('F7','r'),('F7','r'),('F7','d'),('F7','l'),('C6','u'),('F5','d'))),
   B:rng.choice((('F5','r'),('F5','r'),('F5','d'),('E5','d'),('F7','l'),('C6','u'))),
   T:rng.choice((('E5','l'),('E5','l'),('F7','d'),('F5','d'),('C6','u'))),
   N:rng.choice((('E5','l'),('E5','d'),('F7','d'),('F7','l'),('C6','u'),('F5','d'),('E5','r')))}
 taken=set()
 for u in order:
  t,dr=spots[u]
  if t in taken or u==order[0] and t=='E5':
   t=rng.choice([t for t in ('C6','F5','F7','D9','E9','E5') if t not in taken and (u!=order[0] or t!='E5')]);dr=rng.choice(('l','r','u','d'));spots[u]=t,dr
  taken.add(t)
 place_after=[rng.choice((925,934,936,942,950,965)),rng.choice((1450,1530,1580,1650,1662,1690)),rng.choice((1810,1850,1900,1938,1970,2040,2090))]
 stbye=rng.choice((1610,1640,1664,1670,1675,1700,1740,1780))
 press={L:rng.choice(range(1200 if kind!='L3' else 1390,1820,20)),T:rng.choice(range(2140,2510,19)),B:rng.choice(range(1740,2230,15))}
 long2=rng.choice(range(2480,3030,25));bf=rng.choice((0,0,0,85,165,240,310,365,410));bx=rng.choice((0,0,0,100,200,330))
 goals=rng.choice(('any','any','fresh','big'));np=rng.choice((20,55,100,150,185,245));nstart=rng.choice((930,1150,1450,1750,1950,2110,2300,2440))
 exits={N:rng.choice((0,0,0,2440,2570,2690,2810,2920,3040)),T:rng.choice((0,2550,2650,2700,2810,3000)),B:0,L:0};sold=set()
 def add(a):b.actions[a['frame']].append(a);extra.append(a)
 def clock():
  tick();f=b.frame
  if f%3:return
  if f>=stbye and S not in sold and S in b.operators:add(out(f,S));sold.add(S)
  for u in order:
   if u in b.operators and u not in sold and exits[u] and f>=exits[u]:add(out(f,u));sold.add(u)
  for n,u in enumerate(order):
   if u in placed:continue
   if f<place_after[n] or any(x not in placed for x in order[:n]):break
   t,dr=spots[u];xy=pos(t)
   if (xy['row'],xy['col']) in b.occupied() or b.dp<int(b.cards[u]['panel_attributes']['cost']):break
   add(put(f,u,t,dr));placed[u]=f;break
  for u,a in tuple(b.operators.items()):
   if u==S or u in sold or u not in placed:continue
   if u==N:
    h=a.handler
    if f<max(nstart,last.get(u,-1000)+np) or h.mode is not None or h.gauge.state.points<h.gauge.state.cost:continue
    ts=b.targets(a,h.cells[0])
    if not ts:continue
    t=ts[0]
    if goals=='big' and not(t.key.endswith(('emppnt_2','frostd','tyokai_2')) or h.gauge.state.points>=h.gauge.state.maximum):continue
    if goals=='fresh' and getattr(getattr(t,'wolf_fear',None),'buffs',{}):continue
   else:
    if f<(press[u] if not steps[u] else long2) or f-last.get(u,-999)<110 or not ready(a,f):continue
   add(cast(f,u));steps[u]+=1;last[u]=f
   if u==B:
    dt=bf if steps[u]==1 else bx
    if dt:add(cast(f+dt,B))
 b.hostile.coroutines=clock;d=b.run();es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
 early={e.id:round(e.hp/2**32) for e in b.live.values() if e.id.startswith(('w0-f0-','w0-f1-','w0-f2-','w0-f3-'))}
 r=dict(i=i,battle=bs,map=ms,kind=kind,stop=d['stop'],k=d['kills'],f=d['through_frame'],dp=d['dp'],early=early,
  last=max((v for k,v in dead.items() if k.startswith(('w0-f0-','w0-f1-','w0-f2-','w0-f3-'))),default=0),kc=dead.get('w0-f0-a9-n0'),
  alive=[a.uid for a in b.operators.values()],deaths=[(e['frame'],e['operator_id'].split('_')[-1]) for e in es if e['kind']=='operator_defeated'])
 return r,plan(q,add=extra)
if __name__=='__main__':
 n,w,tag=map(int,sys.argv[1:4]);rng=random.Random(tag);opts=[];best={}
 for i in range(n):
  bs,ms=rng.choice(((1674068556,1579515129),(833391439,602028003),(0,0)))
  opts.append((i,bs,ms,rng.choices(('noT','noL','L3'),weights=(4,2,5))[0],rng.randrange(2**31)))
 with ProcessPoolExecutor(w) as pool,(here/f'altfour-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as s:
  for r,v in pool.map(test,opts,chunksize=4):
   print(json.dumps(r),file=s)
   if r['f']<3150:continue
   sig=(r['kind'],r['battle'],r['k'],tuple(r['alive']));val=(-sum(r['early'].values()),-r['last'],r['dp'])
   if val>best.get(sig,()):
    best[sig]=val;(here/f'altfour-{tag}-{r["i"]}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
 print('完成',n,len(best),flush=True)
