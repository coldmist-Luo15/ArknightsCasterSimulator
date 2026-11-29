"""Hold Logos for the east exit, draw the lethal caster shot, and actually use the fourth wolf skill if ready."""
from rolling import *
from pinned_inputs import warm
mem={}
def check(job):
 i,root,at,t,di,ret,lag,extra,sd=job;r=random.Random(sd)
 if root not in mem:
  q=load(root);mem[root]=q,Checkpoint(q,9050)
 q,cp=mem[root];v=deepcopy(q);v['actions']=[a for a in v['actions'] if a['frame']<9050 or not(a['operator_id']==L or a['operator_id']==T and a.get('kind')=='withdraw')]
 if ret:v=plan(v,add=[out(ret,T)])
 b=cp.node(v['actions']);old=b.hostile.coroutines;fixed=[];bought={};last={};seen={};original=None
 def add(a):fixed.append(a);b.actions[a['frame']].append(a)
 def tick():
  old();f=b.frame
  if f%3:return
  if f>=at and L not in bought and L not in b.operators and f>=b.ready_at[L] and b.dp>=int(b.cards[L]['panel_attributes']['cost']*1.5) and tuple(pos(t).values()) not in b.occupied():
   add(put(f,L,t,di));bought[L]=f
  if f>=10000:
   for u in (S,E,B,M,T,W):
    if u in b.operators or u in bought or f<b.ready_at[u] or b.dp<int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u]))):continue
    tile=next((x for x in extra if tuple(pos(x).values()) not in b.occupied()),None)
    if tile:add(put(f,u,tile,'l'));bought[u]=f;break
  for u,a in tuple(b.operators.items()):
   if u not in b.cards or u!=L and f<9850 or f-last.get(u,-999)<85 or not ready(a,f):continue
   if u==L:
    seen.setdefault(u,f)
    if f-seen[u]<lag:continue
   add(cast(f,u));last[u]=f
 b.hostile.coroutines=tick;d=b.run();ev=d['events'];dead={e['target'] for e in ev if e['kind']=='enemy_killed'}
 end=d['through_frame'];lost=next(((e['target'],round(e['hp'])) for e in ev if e['kind']=='enemy_escaped'),None)
 def hp(k):return 0 if k in dead else round(b.enemies[k].hp/2**32) if k in b.enemies else 96000
 a2=[f'w0-f12-a{x}-n0' for x in (0,1)];guns=['w0-f11-a6-n0','w0-f11-a7-n0'];gr=[f'w0-f13-a{x}-n0' for x in range(5)]
 rec=dict(i=i,root=root,k=d['kills'],f=end,stop=d['stop'],loss=lost,ak=sum(k in dead for k in a2),h2=sum(map(hp,a2)),ground=sum(map(hp,gr)),guns=sum(map(hp,guns)),total=round(sum(x.hp for x in b.live.values())/2**32)+(lost[1] if lost else 0),
          t=t,at=bought.get(L),ls=last.get(L),w=last.get(W),deaths=[(e['frame'],e['operator_id']) for e in ev if e['kind']=='operator_defeated' and e['frame']>10000])
 return rec,plan(v,add=fixed)
if __name__=='__main__':
 n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);save={};jobs=[]
 for i in range(n):
  tile=r.choices(('D9','E9','F7','C6','F5','E5','F11'),weights=(17,20,14,6,6,7,1))[0]
  touch=r.choice(range(9350,10800,9))
  jobs.append((i,r.choice(roots),touch,tile,r.choice('llluuuddr'),r.choice((0,0,0,0,9360,9415,9429,9433,9436,9441,9490)),r.choice((0,0,0,20,45,85,150,240)),r.sample(list(tiles),len(tiles)),r.randrange(2**31)))
 with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'east-exit-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
  for v,q in pool.map(check,jobs,chunksize=5):
   print(json.dumps(v),file=log);key=v['root'],v['ak'],v['k'],v['t']
   scores=((v['f'],-v['total']),(-v['total'],v['f']),(-v['ground'],v['f']))
   if any(x>save.get((key,j),()) for j,x in enumerate(scores)):
    (here/f'east-exit-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
    for j,x in enumerate(scores):save[key,j]=max(x,save.get((key,j),()))
