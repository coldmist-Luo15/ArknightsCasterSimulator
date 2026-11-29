from checkpoint import *
from concurrent.futures import ProcessPoolExecutor
import random

uids={'B':B,'L':L,'E':E,'W':W,'M':M,'T':T}
cache={}
def one(job):
    i,p,bs,ms=job
    cut,slot,snow,sd,sf,withdraw,role,tile,dr,bt,panic,ret,role2,tile2,dr2,wait2,ended=p
    key=cut,slot,bs,ms
    if key not in cache:
        q=plan(base,drop=[a['frame'] for a in base['actions']],squad={L:dict(operator_id=L,skill=slot,module='D'),A:dict(operator_id=T,skill=3,module='X')},
               runes={cut:'global_costrecovery_2'});q.update(battle_random_seed=bs,map_random_seed=ms)
        cache[key]=q,Checkpoint(q,716)
    q,cp=cache[key];start=722;actions=[put(start,S,snow,sd),cast(sf,S)];
    if withdraw:actions.append(out(withdraw,S))
    v=plan(q,add=actions);b=cp.node(v['actions'],end=3550);extra=[];deployed={};done=set();tick=b.hostile.coroutines
    def add(a):b.actions[a['frame']].append(a);extra.append(a)
    def scan():
        tick();f=b.frame
        if f<950 or f%3:return
        for label,loc,face,after,castwait,stop,leave in ((role,tile,dr,1050,bt,panic,ret),(role2,tile2,dr2,wait2,ended,0,0)):
            uid=uids[label]
            if uid in done or f<after:continue
            if uid not in deployed:
                if label==role2 and uids[role] not in deployed:continue
                if b.dp<int(b.cards[uid]['panel_attributes']['cost']) or (pos(loc)['row'],pos(loc)['col']) in b.occupied():continue
                add(put(f,uid,loc,face));deployed[uid]=f
            else:continue
            t=f+castwait;add(cast(t,uid))
            if label=='B' and stop:add(cast(t+stop,B))
            if leave and f+leave>t:add(out(f+leave,uid))
            done.add(uid);break
    b.hostile.coroutines=scan;d=b.run();es=d['events'];dead={e['target'] for e in es if e['kind']=='enemy_killed'}
    core={e.id:round(e.hp/2**32) for e in b.live.values() if e.id.startswith(('w0-f0-','w0-f3-'))}
    r=dict(i=i,p=p,k=d['kills'],f=d['through_frame'],stop=d['stop'],dp=d['dp'],
           front=sum(x.startswith(('w0-f1-','w0-f2-','w0-f3-')) for x in dead),core=core,alive=[a.uid.split('_')[-1] for a in b.operators.values()],
           actions=len(extra),death=[(e['operator_id'].split('_')[-1],e['frame']) for e in es if e['kind']=='operator_defeated']);return r,plan(v,add=extra)

if __name__=='__main__':
    n,w,bs,ms,tag=map(int,sys.argv[1:]);rng=random.Random(tag);opts=set()
    while len(opts)<n:
        cut=rng.choices(('emppnt_level_up_2','char_respawntime_2','airforce_lazerd_2','emppnt_more_2'),weights=(7,3,2,1))[0];s=rng.choices(('E5','F7','F5','D9','C6','E9'),weights=(4,5,3,1,3,1))[0]
        a=rng.choices(('L','B','E','W','T'),weights=(6,5,4,2,1))[0];u=rng.choice([z for z in uids if z!=a]);slot=rng.choice((2,2,3))
        loc=rng.choice(('F5','E5','F7','D9','E9','F11','C6'));loc2=rng.choice(('C6','F7','E9','F5','E5','F11','D9'))
        cd={'L':rng.choice(range(303 if slot==2 else 454,830,32)),'B':rng.choice(range(37,320,31)),'E':rng.choice((325,385,440,525,650)),
            'T':rng.choice((302,350,420)), 'M':rng.choice((655,720)), 'W':rng.choice((365,410,480,610))}
        opts.add((cut,slot,s,rng.choice(('l','r','d','u')),rng.choice(range(965,1080,12)),rng.choice((0,0,0,0,1535,1620,1680,1740,1850,1960,2070,2200)),
                 a,loc,rng.choice(('l','r','u','d')),cd[a],rng.choice((0,0,0,95,190,320)),rng.choice((0,0,0,650,880,1100,1350)),
                 u,loc2,rng.choice(('l','r','d','u')),rng.choice(range(1840,2950,125)),cd[u]))
    opts=sorted(opts);rng.shuffle(opts);scores={}
    with ProcessPoolExecutor(w) as pool,(here/f'economy-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as outlog:
        for r,v in pool.map(one,[(i,p,bs,ms) for i,p in enumerate(opts)],chunksize=4):
            print(json.dumps(r,ensure_ascii=False),file=outlog)
            if r['stop']=='requested_frame' and r['front']>=10:
                sig=(r['p'][0],r['p'][6],tuple(sorted(r['alive'])),r['p'][2]);value=(r['front'],r['k'],-sum(r['core'].values()),r['dp'])
                if value>scores.get(sig,()):
                    scores[sig]=value;name=f'economy-{tag}-{r["i"]}';(here/(name+'-request.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
    print('完成',n,'类开局',len(scores),flush=True)
