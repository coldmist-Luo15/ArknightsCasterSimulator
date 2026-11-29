from rolling import *
cache={}
routes=[
 ('F7','r',[('F9','d'),('D9','r'),('D10','d')],1),
 ('F7','r',[('F10','d'),('D10','l'),('D9','d')],1),
 ('F7','r',[('F9','u'),('G10','d')],0),
 ('F7','r',[('F9','d'),('E9','r'),('E10','d')],1),
 ('E9','u',[('F9','r'),('F10','d'),('D10','l')],0),
 ('E9','r',[('E10','u'),('F10','l'),('F9','d')],0),
 ('D9','u',[('F9','r'),('F10','d'),('D10','l')],0),
 ('D9','r',[('D10','u'),('F10','l'),('F9','d')],0),
 ('F11','l',[('F9','d'),('D9','r'),('D10','d')],1),
 ('F11','l',[('F10','d'),('D10','l'),('D9','u')],1),
 ('C6','r',[('C10','u'),('F10','l'),('F9','d')],1)]
def trial(job):
 i,root,sl,layout,seed=job;r=random.Random(seed);key=root,sl
 if key not in cache:
  q=load(root);q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>3054],squad={E:dict(operator_id=A,skill=sl,module='Y')})
  cache[key]=q,Checkpoint(q,3055)
 q,cp=cache[key];b=cp.node(q['actions'],end=7150);old=b.hostile.coroutines;extra=[];placed={};last={};sponsor='w0-f4-a0-n0'
 host,ad,rel,remove=routes[layout];wt='F11' if host!='F11' else r.choice(('E9','F7','D9'))
 mt=r.choice([t for t in ('F7','F7','D9','D9','E9','F5') if t not in (wt,host) and t not in {x[0] for x in rel[:2]}])
 mode=r.choice((0,1,2));mstart=r.choice((3060,3090,3150,3210));wstart=r.choice((3058,3065,3090,3140));astart=r.choice((3055,3070,3120,3170))
 known={A:(astart,host,ad),W:(wstart,wt,'l'),M:(mstart,mt,'l'),J:(r.choice(range(4620,5350,19)),'E5','l'),S:(5346,'F5','r')}
 aims={A:r.choice(range(3230,3940,17)),W:r.choice(range(3330,3880,16)),M:r.choice(range(3900,4900,22)),S:r.choice(range(5550,6000,22))}
 change=r.choice(range(3720,4520,19));spacing=r.choice((3,6,9,15));ap=None;extra_keys=set();gaps=r.choice((2,8,12,35));dep=0
 def add(a):extra.append(a);b.actions[a['frame']].append(a)
 def tick():
  nonlocal ap,dep
  old();f=b.frame
  if f%3:return
  for u,(t,p,dr) in sorted(known.items(),key=lambda it:it[1][0]):
   if f<t or u in placed or f<b.ready_at[u] or u in b.operators or u==J and not b.inventory.get(J,0):continue
   if tuple(pos(p).values()) in b.occupied():continue
   cost=40 if u==J else int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
   if b.dp>=cost:add(put(f,u,p,dr));placed[u]=f;break
  for u,at in aims.items():
   a=b.operators.get(u)
   if a is None or f<at or f-last.get(u,-999)<(300 if u==A else 350) or not ready(a,f):continue
   add(cast(f,u));last[u]=f
   if u==A:ap=f;extra_keys.clear();dep=0
  if sl!=3 or ap is None or A not in b.operators:return
  card=b.operators[A].handler.field.card
  if not card.boosted or f<ap+gaps:return
  if dep<len(rel) and card.ready and f>=ap+gaps+spacing*dep and b.dp>=card.cost:
   t,dr=rel[dep];idx='abc'[dep];dep+=1
   if tuple(pos(t).values()) not in b.occupied():add(relay(f,idx,t,dr));extra_keys.add(idx)
  elif mode and f>=change and 'changed' not in extra_keys and 'abc'[remove] in card.active:
   add(dict(frame=f,kind='relay_withdraw',relay='abc'[remove],operator_id=A));extra_keys.add('changed')
 b.hostile.coroutines=tick;d=b.run();es=d['events'];dead={e['target'] for e in es if e['kind']=='enemy_killed'};s=b.enemies.get(sponsor)
 rec=dict(i=i,k=d['kills'],f=d['through_frame'],stop=d['stop'],slot=sl,layout=layout,root=root,drop=sponsor in dead,h=round(s.hp/2**32) if s else 99999,six=sum(x.startswith(('w0-f5-','w0-f6-')) for x in dead),alive=[a.uid for a in b.operators.values()])
 bad={(e['frame'],e.get('operator_id')) for e in es if e['kind'].endswith('_rejected')}
 return rec,plan(q,add=[a for a in extra if (a['frame'],a['operator_id']) not in bad])
if __name__=='__main__':
 n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];rng=random.Random(tag);best={}
 with ProcessPoolExecutor(w) as pool,(here/f'relaysponsor-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as file:
  for r,q in pool.map(trial,[(i,rng.choice(roots),rng.choices((2,3),weights=(1,7))[0],rng.randrange(len(routes)),rng.randrange(2**31)) for i in range(n)],chunksize=4):
   print(json.dumps(r),file=file);sig=(r['root'],r['slot'],r['layout'],r['six'],r['drop'],tuple(r['alive']));score=(r['k'],r['f'],-r['h'])
   if score>best.get(sig,()):
    best[sig]=score;(here/f'relaysponsor-{tag}-{r["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
 print('完成',n,flush=True)
