"""Space the two ally-triggered Mantra grants around the middle gun's firing sequence."""
from cover_central_gun import build
from rolling import *
from pinned_inputs import warm
store_cp=OrderedDict();gun='w0-f9-a1-n0'
def make(q,p):
    m1,m2,bshort,bdone,bfull,snow,t1,fire=p
    v=deepcopy(q); moves=[]
    for a in v['actions']:
        u,f,k=a['operator_id'],a['frame'],a.get('kind','put')
        if k=='skill':
            if u==M and 4000<=f<5200:a=cast(m1,u)
            elif u==M and f>8000:a=cast(m2,u)
            elif u==S and f>8000:a=cast(snow,u)
            elif u==B and f>=7800:continue
            elif u==T and 7200<=f<8000:a=cast(t1,u)
            elif u==E and f>8000:a=cast(fire,u)
        moves.append(a)
    moves.extend([cast(bshort,B),cast(bdone,B),cast(bfull,B),cast(bfull+24,B)])
    return plan(dict(v,actions=moves))
def play(job):
    i,p,war,nav=job;key=p[0],war,nav
    if key not in store_cp:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=war,map_random_seed=nav)
        v=make(q,p)
        if len(store_cp)>=5:store_cp.popitem(last=False)
        store_cp[key]=q,Checkpoint(v,7190)
    q,cp=store_cp[key];v=make(q,p)
    b=cp.node(v['actions']) if cp.playable else cp.prefix
    d=b.run() if cp.playable else cp.prefix_report;es=d['events']
    dead={x['target']:x['frame'] for x in es if x['kind']=='enemy_killed'};loss=next(((x['target'],round(x['hp'])) for x in es if x['kind']=='enemy_escaped'),('',0))
    return dict(i=i,params=p,battle=war,map=nav,k=d['kills'],f=d['through_frame'],stop=d['stop'],loss=loss,h=round(sum(x.hp for x in b.live.values())/2**32)+loss[1],
                gun=dead.get(gun),marks=sum(x['kind']=='artillery_mark' and x['source']==gun for x in es),
                grants=[x['frame'] for x in es if x['kind']=='mantra_palsy_grant' and gun in x['targets'] and x['frame']>7100],
                east=sum(x['kind']=='operator_defeated' and x['operator_id'] in (M,T,W) and 7000<x['frame']<9500 for x in es))
if __name__=='__main__':
    w,tag,num,sets=map(int,sys.argv[1:5]);r=random.Random(tag)
    a=[json.loads(s) for s in (here/'pairs-271330.jsonl').read_bytes().splitlines() if s.endswith(b'}')]
    pool=[v for v in a if v['route']=='nov27-bait-clear-tail' and v['k']>=36];r.shuffle(pool)
    seeds=[(v['battle'],v['map']) for v in pool[:num]]
    for pair in [(551317787,2086239378),(988016593,882973966)]:
        if pair not in seeds:seeds.append(pair)
    base=(4900,8656,7902,8271,8669,8637,7480,8708);opts=[base]
    while len(opts)<sets:
        mid=r.choice((7520,7580,7660,7740,7790,7850,7902));done=mid+r.choice((155,190,235,290,330,369))
        p=(r.choice((4700,4800,4900,4900)),r.choice((7980,8050,8090,8150,8190,8240,8310,8370,8460,8540,8610,8656)),mid,done,
           r.choice((8420,8475,8520,8570,8610,8669,8700)),r.choice((8180,8350,8460,8560,8637)),r.choice((7390,7435,7460,7480,7510)),r.choice((8677,8708,8740)))
        if p not in opts:opts.append(p)
    jobs=[(i,x,war,nav) for war,nav in seeds for i,x in sorted(enumerate(opts),key=lambda k:k[1][0])]
    with ProcessPoolExecutor(w,initializer=warm) as ex,(here/f'central-grants-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for x in ex.map(play,jobs,chunksize=5):print(json.dumps(x),file=log)
