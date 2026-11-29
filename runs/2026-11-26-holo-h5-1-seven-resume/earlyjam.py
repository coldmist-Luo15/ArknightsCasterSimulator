from checkpoint import *
from concurrent.futures import ProcessPoolExecutor
import random

memo={}
def play(job):
    i,bs,ms,p=job
    j,s,lcast,sdep,sskill,retw,lc2,btile,bdir,boff,priority=p
    if bs not in memo:
        q=load('marks-3086-370')
        q.update(battle_random_seed=bs,map_random_seed=ms)
        q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>=4120])
        memo[bs]=q,Checkpoint(q,4120)
    q,cp=memo[bs]
    actions=[cast(lcast,L),cast(lcast+lc2,L),cast(lcast+2*lc2,L),put(sdep,S,s,'l'),cast(sskill,S),
             put(6289+boff,B,btile,bdir),cast(6335+boff,B)]
    if retw:actions.append(out(4444,W))
    if priority=='M':
        actions.extend([put(6880,M,'E9' if btile!='E9' else 'F11','l'),cast(7540,M),
                        put(7640,E,'F11' if btile!='F11' else 'D9','l'),cast(8070,E)])
    elif priority=='E':
        actions.extend([put(6720,E,'F11','d'),cast(7200,E),put(7400,M,'E9','l'),cast(8060,M)])
    else:
        actions.extend([put(6460,T,'E9' if btile!='E9' else 'F5','l'),cast(6780,T),
                        put(7190,E,'F11','d'),cast(7660,E),put(7810,M,'D9','l'),cast(8470,M)])
    actions.extend([put(8150,W,'F11' if priority=='T' else 'F7','l'),cast(8550,W)])
    v=plan(q,add=actions);b=cp.node(v['actions']);log=b.log;actual=[]
    def reward(kind,**fields):
        log(kind,**fields)
        if kind=='token_gained' and not actual:
            action=put(b.frame+3,J,j,'l')
            b.actions[action['frame']].append(action);actual.append(action)
    b.log=reward
    d=b.run();es=d['events']
    r=dict(i=i,p=p,k=d['kills'],f=d['through_frame'],stop=d['stop'],
           drop=next((e['frame'] for e in es if e['kind']=='token_gained'),None),
           a2=sum(e['kind']=='enemy_killed' and e['target'].startswith('w0-f7-') for e in es),
           six=sum(e['kind']=='enemy_killed' and e['target'].startswith(('w0-f5-','w0-f6-')) for e in es),
           death=[(x['operator_id'].split('_')[-1],x['frame']) for x in es if x['frame']>4100 and x['kind']=='operator_defeated'],
           loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None),
           fails=[(e['frame'],e['kind'],e.get('operator_id'),e.get('reason')) for e in es if e['kind'].endswith('_rejected')])
    return r,plan(v,add=actual)

if __name__=='__main__':
    n,w,bs,ms,tag=map(int,sys.argv[1:]);rng=random.Random(tag);opts=[]
    while len(opts)<n:
        j=rng.choice(('E5','E5','F5','C6','E9','D9','F11'))
        s=rng.choice(('F5','E5','E9','C6','D9','F11'))
        if s==j:continue
        sd=rng.choice((5347,5352,5380,5410,5460,5510))
        bt=rng.choice(('F5','F11','E9','D9','E5','F7'))
        if bt==j:continue
        op=(j,s,rng.choice(range(4180,5040,25)),sd,sd+rng.choice((242,265,296,335,381,430)),
            rng.choice((True,True,False)),rng.choice((1510,1540,1600,1720)),bt,
            rng.choice(('l','d','r')),rng.choice((0,40,110,190)),rng.choice(('T','M','E')))
        if op not in opts:opts.append(op)
    with ProcessPoolExecutor(w) as pool,(here/f'earlyjam-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as out:
        for r,v in pool.map(play,[(i,bs,ms,p) for i,p in enumerate(opts)],chunksize=3):
            print(json.dumps(r,ensure_ascii=False),file=out)
            if r['six']==6 or r['k']>=25 or r['f']>=7350:
                name=f'earlyjam-{tag}-{r["i"]}';(here/(name+'-request.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
                if r['k']>=35:print(name,r['k'],r['f'],flush=True)
    print('完成',n,flush=True)
