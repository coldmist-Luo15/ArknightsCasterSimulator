"""Keep a jammer and one attacking platform after the first final-wave artillery lock."""
from rolling import *
memo={}

def trial(job):
 i,root,ground,mute,seed=job;rng=random.Random(seed);cut=4700
 key=root,ground,mute
 if key not in memo:
  q=load(root)
  if ground:q=plan(q,runes={'token_build_b':'token_build_a'})
  if mute:q=plan(q,runes={'enemy_silenceImmue_a':'enemy_silenceImmue_b'})
  memo[key]=q,Checkpoint(q,cut)
 q,cp=memo[key]
 if not cp.playable:return None,None
 jam=rng.choice(('D5','D6','D7','E6','E7','E8','C5','C7','F6','F8','F9','G5') if ground else ('C6','C6','F7','F7','E5','E5','F5','E9','D9'))
 jtime=rng.choice(range(5010,5810,30) if not ground or i%4==0 else range(5450,7450,30))
 sn=rng.choice([s for s in ('F5','F5','F5','E5','F7','C6','E9','D9') if s!=jam])
 st=rng.choice((5346,5348,5350,5372,5418,5490,5570,5630,5670,5690,5715,5750,5800))
 sp=rng.choice((5634,5720,5790,5836,5847,5890,5925,6000,6130))
 wp=rng.choice((0,0,0,-85,90,185,-170))
 ss=rng.choice((7590,7770,7920,8110,8270,8360,8460,8540,8630,8720))
 m2=rng.choice((7710,7830,7960,8090,8220,8350,8450,8540,8620,8730))
 other={'C6':('u','l','r'),'F5':('r','r','l','d'),'F7':('d','l','r'),'E5':('r','u','l'),'D9':('l','u'),'E9':('l','d'),'F11':('l','d')}
 free=[s for s in tiles if s not in (sn,jam)]
 order=[];buttons=set();placements=set();withdraws=set();new=[]
 for a in q['actions']:
  if a['frame']<cut:continue
  f,u,k=a['frame'],a['operator_id'],a.get('kind','put')
  if u==J:f=jtime;t=jam;dr='l'
  elif u==S and k=='put':f=st;t=sn;dr='r' if sn=='F5' else rng.choice(other[sn])
  elif u==S and k=='skill':f=sp if f<7000 else ss
  elif k=='put':
   t=chr(65+a['row'])+str(a['col']+1);dr=a['direction'][0].lower()
   if t not in free or rng.random()<.14:
    t=rng.choice(free);dr=rng.choice(other[t])
   if rng.random()<.19:f+=rng.choice((-230,-150,-85,-30,40,90,180))
  elif k=='skill' and u==M and f>7100:f=m2
  elif k=='skill' and u==W and 5500<f<7750:f+=wp
  elif u==S and k=='withdraw' and rng.random()<.64:continue
  elif rng.random()<.17:f+=rng.choice((-140,-80,-30,30,80,165))
  item=put(f,u,t,dr) if k=='put' else (out(f,u) if k=='withdraw' else cast(f,u))
  order.append(item)
 if all(a['operator_id']!=M or a.get('kind')!='skill' or a['frame']<7000 for a in order):order.append(cast(m2,M))
 def priority(a):return a['frame']
 order.sort(key=priority)
 # Each alternative to an occupied platform is fixed before the branch runs.
 fallback={}
 for idx,a in enumerate(order):
  if 'row' not in a or a['operator_id'] in (S,J):continue
  t=chr(65+a['row'])+str(a['col']+1);tl=[t]+rng.sample(free,len(free));delay=rng.choice((75,170,340,680))
  fallback[idx]=(tl,delay)
 # Keep both manual Marcille presses on the known schedule, including the early release.
 q1=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>=cut])
 fixed=[a for a in order if a.get('kind')=='skill' and a['operator_id']==B]
 b=cp.node(q1['actions']+fixed,end=12300);tick=b.hostile.coroutines;done=set();installed=set();seen={};fresh=[]
 def add(a):b.actions[a['frame']].append(a);fresh.append(a)
 step=rng.choice((2,3,5,6));active_from=rng.choice((8400,8650,8950,9250))
 def update():
  tick();f=b.frame
  if (f-cut)%step:return
  for idx,a in enumerate(order):
   if idx in done or a in fixed:continue
   at,u,k=a['frame'],a['operator_id'],a.get('kind','put')
   if f<at:continue
   if f-at>1000:done.add(idx);continue
   if k=='withdraw':
    if u in b.operators:add(out(f,u))
    done.add(idx);continue
   if k=='skill':
    actor=b.operators.get(u)
    if actor and ready(actor,f):add(cast(f,u));done.add(idx)
    continue
   if u in installed or u in b.operators:done.add(idx);continue
   if f<b.ready_at[u] or u==J and not b.inventory.get(J,0):continue
   price=40 if u==J else int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
   if b.dp<price:continue
   first=chr(65+a['row'])+str(a['col']+1);opts,delay=fallback.get(idx,([first],99999))
   for t in (opts if f-at>=delay else [first]):
    cell=pos(t)
    if (cell['row'],cell['col']) in b.occupied():continue
    add(put(f,u,t,a['direction'][0].lower() if t==first else other[t][0]));installed.add(u);done.add(idx);break
   if idx in done:break
  for u,a in tuple(b.operators.items()):
   if u not in b.cards or u==B or f<active_from or f-seen.get(u,0)<110:continue
   if any(j not in done and v['operator_id']==u and v.get('kind')=='skill' for j,v in enumerate(order)):continue
   if ready(a,f):add(cast(f,u));seen[u]=f
 b.hostile.coroutines=update;d=b.run();es=d['events'];dead={e['target'] for e in es if e['kind']=='enemy_killed'}
 fall=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None)
 alive={a.uid:a for a in b.operators.values()};jlife=next((e['frame'] for e in es if e['kind']=='operator_defeated' and e['operator_id']==J),15000 if J in alive else 0)
 r=dict(i=i,root=root,ground=ground,mute=mute,j=jam,s=sn,k=d['kills'],f=d['through_frame'],stop=d['stop'],jlife=jlife,alive=list(alive),loss=fall,
  mid=sum(k.startswith('w0-f7-') for k in dead),a2=sum(k.startswith('w0-f12-') for k in dead),gun=sum(k in dead for k in ('w0-f9-a1-n0','w0-f11-a6-n0','w0-f11-a7-n0')),
  h2=round(sum(e.hp for e in b.live.values() if e.id.startswith('w0-f12-'))/2**32),hp=round(sum(e.hp for e in b.live.values())/2**32))
 rejected={(e['frame'],e.get('operator_id')) for e in es if e['kind'].endswith('_rejected')}
 return r,plan(q1,add=fixed+[a for a in fresh if (a['frame'],a['operator_id']) not in rejected])

if __name__=='__main__':
 n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];rng=random.Random(tag);keep={}
 jobs=[(i,rng.choice(roots),int(rng.random()<.29),int(rng.random()<.40),rng.randrange(2**31)) for i in range(n)]
 with ProcessPoolExecutor(w) as pool,(here/f'crossfire-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as file:
  for r,v in pool.map(trial,jobs,chunksize=3):
   if not r:continue
   print(json.dumps(r),file=file)
   sig=(r['root'],r['j'],r['s'],r['mute'],r['mid'],r['a2'],r['gun'],r['jlife']>=9000)
   val=(r['k'],r['f'],-r['hp'])
   if val>keep.get(sig,()) or r['stop']=='stage_victory_projected':
    keep[sig]=val;(here/f'crossfire-{tag}-{r["i"]}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
 print('完成',n,len(keep),flush=True)
