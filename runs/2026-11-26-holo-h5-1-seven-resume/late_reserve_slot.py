"""Save a real third deployment for the northern cannon and the last ground casters."""
from rolling import *
from experiment_rows import run_rows
cache=OrderedDict()

def make(q,p):
    u,leave,reup,tile,direction,castlag,w3,tf,precast=p
    ops=[]
    for a in q['actions']:
        op,f,k=a['operator_id'],a['frame'],a.get('kind','put')
        if op==u and leave<=f<10500 and k=='skill':continue
        if op==W and k=='skill' and 9031<=f<9300:continue
        if op==T and f==9550:a=cast(tf,T)
        if op==E and u==E and f==8473:a=put(7270,E,'C6','l')
        if op==B and u==B and precast and f in (7305,7461):continue
        ops.append(a)
    if precast:
        ops.append(cast(precast,u))
    ops.extend((out(leave,u),put(reup,u,tile,direction)))
    if u==B:
        ops.append(cast(reup+castlag,u))
    else:
        ops.extend(cast(t,u) for t in range(reup+castlag,reup+castlag+240,12))
    for f,op in ((w3,W),(w3+2280,W),(tf,T)):
        ops.extend(cast(t,op) for t in range(f,f+190,10))
    return plan(dict(q,actions=ops))

def evaluate(job):
    i,p,war,nav=job
    if (war,nav) not in cache:
        q=load('nov27-wolf-heading-d');q.update(battle_random_seed=war,map_random_seed=nav)
        if len(cache)>=3:cache.popitem(last=False)
        cache[war,nav]=q,Checkpoint(q,5900)
    q,cp=cache[war,nav];v=make(q,p) if i else q
    if cp.playable:b=cp.node(v['actions']);d=b.run()
    else:d=cp.prefix_report
    es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    if d['stop']=='stage_victory_projected' and i:
        (here/f'reserve-{i}-{war}-{nav}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
    return dict(i=i,params=p,battle=war,map=nav,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                north=dead.get('w0-f11-a7-n0'),south=dead.get('w0-f11-a6-n0'),
                loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None))

if __name__=='__main__':
    w,tag,sets=map(int,sys.argv[1:]);r=random.Random(tag)
    opts=[()]
    for uid,leave,site in [(S,6740,'F5'),(S,6890,'E5'),(S,7050,'F7'),(B,7470,'F5'),(B,7580,'F7'),(B,7700,'E5'),(E,7790,'F7')]:
        cd=3361 if uid==B else 3676
        for head in ('l','r','u','d'):
            opts.append((uid,leave,leave+cd,site,head,60 if uid==B else 180,9031,9550,0 if uid!=E else 7540))
    while len(opts)<sets:
        uid=r.choice((S,S,B,B,E));cd=3361 if uid==B else 3676
        leave=r.randrange(6610,7530,9) if uid==S else r.randrange(7380,7920,9)
        spot=r.choice(('F5','E5','F7','C6','E9','D9'));head=r.choice('ldur')
        opt=(uid,leave,leave+cd+r.choice((2,30,100,190)),spot,head,r.choice((50,120,180,230)),r.choice((9000,9031,9140,9290)),r.choice((9520,9550,9610)),
             (leave-r.choice((218,460,510)) if uid==B else 7520 if uid==E else 0))
        if opt not in opts:opts.append(opt)
    rows=[json.loads(l) for l in (here/'wolf-origin-271351.jsonl').read_bytes().splitlines()]
    seeds=list(dict.fromkeys([(299196511,1672095373),*[(v['battle'],v['map']) for v in rows if v['i']==2 and v['k']>=50]]))
    run_rows(here/f'reserve-slot-{tag}.jsonl',evaluate,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
