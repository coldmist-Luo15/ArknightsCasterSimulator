"""Test a third deployment after rotating the middle casters off the firing platforms."""
from rolling import *
cache={}
def trial(job):
 i,n,seed=job;r=random.Random(seed);cut=6040
 if n not in cache:
  q=load(n);q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>=cut]);cache[n]=q,Checkpoint(q,cut)
 q,cp=cache[n];b=cp.node(q['actions']);old=b.hostile.coroutines;added=[]
 op=r.choices((S,T,B,L),weights=(3,5,4,2))[0];off=r.choice(range(6080,7060,20)) if op==S else 0
 todo=[];last={};buttons={};paid=set();sold=set()
 def place(key,u,f,tiles,dirs='llldur'):
  t=r.choice(tiles.split());todo.append((key,u,f,t,r.choice(dirs)))
  return t
 stand=place('B',B,r.choice((6427,6440,6510,6650,6730)),('F7 F7 F7 D9 E9 F5' if op!=S else 'F5 F5 F7 D9 E9'),'ddlllru')
 place('T',T,r.choice(range(6061,6330,13)) if op==T else r.choice((6350,6710,7015,7187,7390,7600)),('E9 E9 E9 F7 C6 F5'))
 place('L',L,r.choice(range(6731,6940,19)) if op==L else r.choice((7060,7310,7470,7564,7700)),('C6 C6 D9 E9 F7 F5'),'uuuldr')
 place('E',E,r.choice(range(7420,9290,29)),('C6 E5 F5 F5 F7 E9 E9 D9 F11'))
 third=r.choice(('F7','F5','D9','E9','F11','C6','E5'))
 if op!=S:off=dict(T=r.choice(range(6350,7050,31)),B=r.choice(range(6790,7300,23)),L=r.choice(range(7010,7540,25)))[{T:'T',B:'B',L:'L'}[op]]
 buttons={S:r.choice((7680,7782,7900,8010,8190,8310)),B:r.choice((6750,6910,7500,7840,8050,8190,8260)),T:r.choice((6350,6500,6810,7170,7420,7618)),L:r.choice((7000,7300,7550,7780)),E:r.choice(range(7710,9310,31)),M:r.choice((7720,8010,8370,8520,8605,8700)),W:r.choice((6460,6520,6600,6673,6750,6930))}
 if op==B:buttons[B]=r.choice(range(6530,6811,20))
 if op==T:buttons[T]=r.choice(range(6320,6590,20))
 if op==L:buttons[L]=r.choice(range(6950,7230,20))
 edelay=r.choice((0,30,90,185));bcut=r.choice((0,0,0,85,155,285));pause=r.choice((0,0,30,60,120,210));rescue=r.choice((False,True))
 attempts={};deployed={};seen={}
 def add(a):b.actions[a['frame']].append(a);added.append(a)
 def tick():
  old();f=b.frame
  if (f-cut)%4:return
  if not sold and f>=off and op in b.operators and (op==S or op in deployed):
   add(out(f,op));sold.add(op);deployed.pop(op,None)
  if sold and 'third' not in paid and f>=b.ready_at[op] and op not in b.operators:
   todo.append(('third',op,f,third,'l' if third not in ('F5','C6') else 'r'));paid.add('third')
  for key,u,earliest,t,dr in sorted(todo,key=lambda x:x[2]):
   if key in attempts or u in b.operators or f<max(earliest,b.ready_at[u]) or op==u and sold and key!='third':continue
   xy=pos(t);price=int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
   if b.dp<price:continue
   occupied=b.occupied()
   if (xy['row'],xy['col']) in occupied:
    if f-earliest<165:continue
    if key!='third' and not rescue:continue
    t=next((p for p in (t,'E9','F7','D9','F5','F11','C6','E5') if tuple(pos(p).values()) not in occupied),None)
    if t is None:continue
   add(put(f,u,t,dr));attempts[key]=f;deployed[u]=f;break
  for u,a in tuple(b.operators.items()):
   if u not in buttons or f<last.get(u,-1000)+105:continue
   target=buttons[u] if attempts.get('third')!=a.deployed_frame else a.deployed_frame+30
   if u==E:target=max(target,a.deployed_frame+edelay)
   if f<target or not ready(a,f):seen.pop(u,None);continue
   seen.setdefault(u,f)
   if u in last and f-seen[u]<pause:continue
   add(cast(f,u));last[u]=f;seen.pop(u,None)
   if u==B and bcut:add(cast(f+bcut,B))
 b.hostile.coroutines=tick;d=b.run();es=d['events'];dead={e['target'] for e in es if e['kind']=='enemy_killed'}
 bad={(e['frame'],e.get('operator_id')) for e in es if e['kind'].endswith('_rejected')}
 r=dict(i=i,root=n,u=op,k=d['kills'],f=d['through_frame'],stop=d['stop'],a2=sum(k.startswith('w0-f12-') for k in dead),gun=sum(k in dead for k in ('w0-f11-a6-n0','w0-f11-a7-n0')),third=attempts.get('third'),hp=round(sum(e.hp for e in b.live.values())/2**32))
 return r,plan(q,add=[a for a in added if (a['frame'],a['operator_id']) not in bad])
if __name__=='__main__':
 n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];rng=random.Random(tag);best={}
 with ProcessPoolExecutor(w) as pool,(here/f'third-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as file:
  for r,q in pool.map(trial,[(i,rng.choice(roots),rng.randrange(2**31)) for i in range(n)],chunksize=4):
   print(json.dumps(r),file=file);sig=r['root'],r['u'],bool(r['third']),r['gun'],r['a2'],r['k'];score=r['f'],-r['hp']
   if score>best.get(sig,()) or r['stop']=='stage_victory_projected':
    best[sig]=score;(here/f'third-{tag}-{r["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
 print('完成',n,flush=True)
