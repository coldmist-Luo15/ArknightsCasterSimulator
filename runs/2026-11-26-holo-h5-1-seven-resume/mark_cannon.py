from rolling import *
memo={}
def trial(job):
 i,name,seed=job;r=random.Random(seed)
 if name not in memo:
  q=load(name);q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>=6260]);memo[name]=q,Checkpoint(q,6260)
 q,cp=memo[name];b=cp.node(q['actions']);old=b.hostile.coroutines;added=[];paid={};off=set();last={};seen={}
 # The gun on the northern lane first enters the left edge of the field.
 tp,td=r.choices((('F5','l'),('F7','l'),('E5','l'),('C6','u'),('F5','d')),weights=(10,10,2,3,2))[0]
 sp=r.choice(range(7720,7980,10));st=r.choice(range(7560,8610,11))
 bp=r.choice([t for t in ('F7','F7','D9','E9','C6') if t!=tp]);lp=r.choice([t for t in ('F7','C6','C6','D9','E9','F5') if t not in (bp,tp)])
 ep=r.choice(('E9','E9','D9','C6','F7','F5','F11','E5'))
 places={B:(r.choice(range(6425,6770,19)),bp,r.choice('lddur')),L:(r.choice(range(6730,7650,19)),lp,r.choice('llud')),T:(st if tp in ('F5','E5') else r.choice(range(6300,7880,19)),tp,td),E:(r.choice(range(7450,9370,29)),ep,r.choice('lldur'))}
 buttons={W:r.choice(range(6350,6780,13)),S:sp,M:r.choice(range(7700,8930,17)),B:r.choice(range(6840,8280,17)),T:r.choice(range(7930,8580,11)),L:r.choice(range(7070,8020,17)),E:r.choice(range(7840,9480,21))}
 wolf=r.choice(range(8810,9380,17));bb=r.choice((0,0,0,75,150,260));bnext=r.choice((0,50,110,190));rotate=r.choice((0,0,70,120,210,299));s3hold=r.choice((0,20,90));fuel=r.choice((False,True));after=r.choice(('F11','D9','E9','F7'))
 def add(a):added.append(a);b.actions[a['frame']].append(a)
 def tick():
  old();f=b.frame
  if f%3:return
  if f>=st and tp=='F5' and S not in off and S in b.operators:add(out(f,S));off.add(S)
  for u,(at,t,dr) in sorted(places.items(),key=lambda it:it[1][0]):
   if u in paid or u in b.operators or f<max(at,b.ready_at[u]):continue
   xy=tuple(pos(t).values())
   if xy in b.occupied():
    if u==T:continue
    if u==E and fuel and f-at>=rotate:
     oc=next((a.uid for a in b.operators.values() if (a.row,a.col)==xy),None)
     if oc in (L,B) and oc not in off:add(out(f,oc));off.add(oc);continue
    if f-at<160:continue
    t=next((s for s in (after,'E9','D9','F7','C6','F5','E5','F11') if s!=tp and tuple(pos(s).values()) not in b.occupied()),None)
    if not t:continue
   price=int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
   if b.dp>=price:add(put(f,u,t,dr));paid[u]=f;break
  if S in off and S not in b.operators and 'third' not in paid and f>=b.ready_at[S] and b.dp>=44:
   t=next((s for s in (after,'F7','D9','E9','F11','F5') if tuple(pos(s).values()) not in b.occupied()),None)
   if t:add(put(f,S,t,'l'));paid['third']=f
  for u,a in tuple(b.operators.items()):
   if u not in buttons or f-last.get(u,-999)<110:continue
   at=wolf if u==W and u in last else buttons[u]
   if f<at or not ready(a,f):seen.pop(u,None);continue
   seen.setdefault(u,f)
   if f-seen[u]<(s3hold if u in (W,M) and u in last else bnext if u==B and u in last else 0):continue
   add(cast(f,u));last[u]=f;seen.pop(u,None)
   if u==B and bb:add(cast(f+bb,B))
 b.hostile.coroutines=tick;d=b.run();es=d['events'];dead={e['target'] for e in es if e['kind']=='enemy_killed'}
 cannon='w0-f11-a7-n0';interrupt=sum(e['kind']=='mantra_attack_interrupted' and e.get('target')==cannon for e in es)
 res=dict(i=i,root=name,k=d['kills'],f=d['through_frame'],stop=d['stop'],tp=tp,t=paid.get(T),interrupt=interrupt,gun=cannon in dead,a2=sum(x.startswith('w0-f12-') for x in dead),
  h=round(sum(e.hp for e in b.live.values())/2**32),jend=next((e['frame'] for e in es if e['kind']=='operator_defeated' and e['operator_id']==J),None))
 bad={(e['frame'],e.get('operator_id')) for e in es if e['kind'].endswith('_rejected')}
 return res,plan(q,add=[a for a in added if (a['frame'],a['operator_id']) not in bad])
if __name__=='__main__':
 n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];rng=random.Random(tag);best={}
 with ProcessPoolExecutor(w) as pool,(here/f'markgun-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as file:
  for r,q in pool.map(trial,[(i,rng.choice(roots),rng.randrange(2**31)) for i in range(n)],chunksize=4):
   print(json.dumps(r),file=file);sig=r['root'],r['tp'],r['k'],r['gun'],r['a2'],bool(r['interrupt']);score=r['f'],-r['h']
   if score>best.get(sig,()) or r['stop']=='stage_victory_projected':
    best[sig]=score;(here/f'markgun-{tag}-{r["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
 print('完成',n,flush=True)
