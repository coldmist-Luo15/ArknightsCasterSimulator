"""Swap only after Marcille's last paid explosion or Mantra's final paralysis pulse, while Logos can still charge S2."""
from rolling import *
from pinned_inputs import warm
mem={}
def sample(job):
    i,root,retL,target,lag,angle,press,sd=job;r=random.Random(sd);key=root,retL
    if key not in mem:
        q=load(root)
        if retL:q=plan(q,add=[out(retL,L)])
        mem[key]=q,Checkpoint(q,8670)
    q,cp=mem[key]
    if not cp.playable:return None,None
    v=deepcopy(q);v['actions']=[a for a in q['actions'] if a['frame']<8670 or a['operator_id']!=L and not(a['operator_id']==target and a.get('kind')=='withdraw')]
    b=cp.node(v['actions']);base=b.hostile.coroutines;fixed=[];sold=None;drop=None;readyf=None;last={};bought={};marker=None;last_hit=0;watch=r.choice((True,True,False))
    endstun=r.choice((0,3,9,35,70));floor=r.choice((8910,8960,9010,9050,9070,9090,9120,9150,9190,9230,9260,9340))
    site='F7' if target==B else 'D9' if target==T else 'C6';extra=r.sample(list(tiles),len(tiles))
    def add(a):b.actions[a['frame']].append(a);fixed.append(a)
    def clock():
        nonlocal sold,drop,readyf,marker,last_hit
        base();f=b.frame
        if f<8830:return
        a=b.operators.get(target)
        if a and marker is None:
            if target==B:
                # The charged S3 schedules every paid explosion at commit.
                times=[t for t,rows in a.handler.events.items() if any(e['kind']=='explosion_reach' for e in rows)]
                if len(times)>=4:marker=max(times)
            elif target==T and a.handler.active and a.handler.end is not None:marker=a.handler.end
            elif target==E and a.handler.mode is not None:marker=f+150
        at=max(floor, (marker+lag if marker is not None else floor+lag))
        if drop is None and f>=max(at,b.ready_at[L]):
            xy=tuple(pos(site).values());occ=next((z for z in b.operators.values() if (z.row,z.col)==xy),None)
            if not occ or occ.uid==target:
                cost=int(b.cards[L]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[L])))
                if b.dp+(min(occ.paid//2,int(occ.card['panel_attributes']['cost'])) if occ else 0)>=cost:
                    if occ:add(out(f,target));sold=f
                    add(put(f,L,site,angle));drop=f
        if drop and L in b.operators and L not in last and ready(b.operators[L],f):
            if readyf is None:readyf=f
            if f>=readyf+press:
                add(cast(f,L));last[L]=f
        if f>=9710 and f%6==0:
            for u,a in tuple(b.operators.items()):
                if u in b.cards and f-last.get(u,-999)>120 and ready(a,f):add(cast(f,u));last[u]=f
            if f>=10040:
                for u in (E,L,B,S,M,W,T):
                    if u in b.operators or u in bought or f<b.ready_at[u] or b.dp<int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u]))):continue
                    tile=next((t for t in extra if tuple(pos(t).values()) not in b.occupied()),None)
                    if tile:add(put(f,u,tile,'l'));bought[u]=f;break
    b.hostile.coroutines=clock;d=b.run();events=d['events'];dead={e['target'] for e in events if e['kind']=='enemy_killed'};leak=next(((e['target'],round(e['hp'])) for e in events if e['kind']=='enemy_escaped'),('',0))
    rec=dict(i=i,root=root,u=target,sold=sold,drop=drop,skill=last.get(L),k=d['kills'],f=d['through_frame'],stop=d['stop'],h=round(sum(x.hp for x in b.live.values())/2**32)+leak[1],loss=leak,
        a2=sum(x.startswith('w0-f12-') for x in dead),low=sum(f'w0-f11-a{j}-n0' in dead for j in (8,9,10)),marker=marker)
    return rec,plan(v,add=fixed)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={}
    jobs=[(i,r.choice(roots),r.choice((0,0,0,4900,5150,5230)),r.choices((B,T,E),weights=(8,5,1))[0],r.choice((-85,-48,-22,-12,-5,-1,0,1,4,9,25,55,110,195)),r.choice('lluuddr'),r.choice((0,0,0,2,12,35,75,130)),r.getrandbits(31)) for i in range(n)]
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'clean-handoff-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as fp:
        for v,q in pool.map(sample,jobs,chunksize=4):
            if v is None:continue
            print(json.dumps(v),file=fp);key=v['root'],v['u'],v['a2'],v['low'],v['k'];vals=((v['f'],-v['h']),(-v['h'],v['f']))
            if any(s>best.get((key,j),()) for j,s in enumerate(vals)):
                (here/f'clean-handoff-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,s in enumerate(vals):best[key,j]=max(s,best.get((key,j),()))
