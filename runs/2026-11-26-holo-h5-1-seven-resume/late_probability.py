"""Compare the same Mantra/Marcille and late skill windows across development battles."""
from rolling import *
from pinned_inputs import warm
mem=OrderedDict()

def variant(q,settings,late_only=True):
    t1,b1,b2,e,w,sell,retry=settings
    moves=[]
    for x in q['actions']:
        a=x.copy();u,f,k=a['operator_id'],a['frame'],a.get('kind','put')
        if f>=7200:
            if u==T and k=='skill' and f<8100:a['frame']=t1
            if u==B and k=='skill' and 7430<=f<=7540:a['frame']=b1
            if u==B and k=='skill' and 8100<=f<8360:a['frame']=b2
            if u==E and k=='skill' and f>8150:a['frame']=e
            if u==W and k=='skill' and f>=8450:a['frame']=w
            if u in (M,L) and f==9576:a['frame']=sell
            if u==L and k=='skill' and f>9600:a['frame']=sell+300
        moves.append(a)
        if retry and k=='skill' and u in (W,E,T,M,L,S) and (f>=7200 if late_only else f>=3300):
            moves.extend(cast(a['frame']+delay,u) for delay in (8,22,50,95,155,220))
    return plan(dict(q,actions=moves))

def play(job):
    i,setting,war,nav=job
    if (war,nav) not in mem:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=war,map_random_seed=nav)
        if len(mem)>=5:mem.popitem(last=False)
        mem[war,nav]=q,Checkpoint(q,7190)
    q,cp=mem[war,nav];v=variant(q,setting)
    if cp.playable:b=cp.node(v['actions']);d=b.run()
    else:b=cp.prefix;d=cp.prefix_report
    es=d['events'];loss=next(((x['target'],round(x['hp'])) for x in es if x['kind']=='enemy_escaped'),('',0))
    dead={x['target'] for x in es if x['kind']=='enemy_killed'}
    return dict(i=i,params=setting,battle=war,map=nav,k=d['kills'],f=d['through_frame'],stop=d['stop'],loss=loss,
                h=round(sum(x.hp for x in b.live.values())/2**32)+loss[1],life=d['remaining_life'],unresolved=d['combat_unresolved'],
                empty=len(d['remaining']),early=any(x['kind']=='operator_defeated' and x['operator_id']==T and x['frame']<8500 for x in es),
                wing=sum(x.startswith(('w0-f11-','w0-f12-')) for x in dead),
                grants=sum(x['kind']=='mantra_palsy_grant' and 7340<x['frame']<7600 for x in es))

if __name__=='__main__':
    workers,tag,num,sets=map(int,sys.argv[1:5]);r=random.Random(tag)
    rows=[json.loads(s) for s in (here/'pairs-271330.jsonl').read_bytes().splitlines() if s.endswith(b'}')]
    valid=[x for x in rows if x['route']=='nov27-bait-clear-tail' and x['k']>=36]
    r.shuffle(valid);seeds=[(v['battle'],v['map']) for v in valid[:num]]
    for pair in [(551317787,2086239378),(988016593,882973966)]:
        if pair not in seeds:seeds.append(pair)
    basic=(7460,7461,8271,8708,9031,9576)
    options=[(*basic,False),(*basic,True),(7440,7461,8271,8708,9031,9576,True),(7460,7480,8271,8708,9031,9576,True)]
    while len(options)<sets:
        t=r.choice((7350,7390,7410,7430,7440,7453,7460,7468,7477,7510))
        bf=r.choice((7457,7461,7474,7484,7507,7535))
        x=(t,bf,r.choice((8055,8105,8160,8210,8254,8271,8290)),r.choice((8610,8650,8677,8708,8740,8780)),
           r.choice((8975,9000,9025,9031,9055,9097,9130)),r.choice((9510,9549,9576,9582,9625,9700)),True)
        if x not in options:options.append(x)
    jobs=[(i,s,war,nav) for war,nav in seeds for i,s in enumerate(options)]
    from experiment_rows import run_rows
    run_rows(here/f'late-probability-{tag}.jsonl',play,jobs,workers)
