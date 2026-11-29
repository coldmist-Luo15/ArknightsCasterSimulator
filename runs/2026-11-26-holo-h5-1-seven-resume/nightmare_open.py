from rolling import *
memo={}
def trial(job):
 i,bs,ms,seed=job;r=random.Random(seed);slot=r.choice((2,2,2,3));module=r.choice(('X','Y'));key=bs,ms,slot,module
 if key not in memo:
  q=load('wingevo-80303-637');q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>=1930],squad={T:dict(operator_id=N,skill=slot,module=module)})
  q.update(battle_random_seed=bs,map_random_seed=ms);memo[key]=q,Checkpoint(q,1930)
 q,cp=memo[key];b=cp.node(q['actions'],end=6480);old=b.hostile.coroutines;extra=[];bought={};last={};sold=set();sponsor='w0-f4-a0-n0'
 e=r.choices(('E5','C6','E9','D9'),weights=(8,4,2,1))[0];et=r.choice(range(1930,2220,12));ed=r.choice(('l','l','d','r','u'));eb=r.choice(range(2090,2600,13));eout=r.choice(range(2480,2990,23))
 m=r.choice(('F7','D9','E9','F5'));w=r.choice([t for t in ('F11','F11','F11','E9','D9') if t!=m])
 nt=r.choice([t for t in ('F7','E9','D9','F5','E5','C6','F11') if t not in (m,w)])
 b1=r.choice((1925,1980,2020,2060,2140,2210));b2=r.choice((2245,2305,2365,2405,2455,2515));extra_b=[cast(b1,B),cast(b2,B)]
 if r.random()<.8:extra_b+=[cast(b2+r.choice((40,90,150)),B),cast(b2+r.choice((168,235,350,495)),B)]
 if b1<1930:extra_b[0]=cast(1932,B)
 for a in extra_b:b.actions[a['frame']].append(a)
 lpress=r.choice((2743,2750,2785,2650,2805));bc=r.choice(range(2840,3320,19));lc=r.choice(range(2840,3350,21))
 spots={E:(et,e,ed),N:(r.choice(range(2710,3550,20)),nt,r.choice(('l','l','d','u','r'))),W:(r.choice(range(2960,3500,14)),w,'l'),M:(r.choice(range(2990,3540,13)),m,r.choice(('l','l','l','r','d'))),S:(r.choice(range(5346,5590,17)),'F5','r'),J:(r.choice(range(4850,5500,25)),'E5','l')}
 starts={E:eb,L:lpress,M:r.choice(range(3990,5090,25)),W:r.choice(range(3420,4020,15)),N:r.choice(range(3050,4150,25)),S:r.choice(range(5600,6090,22))}
 ns=r.choice((35,75,120,190,250));nwait=r.choice((False,True));mhold=r.choice((0,0,0,75,150));seen={}
 def add(a):b.actions[a['frame']].append(a);extra.append(a)
 def tick():
  old();f=b.frame
  if f%4:return
  for u,at in ((B,bc),(L,lc),(E,eout)):
   if f>=at and u not in sold and u in b.operators:add(out(f,u));sold.add(u)
  for u,(at,t,dr) in sorted(spots.items(),key=lambda x:x[1][0]):
   if f<at or u in bought or u in b.operators or f<b.ready_at[u] or u==J and not b.inventory.get(J,0):continue
   xy=pos(t);price=40 if u==J else int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
   if b.dp<price or (xy['row'],xy['col']) in b.occupied():continue
   add(put(f,u,t,dr));bought[u]=f;break
  for u,a in tuple(b.operators.items()):
   if u not in starts or f<starts[u] or f-last.get(u,-1000)<(ns if u==N else 130):continue
   if u==N:
    h=a.handler
    if h.mode is not None or h.gauge.state.points<h.gauge.state.cost:continue
    rows=b.targets(a,h.cells[0]);t=next(iter(rows),None)
    if not t or nwait and sponsor in b.live and t.id!=sponsor and h.gauge.state.points<h.gauge.state.maximum:continue
   elif not ready(a,f):continue
   if u==M and mhold:
    seen.setdefault(u,f)
    if f-seen[u]<mhold:continue
   add(cast(f,u));last[u]=f
 b.hostile.coroutines=tick;d=b.run();es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
 left={e.id:round(e.hp/2**32) for e in b.live.values() if e.id.startswith(('w0-f0-','w0-f1-','w0-f2-','w0-f3-'))}
 r1=dict(i=i,slot=slot,mod=module,battle=bs,k=d['kills'],f=d['through_frame'],stop=d['stop'],early=left,kc=dead.get('w0-f0-a9-n0'),drop=dead.get(sponsor),six=sum(k.startswith(('w0-f5-','w0-f6-')) for k in dead),alive=[a.uid for a in b.operators.values()])
 rejected={(e['frame'],e.get('operator_id')) for e in es if e['kind'].endswith('_rejected')}
 return r1,plan(q,add=extra_b+[a for a in extra if (a['frame'],a['operator_id']) not in rejected])

if __name__=='__main__':
 n,w,tag=map(int,sys.argv[1:4]);rng=random.Random(tag);kept={}
 jobs=[(i,*rng.choice(((1674068556,1579515129),(833391439,602028003),(231583860,133735946))),rng.randrange(2**31)) for i in range(n)]
 with ProcessPoolExecutor(w) as pool,(here/f'nightopen-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as file:
  for r,q in pool.map(trial,jobs,chunksize=4):
   print(json.dumps(r),file=file);sig=(r['battle'],r['slot'],r['mod'],r['six'],bool(r['drop']),tuple(r['alive']));score=r['k'],-sum(r['early'].values()),r['f']
   if score>kept.get(sig,()):
    kept[sig]=score;(here/f'nightopen-{tag}-{r["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
 print('完成',n,flush=True)
