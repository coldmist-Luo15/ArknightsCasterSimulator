from concurrent.futures import ProcessPoolExecutor
import random
from checkpoint import *

memory={}
def study_mid(job):
    i,seed,mp,p=job
    m_out,blast,askill,ascale,logpress,wpress,mdest,secondary=p
    if seed not in memory:
        q=load('tune-1-1646-743')
        q.update(battle_random_seed=seed,map_random_seed=mp)
        memory[seed]=q,Checkpoint(q,4020)
    q,cp=memory[seed]
    old_tail=[a['frame'] for a in q['actions'] if a['frame']>=6500]
    blast_out=blast+570
    # Leave the day-one mage's last blast intact and preserve the empty high tile for Logos.
    v=plan(q,drop=(*old_tail,4943,4855,5450,5451,5910,6320,4710,4720,4730,4740),
           add=(out(m_out,M),cast(blast,B),out(blast_out,B),put(blast_out+1,L,'E9','l'),
                cast(blast_out+1+logpress,L),cast(wpress,W),cast(askill,A),
                relay(askill+10,'a','F9','l'),relay(askill+20,'b','F7','d'),relay(askill+30,'c','D7','l'),
                put(m_out+3677,M,mdest, 'l' if mdest in ('F11','D9','E9') else 'r'),
                cast(m_out+4336,M),put(blast_out+3677,B,secondary,'l' if secondary in ('E9','D9','F11') else 'd'),
                cast(blast_out+3715,B)))
    b=cp.node(v['actions'])
    observed=[]
    log=b.log
    def pickup(kind,**fields):
        log(kind,**fields)
        if kind!='token_gained' or observed:return
        f=b.frame
        jf=f+ascale
        sf=max(5710,f+136)
        e_frame=max(6939,f+256)
        wf=min(jf+1,e_frame-1)
        schedule=[put(jf,J,'F7','l'),out(wf,W),put(sf,S,'E9','l'),put(e_frame,E,'F11','d'),
                  cast(sf+381,S),cast(e_frame+622,E)]
        for a in schedule:
            b.actions[a['frame']].append(a)
        observed.extend(schedule)
    b.log=pickup
    d=b.run(); es=d['events']
    r=dict(i=i,params=p,seed=seed,map=mp,f=d['through_frame'],k=d['kills'],stop=d['stop'],
           wing=sum(x['kind']=='enemy_killed' and x['target'].startswith(('w0-f5-','w0-f6-')) for x in es),
           drop=next((x['frame'] for x in es if x['kind']=='token_gained'),None),
           loss=next(((x['target'],round(x['hp'])) for x in es if x['kind']=='enemy_escaped'),None),
           fails=[(x['frame'],x['kind'],x.get('operator_id',''),x.get('reason','')) for x in es if x['kind'].endswith('_rejected')])
    return r,plan(v,add=observed)

if __name__=='__main__':
    count,workers,seed,mp,tag=map(int,sys.argv[1:])
    rng=random.Random(tag); options=[]
    while len(options)<count:
        p=(rng.choice(list(range(4180,4921,40))+[4943]), rng.choice(range(4620,4901,20)),
           rng.choice((4680,4710,4740,4780,4840)),rng.choice((1,35,70,97)),
           rng.choice((425,460,495,530)),rng.choice(range(6020,6361,20)),
           rng.choice(('F11','E5','F5','D9','F7','C6')),rng.choice(('E9','D9','F11','F5','C6')))
        if p not in options:options.append(p)
    with ProcessPoolExecutor(workers) as pool,(here/f'midmost-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as out:
        for r,v in pool.map(study_mid,[(i,seed,mp,p) for i,p in enumerate(options)],chunksize=4):
            print(json.dumps(r,ensure_ascii=False),file=out)
            if r['f']>=8300 or r['k']>35 or r['stop']=='stage_victory_projected':
                n=f'mid-{tag}-{r["i"]}'
                (here/(n+'-request.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
                print(n,r['f'],r['k'],r['loss'],flush=True)
    print('完成',count,flush=True)
