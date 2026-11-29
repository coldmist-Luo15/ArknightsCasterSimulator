"""Explore legal future player inputs at short battle checkpoints and save fixed timelines."""
from checkpoint import *
from collections import Counter,OrderedDict
from concurrent.futures import ProcessPoolExecutor
import random

memory=OrderedDict()
tiles=('C6','F5','E5','F7','D9','E9','F11')
actors={i.split('_')[-1]:i for i in (S,W,M,E,B,L,A,N,T)}

def ready(a,f):
 h=a.handler;uid=a.uid
 if uid==B:return not h.chant and h.mana>=8 and f>=h.born
 if uid==A and h.mode!='ordinary':return False
 if uid==S and (h.active or h.cast is not None):return False
 if uid in (W,T) and h.active:return False
 if uid==L and h.end is not None and f<=h.end:return False
 if uid in (E,M,T) and h.mode is not None:return False
 if uid=='char_377_gdglow' and h.mode is not None:return False
 if uid==W and (getattr(h,'spell',None) is not None or f<h.unblock):return False
 info=a.card['skill_row']['spData']
 return h.gauge.state.points>=info['spCost'] and f>=max(getattr(h,'born_end',0),getattr(h,'born_until',0),getattr(h,'born',0) if isinstance(getattr(h,'born',0),int) else 0)

def simulate(job):
 i,root,start,end,seed,group=job;rng=random.Random(seed)
 key=root,start
 if key not in memory:
    q=load(root);q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>=start]);cp=Checkpoint(q,start)
    if len(memory)>=11:memory.popitem(last=False)
    memory[key]=q,cp
 else:q,cp=memory[key]
 if not cp.playable:return None,None
 b=cp.node(q['actions'],end=end if end else None)
 primary=[u for u in b.cards if u not in b.operators];rng.shuffle(primary)
 primary.sort(key=lambda u:rng.uniform(-580,580)+max(0,b.ready_at[u]-start))
 order=primary+[u for u in b.cards if u in b.operators]
 dirs={};spots={};hold={};first={};trigger={};cut={};reserve=rng.choice((0,0,0,0,4,8,13))
 opts={'C6':('l','u','r','r'),'F5':('d','r','r'),'E5':('r','u','l','d'),'F7':('l','r','d','r'),'D9':('l','u','d','l'),'E9':('l','d','u','l'),'F11':('l','d','l','d')}
 near= {'upper':('F7','E9','F11','D9'), 'left':('F5','C6','E5','F7'), 'lower':('D9','C6','F7','E9'), 'all':tiles}[group]
 for u in b.cards:
    spots[u]=list(tiles);rng.shuffle(spots[u])
    if rng.random()<.78:
      favored=rng.choice(near);spots[u].remove(favored);spots[u].insert(0,favored)
    dirs[u]={t:rng.choice(opts[t]) for t in tiles}
    first[u]=start+rng.choice((0,0,0,30,60,105,145,190,260,350,460,590))
    trigger[u]=start+rng.choice((0,0,0,40,100,180,260,405,570))
    hold[u]=rng.choice((0,0,0,0,55,100,190,260,420))
    cut[u]=rng.choice((0,0,0,0,0,0,95,165,265,370)) if u==B else 0
 jpref=list(near)+list(tiles)
 ground='token_build_a' in q['recal_rune_ids']
 if ground:jpref+=['E10','D10','F9','F10','E8','D7']*2
 jf=rng.choice(jpref);jfirst=start+rng.choice((0,0,110,220,340,520,1000,1800));protect=rng.choice((0,0,0,1,1,2))
 if protect and rng.random()<.5:
    u=rng.choice(order[:max(1,min(2,len(order)))]);first[u]=start
 extra=[];tick=b.hostile.coroutines;placed={};casted={};withdrew=set();seenready={};tickstep=rng.choice((8,10,12,15))
 def append(action):
    b.actions[action['frame']].append(action);extra.append(action)
 def clock():
    tick();f=b.frame
    if protect and (f-start)%4==0:
       for hit,src,center,atk,profile in b.hostile.shells:
          if 1<=hit-f<=12:
             for a in list(b.operators.values()):
                if a.uid not in b.cards or a.uid in withdrew or a.uid==S and getattr(a.handler,'blessing',False):continue
                if (a.row-center[0])**2+(a.col-center[1])**2>(profile['splash']+.08)**2:continue
                if protect==1 and a.uid in (S,W,L):continue
                append(out(f,a.uid));withdrew.add(a.uid)
    if (f-start)%tickstep:return
    used=b.occupied()
    if any(hasattr(a.handler,'active_relay_cells') for a in b.operators.values()):
       used=used.union(*(a.handler.active_relay_cells() for a in b.operators.values() if hasattr(a.handler,'active_relay_cells')))
    buying=None
    if f>=jfirst and b.inventory.get(J,0) and b.dp>=40 and J not in placed:
       dest=pos(jf)
       if (dest['row'],dest['col']) not in used:
          append(put(f,J,jf,'l'));placed[J]=f;buying=J
    if buying is None:
      for u in order:
       if u in b.operators or u in placed or u in withdrew or f<max(first[u],b.ready_at[u]):continue
       cost=int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
       if b.dp<cost+reserve:continue
       if len([a for a in b.operators.values() if a.uid!=J])>=b.scene.level['options']['characterLimit']:continue
       tile=next((t for t in spots[u] if ((ord(t[0])-65,int(t[1:])-1) not in used)),None)
       if tile:
          append(put(f,u,tile,dirs[u][tile]));placed[u]=f
       break
    for u,a in tuple(b.operators.items()):
       if u not in b.cards or u in withdrew or f<trigger[u] or f<casted.get(u,-900)-10:continue
       if not ready(a,f):
          seenready.pop(u,None);continue
       seenready.setdefault(u,f)
       if f-seenready[u]<hold[u] or f-casted.get(u,-900)<100:continue
       # Schedule the re-press together with the first input. The formal player adapter reads both.
       append(cast(f,u));casted[u]=f
       if cut[u]:append(cast(f+cut[u],u))
 b.hostile.coroutines=clock;d=b.run();es=d['events']
 # A rejected attempt contributes no input to the next search stage.
 dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
 loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None)
 after=[e for e in es if e['frame']>=start and e['kind']=='deploy_rejected']
 if after:raise ValueError((root,i,after[:2]))
 live={e.id:round(e.hp/2**32) for e in b.live.values()}
 ref=[e for e in es if e['frame']>=start and e['kind'].endswith('_rejected') and e.get('operator_id')]
 rejected={(e['frame'],e['operator_id']) for e in ref}
 extra=[a for a in extra if (a['frame'],a['operator_id']) not in rejected]
 equity=b.dp+sum(a.paid for a in b.operators.values() if a.uid!=J)
 r=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],loss=loss,drop=dead.get('w0-f4-a0-n0'),jam=any(a.uid==J for a in b.operators.values()),
        alive=[u for u in b.cards if u in b.operators],equity=equity,dp=b.dp,core={e:h for e,h in live.items() if e.startswith('w0-f0-')},
        early={e:h for e,h in live.items() if e.startswith(('w0-f1-','w0-f2-','w0-f3-','w0-f5-','w0-f6-','w0-f8-'))},
        six=sum(k.startswith(('w0-f5-','w0-f6-')) for k in dead),frost=round(b.enemies['w0-f0-a3-n0'].hp/2**32),
        a2=sum(k.startswith('w0-f7-') for k in dead),ops=len(extra))
 return r,plan(q,add=extra)

if __name__=='__main__':
 n,w,start,end,tag=map(int,sys.argv[1:6]);roots=sys.argv[6:];rng=random.Random(tag);jobs=[];best={}
 for i in range(n):
    jobs.append((i,rng.choice(roots),start,end,rng.randrange(2**31),rng.choice(('upper','upper','left','lower','all'))))
 with ProcessPoolExecutor(w) as pool,(here/f'rolling-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as s:
  for r,v in pool.map(simulate,jobs,chunksize=6):
   if not r:continue
   print(json.dumps(r),file=s)
   sig=(r['root'],r['stop'],r['k'],r['six'],r['jam'],tuple(r['alive']))
   val=(r['f'],int(bool(r['drop'])),-sum(r['early'].values()),-sum(r['core'].values()),r['equity'])
   if val>best.get(sig,()) or r['stop']=='stage_victory_projected':
    best[sig]=val;name=f'rolling-{tag}-{r["i"]}';(here/(name+'-request.json')).write_text(json.dumps(v,indent=2),encoding='utf8')
    if r['stop']=='stage_victory_projected':print('胜',name,r['k'],r['f'],flush=True)
 print('完成',n,len(best),flush=True)
