"""Prevent the F2900 artillery mark from killing Logos on the earlier-moving map seeds."""
from rolling import *
from pinned_inputs import warm
memo={}
def check(job):
    i,root,u,loc,place,bp,cutpress,full,tl,lp,guard,sd=job;r=random.Random(sd)
    if root not in memo:
        q=load(root);memo[root]=q,Checkpoint(q,1660)
    q,cp=memo[root];source=[a.copy() for a in q['actions'] if not(a['operator_id']==B and a.get('kind')=='skill' and 1700<=a['frame']<3200)]
    source.extend(cast(f,B) for f in (bp,cutpress,full) if f)
    for a in source:
        if a['operator_id']==L and a['frame']==2743:a['frame']=lp
        if a['operator_id']==T and a['frame']==2700:a['frame']=tl
    if u:
        source=[a for a in source if not(a['operator_id']==u and 3000<=a['frame']<4000)]
    v=dict(q,actions=sorted(source,key=lambda a:a['frame']))
    b=cp.node(v['actions']);tick=b.hostile.coroutines;additions=[];paid=None;used=0;ret=None;bought2=None;last={};marked=False
    dr=r.choice(('l','u','d','r'));second=r.choice(('E9','F11','C6','D9','F7'));sp=r.choice((0,0,6,18,45,90))
    def add(a):additions.append(a);b.actions[a['frame']].append(a)
    def play():
        nonlocal paid,used,ret,bought2,marked
        tick();f=b.frame
        if not u:return
        if paid is None and f>=place and f<3100:
            xy=tuple(pos(loc).values())
            if b.dp>=int(b.cards[u]['panel_attributes']['cost']) and xy not in b.occupied():
                add(put(f,u,loc,dr));paid=f
        if paid and u in b.operators and not ret and f<4300:
            a=b.operators[u]
            if used==0 and ready(a,f):
                if 'ready' not in last:last['ready']=f
                if f>=last['ready']+sp:add(cast(f,u));used=1
            hits=[impact for impact,_,center,_,profile in b.hostile.shells if (a.row-center[0])**2+(a.col-center[1])**2<=(profile['splash']+.05)**2]
            if hits:marked=True
            if guard==1 and hits and f>=min(hits)-3 or guard==2 and hits and f>=min(hits)-55 or guard==3 and used and f>2990:
                add(out(f,u));ret=f
        if ret and u!=E and bought2 is None and f>=max(6100,b.ready_at[u]) and b.dp>=int(b.cards[u]['panel_attributes']['cost']*1.5):
            choice=next((t for t in (second,'E9','F11','D9','F7','C6','E5','F5') if tuple(pos(t).values()) not in b.occupied()),None)
            if choice:add(put(f,u,choice,'l'));bought2=f
        if u in b.operators and f>=4100 and f%9==0 and ready(b.operators[u],f) and f-last.get(u,-999)>450:
            if not any(a['operator_id']==u and a.get('kind')=='skill' and f<=a['frame']<f+430 for a in v['actions']):
                add(cast(f,u));last[u]=f
    b.hostile.coroutines=play;d=b.run();ev=d['events'];kills={e['target']:e['frame'] for e in ev if e['kind']=='enemy_killed'};shots=[e for e in ev if e['kind']=='artillery_mark' and e.get('source')=='w0-f0-a9-n0'];loss=next(((e['target'],round(e['hp'])) for e in ev if e['kind']=='enemy_escaped'),('',0))
    rec=dict(i=i,root=root,u=u or '',site=loc,p=paid,ret=ret,bought2=bought2,skill=used,mark=next(((e['frame'],e['target']) for e in shots),None),gun=kills.get('w0-f0-a9-n0'),sponsor=kills.get('w0-f4-a0-n0'),
         k=d['kills'],f=d['through_frame'],stop=d['stop'],loss=loss,h=round(sum(x.hp for x in b.live.values())/2**32)+loss[1])
    return rec,plan(v,add=additions)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={}
    jobs=[]
    for i in range(n):
        u=r.choices((None,E,M,W),weights=(4,7,3,2))[0];bp=r.choice(range(1760,2125,13));stop=r.choice(range(max(bp+95,2080),2400,9))
        full=r.choice(range(max(stop+53,2230),2510,7))
        jobs.append((i,r.choice(roots),u,r.choice(('D9','E9','F11','C6','F11','D9')),r.choice(range(2460,2940,5)),bp,stop,full,r.choice((2650,2700,2800,2885,2940,3000,3040)),r.choice((2710,2730,2741,2743,2755,2780,2810)),r.choice((0,1,1,2,3)),r.randrange(2**30)))
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'first-mark-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as outlog:
        for v,q in pool.map(check,jobs,chunksize=3):
            print(json.dumps(v),file=outlog);key=v['root'],v['u'],v['k'],bool(v['gun']),bool(v['sponsor']);cand=(v['f'],-v['h'])
            if cand>best.get(key,()):
                best[key]=cand;(here/f'first-mark-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
