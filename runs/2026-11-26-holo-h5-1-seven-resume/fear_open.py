from rolling import *
memo={}
def trial(job):
 i,bs,ms,par=job
 omit,mod,nat,nt,nd,nexit,mode,period,tl,tout,bo,bc,lpress,lout,st1,st2,jcell,snow,sc,late,aim=par
 key=bs,ms,omit,mod
 if key not in memo:
  q=load('marks-3086-370');q.update(battle_random_seed=bs,map_random_seed=ms)
  q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>=1900],squad={actors[omit]:dict(operator_id=N,skill=2,module=mod)})
  memo[key]=q,Checkpoint(q,1890)
 q,cp=memo[key];ops=[cast(bc,B),out(bo,B),cast(lpress,L)]
 if omit!=T.split('_')[-1]:ops.extend([put(1940,T,'E5',tl),cast(2248,T),out(tout,T)])
 if lout:ops.append(out(lout,L))
 if nexit:ops.append(out(nexit,N))
 v=plan(q,add=ops);b=cp.node(v['actions'],end=aim);add=[];tick=b.hostile.coroutines;placed={};retry=0;attempt={}
 def submit(a):
  b.actions[a['frame']].append(a);add.append(a)
 def playlate(f,uid,tile,dr,at):
  if f<at or uid not in b.cards or uid in placed or uid in b.operators or f<b.ready_at[uid]:return
  pp=pos(tile);cost=int(b.cards[uid]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[uid])))
  if b.dp>=cost and (pp['row'],pp['col']) not in b.occupied():
   submit(put(f,uid,tile,dr));placed[uid]=f
 def logic():
  nonlocal retry
  tick();f=b.frame
  if f%4:return
  if f>=nat and N not in placed:
   playlate(f,N,nt,nd,nat)
   if placed.get(N)==f:return
  a=b.operators.get(N)
  if a and f>=retry and a.handler.mode is None and a.handler.gauge.state.points>=a.handler.gauge.state.cost:
   h=a.handler;ts=b.targets(a,h.cells[0])
   if ts:
    t=ts[0];elite=t.id in ('w0-f0-a9-n0','w0-f4-a0-n0') or t.key.endswith('lazerd_2')
    if (mode=='any' or mode=='fresh' and not getattr(getattr(t,'wolf_fear',None),'buffs',{}) or mode=='elite' and (elite or h.gauge.state.points>=h.gauge.state.maximum)):
     submit(cast(f,N));retry=f+period
  # A free card always remains available for the following supply wave when not fielded here.
  if omit!='mostma':
   playlate(f,M,'E9' if st1!='F11' else 'D9', 'l',st2)
   if placed.get(M)==f:return
  if omit!='whitw2':
   playlate(f,W,st1,'l' if st1 in ('F11','E9','D9') else 'u',late)
   if placed.get(W)==f:return
  if omit!='amgoat':
   playlate(f,E,'F7' if 'F7' not in (jcell,snow) else 'F5','r',max(3750,st2+380))
   if placed.get(E)==f:return
  if b.inventory.get(J,0) and J not in placed and b.dp>=40:
   p=pos(jcell)
   if (p['row'],p['col']) not in b.occupied():
    submit(put(f,J,jcell,'l'));placed[J]=f;return
  playlate(f,S,snow,'d' if snow=='F11' else 'l',sc)
  if placed.get(S)==f:return
  for u in (W,M,E,S):
   a=b.operators.get(u)
   if not a or u not in placed or f-attempt.get(u,-999)<150 or not ready(a,f):continue
   submit(cast(f,u));attempt[u]=f
 b.hostile.coroutines=logic;d=b.run();es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
 first=[(e.id,round(e.hp/2**32)) for e in b.live.values() if e.id.startswith(('w0-f0-','w0-f1-','w0-f2-','w0-f3-'))]
 r=dict(i=i,p=par,k=d['kills'],f=d['through_frame'],stop=d['stop'],alive=list(b.operators),dp=b.dp,first=first,six=sum(x.startswith(('w0-f5-','w0-f6-')) for x in dead),kc=dead.get('w0-f0-a9-n0'),drop=dead.get('w0-f4-a0-n0'),
    sp=round(b.enemies['w0-f4-a0-n0'].hp/2**32) if 'w0-f4-a0-n0' in b.enemies else None,
    shots=[(e['frame'],e['target']) for e in es if e['kind']=='nymph_s2_primary'],
    deaths=[(e['frame'],e['operator_id']) for e in es if e['kind']=='operator_defeated'])
 return r,plan(v,add=add)
if __name__=='__main__':
 n,w,bs,ms,tag,end=map(int,sys.argv[1:]);rng=random.Random(tag);options=[];best={}
 for i in range(n):
  omit=rng.choices((T,M,E,W),weights=(7,4,2,1))[0].split('_')[-1];t=rng.choice(('E5','E5','F5','C6','F7','E9','F11','D9'))
  outt=rng.choice((2350,2430,2510,2590,2650,2730,2800,2880,2970))
  nat=rng.choice(range(1940,2380,30)) if omit=='mantra' else rng.choice(range(2410,3001,27))
  if t=='E5' and omit!='mantra':nat=max(nat,outt+1)
  wo=rng.choice(('F11','F11','F11','C6','F5','D9','E9'));s=rng.choice(('F5','D9','F11','E9'));j=rng.choice([x for x in ('E5','F7','F11','E9','D9') if x!=s])
  options.append((omit,rng.choice(('X','X','Y')),nat,t,rng.choice(('r','r','r','u','l','d')),rng.choice((0,0,0,3220,3310,3450,3580,3780,3950,4130)),'any' if i%3==0 else rng.choice(('elite','fresh')),rng.choice((42,80,123,180,230)),
                  rng.choices(('l','r','d','u'),weights=(7,1,1,1))[0],outt,rng.choice((2520,2580,2610,2700,2810,2960,3060,3140,3230,3330,3470)),rng.choice((1955,1990,2010,2010,2035,2100,2190)),
                  rng.choice((2745,2750,2756,2770,2780,2810)),rng.choice((0,0,0,0,3100,3240,3340,3480,3730,3940,4290)),wo,rng.choice(range(3110,4360,85)),j,s,rng.choice((5350,5410,5500,5630)),rng.choice(range(3090,4130,85)),end))
 with ProcessPoolExecutor(w) as pool,(here/f'fearopen-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as s:
  for r,v in pool.map(trial,[(i,bs,ms,p) for i,p in enumerate(options)],chunksize=5):
   print(json.dumps(r),file=s);sig=(r['p'][0],r['k'],tuple(r['alive']),bool(r['kc']),bool(r['drop']));value=(r['f'],-sum(x[1] for x in r['first']),-(r['sp'] or 0),r['dp'])
   if value>best.get(sig,()) or r['drop'] and r['six']>=2:
    best[sig]=max(best.get(sig,()),value);name=f'fearopen-{tag}-{r["i"]}';(here/(name+'-request.json')).write_text(json.dumps(v,indent=2),encoding='utf8')
 print('完成',n,len(best),flush=True)
