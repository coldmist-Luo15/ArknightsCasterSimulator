"""Save the three ally grants for the middle cannon, then reopen Mantra before the southern volley."""
from rolling import *
from experiment_rows import run_rows
cache=OrderedDict()

def axis(q,p):
    t1,t2,m2,b01,b02,b11,b12,e0,e1,s2,w3=p
    edits={(T,7480):t1,(T,9550):t2,(M,8656):m2,(B,7305):b01,(B,7461):b02,(B,7902):b11,(B,8271):b12,
           (E,8473):e0,(E,8708):e1,(S,8637):s2,(W,9031):w3}
    actions=[dict(a,frame=edits.get((a['operator_id'],a['frame']),a['frame'])) for a in q['actions']]
    for u,f,gap in ((T,t2,180),(M,m2,165),(E,e1,170),(W,w3,170)):
        actions.extend(cast(at,u) for at in range(f+8,f+gap,8))
    return plan(dict(q,actions=actions))

def play(job):
    i,p,a,b=job;key=a,b
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=a,map_random_seed=b)
        if len(cache)>=3:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,6900)
    q,cp=cache[key];v=axis(q,p) if i else q
    if cp.playable:d=cp.node(v['actions']).run()
    else:d=cp.prefix_report
    if i and d['stop']=='stage_victory_projected':
        (here/f'mantra-budget-{i}-{a}-{b}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
    es=d['events'];kill={x['target']:x['frame'] for x in es if x['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                t=[x['frame'] for x in es if x['kind']=='skill_pressed' and x.get('operator_id')==T and x['frame']>6900],
                m=[(x['frame'],x['source']) for x in es if x['kind']=='mantra_palsy_grant' and x['frame']>6900],
                mid=kill.get('w0-f9-a1-n0'),south=kill.get('w0-f11-a6-n0'))

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);rng=random.Random(tag);opts=[()]
    for t in (7218,7250,7290,7330):
        for bb in (7185,7410):
            for m2 in (8230,8320,8400):
                opts.append((t,t+2050,m2,bb-160,bb,7800,8160,7970,8380,8637,9031))
    while len(opts)<85:
        t=rng.choice((7218,7250,7290,7320,7350,7390,7420))
        b0=t+rng.choice((-70,-35,0,190,235));b1=rng.choice((7730,7830,7900,7980))
        bp=rng.choice((8010,8120,8190,8240,8275,8330))
        et=rng.choice((7800,7940,8050,8170,8290,8430))
        opts.append((t,t+rng.choice((1995,2030,2070)),rng.choice((8100,8190,8270,8340,8410,8470,8550,8656)),
                     b0-rng.choice((156,181,210)),b0,b1,max(b1+154,bp),et,et+rng.choice((230,300,360,430)),rng.choice((8637,8780,8900)),
                     rng.choice((8980,9031,9100,9180))))
    rows=[json.loads(l) for l in (here/'pairs-271354.jsonl').read_bytes().splitlines()]
    pool=[(x['battle'],x['map']) for x in rows if x['route']=='nov27-bait-clear-tail' and x['f']>=8150]
    rng.shuffle(pool)
    seeds=list(dict.fromkeys([(1727549616,1664913877),(296761114,1452984730),(304125712,365853692),*pool[:n]]))
    run_rows(here/f'mantra-budget-{tag}.jsonl',play,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
