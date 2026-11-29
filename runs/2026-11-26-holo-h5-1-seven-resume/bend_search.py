from checkpoint import *
from concurrent.futures import ProcessPoolExecutor

config={}
def solve(job):
    index,bs,ms,tail,steps=job
    key=bs,ms
    if key not in config:
        q=load('volcano_lower_lane')
        q.update(battle_random_seed=bs,map_random_seed=ms)
        config[key]=q,Checkpoint(q,4464)
    q,cp=config[key]
    v=plan(q,drop=(4465,4720,4730,4740,6320),add=steps+[cast(tail,W)])
    d=cp.node(v['actions']).run();es=d['events']
    r=dict(id=index,seed=bs,map=ms,tail=tail,k=d['kills'],f=d['through_frame'],stop=d['stop'],
           drop=next((e['frame'] for e in es if e['kind']=='token_gained'),None),
           lost=next((e['frame'] for e in es if e['kind']=='operator_defeated' and e['operator_id']==A),None),
           target=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None),
           rejects=[(e['frame'],e['reason']) for e in es if e['kind'] in ('relay_withdraw_rejected','relay_deploy_rejected')])
    return r,v

if __name__=='__main__':
    rows=json.loads((here/'bends-legal.json').read_bytes())
    bs,ms,tail,workers=map(int,sys.argv[1:])
    jobs=[(i,bs,ms,tail,rec[-1]) for i,rec in enumerate(rows)]
    path=here/f'bends-runs-{bs}-{tail}.jsonl'
    with ProcessPoolExecutor(workers) as pool,path.open('w',encoding='utf8',buffering=1) as out:
        for r,v in pool.map(solve,jobs,chunksize=2):
            print(json.dumps(r,ensure_ascii=False),file=out)
            if not r['rejects'] and (r['f']>=7940 or r['k']>=35 or r['drop'] and r['drop']<6700):
                n=f'bend-{bs}-{tail}-{r["id"]}'
                (here/(n+'-request.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
                print(n,r['k'],r['f'],r['drop'],flush=True)
    print('完成',len(jobs),flush=True)
