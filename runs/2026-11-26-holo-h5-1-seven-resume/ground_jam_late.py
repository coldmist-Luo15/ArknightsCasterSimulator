"""Pay for the main squad before placing a ground jammer away from Snow's artillery splash."""
from rolling import *
from experiment_rows import run_rows
memory=OrderedDict()

def build(q,p):
    tile,when,lout,et,edir,eland,efirst,esecond,scast,w2,anticannon=p
    ops=[]
    for a in q['actions']:
        u,f,k=a['operator_id'],a['frame'],a.get('kind','put')
        if f==5415 and u==J:a=put(when,J,tile,'l')
        if f==5448 and u==S:a=put(5353,S,'F5','r')
        if f==5736 and u==S:a=cast(scast,S)
        if f==5754 and u==L:a=out(lout,L)
        if f==8473 and u==E:a=put(eland,E,et,edir)
        if f==8708 and u==E:a=cast(esecond,E)
        if f==6642 and u==W:a=cast(w2,W)
        ops.append(a)
    for start,u in ((efirst,E),(esecond,E),(scast,S),(w2,W),(9031,W),(9550,T),(9876,L)):
        ops.extend(cast(t,u) for t in range(start,start+185,12))
    return plan(dict(q,actions=ops))

def play(job):
    i,p,war,nav=job
    anti=p[-1] if i else False
    if (war,nav,anti) not in memory:
        q=load('nov27-bait-clear-tail')
        changes={'token_build_b':'token_build_a'}
        if anti:changes['enemy_silenceImmue_a']='enemy_silenceImmue_b'
        q=plan(q,runes=changes)
        q.update(battle_random_seed=war,map_random_seed=nav)
        if len(memory)>=4:memory.popitem(last=False)
        memory[war,nav,anti]=q,Checkpoint(q,4310)
    q,cp=memory[war,nav,anti];v=build(q,p)
    if cp.playable:
        b=cp.node(v['actions']);d=b.run()
    else:d=cp.prefix_report
    es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=war,map=nav,k=d['kills'],f=d['through_frame'],stop=d['stop'],gun=dead.get('w0-f9-a1-n0'),
                J=next((e['frame'] for e in es if e['kind']=='deploy' and e['operator_id']==J),None),
                loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None),
                missing=[(e['frame'],e['operator_id'],e['reason']) for e in es if e['kind']=='deploy_rejected' and e['frame']>=5340])

if __name__=='__main__':
    w,tag,n,sets=map(int,sys.argv[1:]);r=random.Random(tag)
    opts=[]
    for tile in ('D6','D7','C7','E7','E8','D10'):
        for anti in (False,True):
            opts.append((tile,7650,4370,'C6','r',6740,7040,9000,5540,6400,anti))
    while len(opts)<sets:
        opts.append((r.choice(('D6','D7','C7','E6','E7','E8','D10','C10','F8')),r.choice((6610,7070,7470,7640,7850,8050,8320)),
                     r.choice((4370,4900,5300,5754)),'C6',r.choice('lrd'),r.choice((6635,6740,6910,7080)),
                     r.choice((6880,7060,7180,7350)),r.choice((8890,9050,9180)),r.choice((5540,5600,5680)),
                     r.choice((6030,6230,6380,6500,6642)),r.choice((False,True))))
    rows=[json.loads(l) for l in (here/'pairs-271330.jsonl').read_bytes().splitlines()]
    pool=[(v['battle'],v['map']) for v in rows if v['route']=='nov27-bait-clear-tail' and v['k']>=36]
    r.shuffle(pool)
    seeds=list(dict.fromkeys([(304125712,365853692),(58213563,1221901548),(551317787,2086239378),*pool[:n]]))
    run_rows(here/f'ground-jam-{tag}.jsonl',play,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
