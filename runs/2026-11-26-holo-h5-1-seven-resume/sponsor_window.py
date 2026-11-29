from rolling import *
from four_mid import source
memo={}
def sim(job):
 i,bs,ms,clear,p,*selection=job
 remote=selection[0] if selection else W
 mostima_module=selection[1] if len(selection)>1 else None
 (wt,mt,et,ef,wd,md,ed,wpress,epress,epolicy,mp,mhold,jtile,jt,st,sc,tf,bf,of,end)=p
 key=bs,ms,clear,remote,mostima_module
 if key not in memo:
  q=source(1754);q.update(battle_random_seed=bs,map_random_seed=ms)
  if remote!=W:q=plan(q,squad={W:dict(operator_id=remote,skill=3,module='X')})
  if mostima_module:q=plan(q,squad={M:dict(operator_id=M,skill=3,module=mostima_module)})
  q=plan(q,add=[out(min(3060,clear+1),L),out(clear+2,B)])
  memo[key]=q,Checkpoint(q,clear+3)
 q,cp=memo[key]
 if not cp.playable:return None,None
 v=q;b=cp.node(v['actions'],end=end);tick=b.hostile.coroutines;extra=[];placed={};used={};sponsor='w0-f4-a0-n0'
 def take(a):b.actions[a['frame']].append(a);extra.append(a)
 def canput(u,cell,start):
  if u in placed or u in b.operators or b.frame<max(start,b.ready_at[u]):return False
  loc=pos(cell);cost=40 if u==J else int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
  return b.dp>=cost and (loc['row'],loc['col']) not in b.occupied()
 def dose():
  tick();f=b.frame
  if f%3:return
  placements=[(clear+wd,remote,wt,'l'),(clear+md,M,mt,'l'),(clear+ed,E,et,ef),(st,S,sc,'d' if sc=='F11' else 'r'),(tf,T,'D9' if mt!='D9' and jtile!='D9' else 'F7','l'),
              (bf,B,'E9' if mt!='E9' else 'C6','l' if mt!='E9' else 'u'),(6740,L,'F7' if et!='F7' or E not in b.operators else 'F5','r')]
  if b.inventory.get(J,0):placements.append((jt,J,jtile,'l'))
  for at,u,cell,dr in sorted(placements,key=lambda e:e[0]):
   if canput(u,cell,at):
    take(put(f,u,cell,dr));placed[u]=f;break
  for uid,target in ((remote,wpress),(M,mp),(E,epress),(S,st+of),(B,bf+38),(T,tf+272),(L,7055)):
   a=b.operators.get(uid)
   repeat=uid==remote and remote!=W or mostima_module and uid in (M,W,S,T,B,L)
   if a is None or (uid in used and (not repeat or f-used[uid]<180)) or uid not in placed or f<target or not ready(a,f):continue
   if uid==E and epolicy:
    sp=b.live.get(sponsor)
    if sp is None or sp.cursor.hidden:continue
    if epolicy==1 and sp not in b.targets(a,a.handler.skill_cells):continue
    if epolicy==2 and (sp.row-a.row)**2+(sp.col-a.col)**2>3.9**2:continue
   take(cast(f,uid));used[uid]=f
   if uid==E:take(out(f+mhold,E))
 b.hostile.coroutines=dose;d=b.run();es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
 r=dict(i=i,battle=bs,map=ms,clear=clear,p=p,k=d['kills'],f=d['through_frame'],stop=d['stop'],dp=d['dp'],alive=list(b.operators),drop=dead.get(sponsor),sponsor=round(b.enemies[sponsor].hp/2**32),
    six=sum(k.startswith(('w0-f5-','w0-f6-')) for k in dead),ground=sum(k.startswith('w0-f8-') for k in dead),a2=sum(k.startswith('w0-f7-') for k in dead),
    loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None),
    eyhits=sum(e.get('target')==sponsor and e['kind'].startswith('volcano') and 'damage' in e for e in es),
    deaths=[(e['frame'],e['operator_id'].split('_')[-1]) for e in es if e['kind']=='operator_defeated' and e['frame']>clear])
 return r,plan(q,add=extra)
if __name__=='__main__':
 n,w,bs,ms,clear,tag,end=map(int,sys.argv[1:]);rng=random.Random(tag);ops=[];best={}
 for i in range(n):
  wt=rng.choices(('F11','E9','D9','C6','F5'),weights=(14,2,2,3,1))[0];mt=rng.choices(('E9','D9','F11','E5','F5','C6'),weights=(10,5,1,1,2,1))[0]
  if mt==wt:mt='E9' if wt!='E9' else 'D9'
  et=rng.choice([t for t in ('F7','F7','F7','F5','E5','D9','E9','F11','C6') if t not in (mt,wt)])
  jt=rng.choices(('E5','F7','D9','E9','F5','F11'),weights=(10,3,1,2,2,1))[0];sc=rng.choice([t for t in ('F5','F5','F5','E5','F7','D9','F11','E9') if t!=jt])
  p=(wt,mt,et,rng.choice(('l','u','r','d')),rng.choice((3,4,8,15,30,60,105,155)),rng.choice((3,6,9,18,40,70,130,190)),rng.choice((3,10,15,36,70,110,180,225)),
     rng.choice(range(3250,3960,21)),rng.choice(range(3190,3770,16)),rng.choice((0,0,1,1,2)),rng.choice(range(3750,4970,39)),rng.choice((180,320,410,448,460,500,620)),
     jt,rng.choice(range(4690,5650,26)),rng.choice(range(5350,5600,18)),sc,rng.choice((6063,6110,6200,6380,6570,6740)),max(clear+3370,rng.choice((6250,6440,6560,6700))),rng.choice(range(225,660,27)),end)
  ops.append((i,bs,ms,clear,p))
 with ProcessPoolExecutor(w) as pool,(here/f'sponsorwin-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as s:
  for r,v in pool.map(sim,ops,chunksize=5):
   if not r:continue
   print(json.dumps(r),file=s);sig=(r['k'],r['six'],r['ground'],bool(r['drop']),tuple(r['alive']));val=(r['f'],-r['sponsor'],r['dp'])
   if val>best.get(sig,()) or r['k']>=32 or r['stop']=='stage_victory_projected':
    best[sig]=max(val,best.get(sig,()));name=f'sponsorwin-{tag}-{r["i"]}';(here/(name+'-request.json')).write_text(json.dumps(v,indent=2),encoding='utf8')
    if r['k']>=35:print(name,r['k'],r['f'],flush=True)
 print('完成',n,len(best),flush=True)
