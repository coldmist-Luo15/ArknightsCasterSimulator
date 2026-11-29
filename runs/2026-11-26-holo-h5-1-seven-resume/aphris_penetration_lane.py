"""Route the beam through Mostima and Mantra to amplify their lane without replacing their positions."""
from aphris_keep_south import *

def build_buff(q,p):
    root,land,connector,skill,late,ef,m2,t1,bend,rep=p
    v=opening(q,root);keep=[]
    for x in v['actions']:
        f,u,k=x['frame'],x['operator_id'],x.get('kind','deploy')
        if u==A and f>6300:
            if k!='deploy':continue
            x=put(land,A,'F7','r')
        if u==E and f==8473:x=put(ef,E,'C6','l')
        if u==E and k=='skill' and f>=8708:continue
        if u==M and f==8656:x=cast(m2,M)
        if u==T and f==7480:x=cast(t1,T)
        keep.append(x)
    keep.extend((relay(connector,'c','F9','d'),cast(skill,A)))
    if late:keep.append(relay(late,'d','F9','d'))
    if bend:keep.append(relay(bend,'e','D10','l'))
    if rep:keep.append(cast(rep,A))
    for f in range(max(ef+225,8420),max(ef+480,8730),10):keep.append(cast(f,E))
    return plan(dict(v,actions=keep))

def bridge(job):
    i,p,a,b=job;key=(a,b,bool(i))
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=a,map_random_seed=b)
        if i:q=plan(q,squad={B:{'operator_id':A,'skill':3,'module':'Y'}})
        if len(cache)>=3:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,1650)
    q,cp=cache[key];v=build_buff(q,p) if i else q
    if cp.playable:d=cp.node(v['actions']).run()
    else:d=cp.prefix_report
    if i and d['stop']=='stage_victory_projected':
        (here/f'aphris-buff-{i}-{a}-{b}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
    es=d['events'];w={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],drop=w.get('w0-f4-a0-n0'),
                m=w.get('w0-f9-a1-n0'),s=w.get('w0-f11-a6-n0'),
                extra=sum(e['kind']=='beam_impact' and e['frame']>6700 for e in es))

if __name__=='__main__':
    w,tag=map(int,sys.argv[1:]);r=random.Random(tag);opts=[()]
    for z in (root0,root1):
        for at in (7440,7790,8230,8560):
            for shift in (0,310):
                for ef in (7910,8220):
                    opts.append((z,6530,at-55,at+shift,9290,ef,8560,7480,0,0))
    while len(opts)<62:
        t=r.choice((7350,7580,7780,8050,8220,8510));e=r.choice((7770,7950,8180,8390))
        opts.append((r.choice((root0,root1)),r.choice((6530,6590,6690)),t+r.choice((-90,-30,30)),t+r.choice((150,240,390)),
                     r.choice((0,8920,9270,9550)),e,r.choice((8310,8450,8560,8656,8750,8960)),r.choice((7350,7410,7480,7590)),
                     0,0))
    rows=[json.loads(l) for l in (here/'aphris-turn-271398.jsonl').read_bytes().splitlines() if l.endswith(b'}')]
    seeds=list(dict.fromkeys([(v['battle'],v['map']) for v in rows if v['i'] in (13,21) and v['drop']]))
    run_rows(here/f'aphris-pen-{tag}.jsonl',bridge,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
