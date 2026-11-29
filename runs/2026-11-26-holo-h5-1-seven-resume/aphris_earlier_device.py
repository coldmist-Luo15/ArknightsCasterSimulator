"""Spend the reliably acquired jammer before the first unprotected fast drone group."""
from rolling import *
from experiment_rows import run_rows
cache=OrderedDict()

def work(job):
    i,p,a,b=job;name,site,f,snow,mcast=p
    key=name,a,b
    if key not in cache:
        q=load(name);q.update(battle_random_seed=a,map_random_seed=b)
        if len(cache)>=4:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,4340)
    q,cp=cache[key];copy=[]
    for x in q['actions']:
        uid,t=x['operator_id'],x['frame']
        if uid==J and t==5415:x=put(f,J,site,'l')
        if uid==S and t==5448 and site=='F5':x=put(t,S,'E5','r')
        if uid==S and t==5736:x=cast(snow,S)
        if uid==M and t==4900:x=cast(mcast,M)
        copy.append(x)
    v=plan(dict(q,actions=copy))
    if cp.playable:d=cp.node(v['actions']).run()
    else:d=cp.prefix_report
    if d['stop']=='stage_victory_projected':
        (here/f'aphris-early-device-{i}-{a}-{b}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
    es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],drop=dead.get('w0-f4-a0-n0'),
                loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None))

if __name__=='__main__':
    w,tag=map(int,sys.argv[1:]);opts=[]
    for root in ('nov27-aphris-joined-60','nov27-aphris-joined-65'):
        opts.append((root,'E5',5415,5736,4900))
        for place in ('E5','F5','C6'):
            for f in (4470,4680,4890,5110):
                for m in (4750,4900,5140):
                    opts.append((root,place,f,5736,m))
    all_=[json.loads(l) for l in (here/'pairs-271403.jsonl').read_bytes().splitlines() if l.endswith(b'}')]
    sample=[(v['battle'],v['map']) for v in all_ if v['route']=='nov27-aphris-joined-60' and v['drop'] and any(x[0].startswith('w0-f5-') for x in v['leaks'])]
    random.Random(tag).shuffle(sample)
    run_rows(here/f'aphris-early-device-{tag}.jsonl',work,[(i,p,a,b) for a,b in sample[:9] for i,p in enumerate(opts)],w)
