"""Use the early four-caster clear with a nightmare caster against the sponsor and final air wave."""
from four_mid import *
memo={}

def trial(job):
 i,root,clear,omit,seed=job;rng=random.Random(seed)
 mod=rng.choice(('X','X','Y'));key=root,clear,omit,mod
 if key not in memo:
  q=load(root);q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>clear+2],squad={omit:dict(operator_id=N,skill=2,module=mod)})
  memo[key]=q,Checkpoint(q,clear+3)
 q,cp=memo[key];b=cp.node(q['actions'],end=7400);clock=b.hostile.coroutines;extra=[];used=set();last={};sold=set();sponsor='w0-f4-a0-n0'
 choices={W:('F11','F11','F11','E9','D9'),M:('F7','F7','E9','D9','F5','C6'),E:('E9','F7','F11','D9','F5'),N:('F7','F7','E9','D9','F5','F11','C6')}
 active=[u for u in (W,M,E,N) if u!=omit];rng.shuffle(active);spots={}
 for u in active:spots[u]=rng.choice([t for t in choices[u] if t not in spots.values()])
 start={u:clear+rng.choice((3,4,8,16,23,45,65,110,160)) for u in active}
 face={u:rng.choice(('l','l','l','d','u','r')) if u!=W else 'l' for u in active}
 jt=rng.choice([t for t in ('E5','E5','E5','F7','C6','F5','F11') if t not in spots.values()])
 st=rng.choice([t for t in ('F5','F5','E5','F7','E9','C6') if t!=jt and t not in spots.values()])
 spots[J]=jt;spots[S]=st
 start.update({J:rng.choice(range(4650,5450,30)),S:rng.choice(range(5346,5601,15))});face[J]='l';face[S]='r' if st=='F5' else rng.choice(('u','r','l','d'))
 for u in (T,B,L):
  spots[u]=rng.choice([t for t in tiles if t not in (jt,st)]);face[u]=rng.choice(('l','l','r','d','u'))
 start.update({T:rng.choice(range(6070,6660,45)),B:rng.choice(range(6440,6910,32)),L:rng.choice(range(6730,7080,23))})
 buttons={W:rng.choice(range(3380,4100,17)),M:rng.choice(range(3760,4900,25)),E:rng.choice(range(3280,3750,13)),N:clear+rng.choice((10,55,180,360,480,620,780)),S:rng.choice(range(5575,6120,16)),T:6650,B:6740,L:7010}
 interval=rng.choice((12,43,80,140,215,305));mode=rng.choice(('any','any','fresh','sponsor','sponsorfull'))
 etexit=rng.choice((260,440,450,510,650,99999));retryn=rng.choice((0,0,0,4650,4820,5040,5350,5660,6000));order=sorted(spots,key=start.get)
 def append(a):b.actions[a['frame']].append(a);extra.append(a)
 def tick():
  clock();f=b.frame
  if f%4:return
  for u in order:
   if u in used or f<max(start[u],b.ready_at[u]) or u in b.operators or u==J and not b.inventory.get(J):continue
   tile=pos(spots[u])
   if (tile['row'],tile['col']) in b.occupied():continue
   cost=40 if u==J else int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
   if b.dp<cost:continue
   append(put(f,u,spots[u],face[u]));used.add(u);break
  for u,a in tuple(b.operators.items()):
   if u not in buttons or f<buttons[u] or u in sold:continue
   if u==N:
    h=a.handler
    if retryn and f>=retryn and sponsor not in b.live:append(out(f,N));sold.add(N);continue
    if h.mode is not None or h.gauge.state.points<h.gauge.state.cost or f-last.get(u,-1000)<interval:continue
    rows=b.targets(a,h.cells[0]);t=next(iter(rows),None)
    if not t:continue
    if sponsor in b.live and mode.startswith('sponsor') and t.id!=sponsor and (mode=='sponsor' or h.gauge.state.points<h.gauge.state.maximum):continue
    if mode=='fresh' and getattr(getattr(t,'wolf_fear',None),'buffs',{}):continue
   elif f-last.get(u,-1000)<150 or not ready(a,f):continue
   append(cast(f,u));last[u]=f
   if u==E:append(out(f+etexit,E));sold.add(E)
 b.hostile.coroutines=tick;d=b.run();es=d['events'];kills={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
 r=dict(i=i,root=root,mod=mod,omit=omit,k=d['kills'],f=d['through_frame'],stop=d['stop'],drop=kills.get(sponsor),sponsor=round(b.enemies[sponsor].hp/2**32),six=sum(k.startswith(('w0-f5-','w0-f6-')) for k in kills),
   mid=sum(k.startswith('w0-f7-') for k in kills),alive=[a.uid for a in b.operators.values()],dp=b.dp,loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None))
 bad={(e['frame'],e.get('operator_id')) for e in es if e['kind'].endswith('_rejected')}
 return r,plan(q,add=[a for a in extra if (a['frame'],a['operator_id']) not in bad])

if __name__=='__main__':
 n,w,tag=map(int,sys.argv[1:4]);rng=random.Random(tag);jobs=[];keep={}
 for i in range(n):
  root,clear=rng.choices((('centerma-3178-667',3052),('sponsorwin-3058-430',3058),('independent-check-bridgecast-60203-374',3052)),weights=(6,3,2))[0]
  jobs.append((i,root,clear,rng.choices((E,W,M),weights=(8,3,2))[0],rng.randrange(2**31)))
 with ProcessPoolExecutor(w) as pool,(here/f'nymphmid-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as file:
  for r,v in pool.map(trial,jobs,chunksize=4):
   if not r:continue
   print(json.dumps(r),file=file);sig=(r['root'],r['omit'],r['mod'],bool(r['drop']),r['mid'],r['six'],tuple(r['alive']));val=(r['k'],r['f'],-r['sponsor'])
   if val>keep.get(sig,()):
    keep[sig]=val;(here/f'nymphmid-{tag}-{r["i"]}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
 print('完成',n,len(keep),flush=True)
