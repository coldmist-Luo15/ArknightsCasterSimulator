"""Seek a legal handoff to Eyja on an occupied east platform and record actual Volcano damage."""
from rolling import *
from pinned_inputs import warm

cache = OrderedDict()
runner = 'w0-f13-a1-n0'

def play(job):
    i, root, retreat, sd = job
    r = random.Random(sd)
    key = root, retreat
    if key not in cache:
        q = load(root)
        if retreat:
            q = plan(q, add=[out(retreat,L)])
        if len(cache) >= 8: cache.popitem(last=False)
        cache[key] = q, Checkpoint(q,7800)
    q, cp = cache[key]
    moves = [a for a in q['actions'] if a['frame']<7800 or a['operator_id'] not in (L,E)]
    v = plan(dict(q,actions=moves))
    b = cp.node(moves)
    old=b.hostile.coroutines; extra=[]; deployed={}; pressed={}; first={}
    e_tile=r.choices(('D9','E9','F7','F5','E5'),weights=(7,10,6,1,1))[0]
    e_at=r.choice((8980,9100,9260,9340,9410,9500,9560,9600,9670,9720,9810,9890,9970,10040))
    l_tile=r.choices(('C6','E5','F7','D9'),weights=(22,3,2,1))[0]
    at={L:r.randrange(7850,8530,6),E:e_at}
    tile={L:l_tile,E:e_tile}; head={L:r.choice('ddduurll'),E:r.choice('lluurd')}
    hold={L:r.choice((0,0,0,50,170,320)),E:r.choice((0,0,0,35,80,160))}
    def add(a):
        extra.append(a); b.actions[a['frame']].append(a)
    def tick():
        old();f=b.frame
        if f%3:return
        for u in (L,E):
            a=b.operators.get(u)
            if u in deployed:
                if a and u not in pressed and ready(a,f):
                    first.setdefault(u,f)
                    if f>=first[u]+hold[u]:
                        add(cast(f,u));pressed[u]=f
                continue
            if a or f<max(at[u],b.ready_at[u]):continue
            xy=tuple(pos(tile[u]).values())
            who=next((p for p in b.operators.values() if (p.row,p.col)==xy),None)
            if who and (u==L or who.uid not in (J,M,T,B,S)):continue
            refund=min(who.paid//2,int(who.card['panel_attributes']['cost'])) if who else 0
            cost=int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
            if b.dp+refund<cost:continue
            if who:add(dict(out(f,who.uid),instance_id=who.key))
            add(put(f,u,tile[u],head[u]));deployed[u]=f
    b.hostile.coroutines=tick
    d=b.run();es=d['events']
    dead={x['target'] for x in es if x['kind']=='enemy_killed'}
    loss=next(((x['target'],round(x['hp'])) for x in es if x['kind']=='enemy_escaped'),('',0))
    hp=lambda k:0 if k in dead else round(b.enemies[k].hp/2**32) if k in b.enemies else 54000
    air=[f'w0-f11-a{n}-n0' for n in (8,9,10)]+[f'w0-f12-a{n}-n0' for n in (0,1)]
    rec=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],life=d['remaining_life'],unresolved=d['combat_unresolved'],
        h=round(sum(x.hp for x in b.live.values())/2**32)+loss[1],loss=loss,air=sum(k in dead for k in air),runner=hp(runner),airhp=sum(map(hp,air)),
        fire=next((x['frame'] for x in es if x['kind']=='volcano_mode' and x['frame']>=7800),None),land=deployed.get(E),tile=e_tile,
        eyjadmg=round(sum(x['damage'] for x in es if x['kind']=='volcano_hit' and x['target']==runner)))
    return rec,plan(v,add=extra)

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:4]); roots=sys.argv[4:]; rng=random.Random(tag);jobs=[];best={}
    for i in range(n):jobs.append((i,rng.choice(roots),rng.choice((4199,4380,4800,5250,0)),rng.getrandbits(30)))
    jobs.sort(key=lambda a:(a[1],a[2]))
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'east-relief-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(play,jobs,chunksize=4):
            print(json.dumps(v),file=log);key=v['root'],v['tile'],v['air'],bool(v['fire'])
            ranks=((v['k'],-v['h']),(-v['runner']-.13*v['h'],v['f']),(-v['airhp']-.2*v['h'],v['k']),(v['eyjadmg'],-v['h']))
            if v['stop']=='stage_victory_projected' or any(s>best.get((key,j),()) for j,s in enumerate(ranks)):
                (here/f'east-relief-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,s in enumerate(ranks):best[key,j]=max(s,best.get((key,j),()))
