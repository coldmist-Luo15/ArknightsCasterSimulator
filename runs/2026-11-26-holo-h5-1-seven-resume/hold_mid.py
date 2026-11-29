from rolling import *
memo={}
def trial(job):
 i,root,keep,seed=job;r=random.Random(seed);key=root,keep;cut=2680
 if key not in memo:
  q=load(root)
  q['actions']=[a for a in q['actions'] if a['frame']<cut or a['frame']<3060 and (a['operator_id']!=keep or a.get('kind')!='withdraw')]
  memo[key]=q,Checkpoint(q,cut)
 q,cp=memo[key];b=cp.node(q['actions']);old=b.hostile.coroutines;new=[];used={};last={};snap={}
 current={T:'E5',B:'F5',L:'F7'}[keep];reserve={current}
 def choose(opts):
  available=[t for t in opts.split() if t not in reserve];t=r.choice(available);reserve.add(t);return t
 w=choose('F11 F11 F11 E9');m=choose('D9 D9 E9 F7');e0=choose('E9 D9 F7 F5 C6')
 reserve.remove(e0);j=choose('E5 E5 F5 F5 F7 C6');s=choose('F5 F5 F7 F7 E5 E9 D9 C6')
 opts=['F5','F7','E5','D9','E9','F11','C6'];free=[t for t in opts if t not in reserve]
 starts={W:(r.choice(range(3055,3220,12)),w,'l'),M:(r.choice(range(3055,3320,17)),m,'l'),E:(r.choice(range(3055,3200,8)),e0,r.choice('lldur')),S:(r.choice(range(5346,5530,11)),s,r.choice('lrdu')),J:(r.choice(range(4860,5520,23)),j,'l')}
 for u,start in ((L,6730),(T,6061),(B,6420)):
  if u==keep:continue
  starts[u]=(start+r.choice((0,0,27,65,190,340,440)),r.choice(free),r.choice('lldur'))
 starts2=r.choice('E9 F7 F5 D9 F11 C6 E5'.split())
 buttons={W:r.choice(range(3400,4010,13)),M:r.choice(range(3870,4980,21)),E:r.choice(range(3280,3850,15)),S:r.choice(range(5540,6120,13)),
   T:r.choice(range(4500,5780,31)) if keep==T else r.choice(range(6500,8100,29)),L:r.choice(range(3510,4220,27)) if keep==L else r.choice(range(7050,8020,18)),B:r.choice(range(4050,5950,31)) if keep==B else r.choice(range(6680,8310,29))}
 second={W:r.choice(range(6160,7000,25)),M:r.choice(range(7630,8870,31)),S:r.choice(range(7700,8650,19)),T:r.choice(range(7360,8380,29)),B:r.choice(range(7450,8500,23)),L:r.choice(range(6200,7410,21))}
 firstwithdraw=r.choice((300,385,445,465,495));efirst=None;earliest2=r.choice(range(7440,9220,47));bcut=r.choice((0,0,0,90,165,260))
 def add(a):new.append(a);b.actions[a['frame']].append(a)
 def tick():
  nonlocal efirst
  old();f=b.frame
  if f<3055 or f%4:return
  if efirst and f>=efirst and E in b.operators and 'withdraw' not in used:
   add(out(f,E));used['withdraw']=f
  for u,(at,t,dr) in sorted(starts.items(),key=lambda v:v[1][0]):
   redeploy=u==E and 'withdraw' in used and 'second' not in used
   if u in b.operators or u in used and not redeploy:continue
   if redeploy:at=earliest2;t=starts2
   if f<max(b.ready_at[u],at) or u==J and not b.inventory.get(J):continue
   price=40 if u==J else int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
   if b.dp<price:continue
   if tuple(pos(t).values()) in b.occupied():
    if f-at<300 or u in (J,S,M,W):continue
    t=next((t2 for t2 in (t,*free,'E9','D9','F11','F7','C6','F5','E5') if tuple(pos(t2).values()) not in b.occupied()),None)
    if not t:continue
   add(put(f,u,t,dr));used['second' if redeploy else u]=f;break
  for u,a in tuple(b.operators.items()):
   if u not in buttons or f<last.get(u,-2000)+140:continue
   at=buttons[u] if u not in last else second.get(u,0)
   if f<at or not ready(a,f):continue
   add(cast(f,u));last[u]=f
   if u==E and efirst is None:efirst=f+firstwithdraw
   if u==B and bcut:add(cast(f+bcut,B))
  if f in (6400,8000,9000,10000):snap[f]=[len(b.operators),b.dp]
 b.hostile.coroutines=tick;d=b.run();es=d['events'];dead={e['target'] for e in es if e['kind']=='enemy_killed'}
 rec=dict(i=i,root=root,keep=keep,k=d['kills'],f=d['through_frame'],stop=d['stop'],drop='w0-f4-a0-n0' in dead,mid=sum(x.startswith('w0-f7-') for x in dead),a2=sum(x.startswith('w0-f12-') for x in dead),gun=sum(x in dead for x in ('w0-f11-a6-n0','w0-f11-a7-n0')),j=j,s=s,snap=snap,h=round(sum(e.hp for e in b.live.values())/2**32))
 bad={(e['frame'],e.get('operator_id')) for e in es if e['kind'].endswith('_rejected')}
 return rec,plan(q,add=[a for a in new if (a['frame'],a['operator_id']) not in bad])
if __name__=='__main__':
 n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={}
 with ProcessPoolExecutor(w) as pool,(here/f'holdmid-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as file:
  for a,q in pool.map(trial,[(i,r.choice(roots),r.choices((T,L,B),weights=(6,3,2))[0],r.randrange(2**31)) for i in range(n)],chunksize=4):
   print(json.dumps(a),file=file);sig=a['keep'],a['root'],a['j'],a['s'],a['mid'],a['a2'],a['drop'];score=a['k'],a['f'],-a['h']
   if score>best.get(sig,()) or a['stop']=='stage_victory_projected':
    best[sig]=score;(here/f'holdmid-{tag}-{a["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
 print('完成',n,flush=True)
