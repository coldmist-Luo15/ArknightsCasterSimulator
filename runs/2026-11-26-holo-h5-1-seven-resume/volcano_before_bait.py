"""Use Eyjafjalla's first deployment for damage before recovering her from the cannon mark."""
from rolling import *
from experiment_rows import run_rows
from tools.run_caster_seeds import trial_seeds
cache=OrderedDict()

def make(q,p):
    frame,tile,direction,stop,first_press,mantra_out,change=p
    actions=[]
    for a in q['actions']:
        u,f=a['operator_id'],a['frame']
        if u==E and f==2899:a=put(frame,E,tile,direction)
        if u==E and f==2953:a=out(stop,E)
        if u==T and f==2700:a=out(mantra_out,T)
        if change and f in (2365,2455) and u==B:a=dict(a,frame=f+change)
        actions.append(a)
    return plan(dict(q,actions=actions))

def react(b,p):
    fput,tile,_,stop,fire,_,_=p
    clock=b.hostile.coroutines;added=[];ready_once=False;retreated=False
    def call():
        nonlocal ready_once,retreated
        clock();f=b.frame;a=b.operators.get(E)
        if not a or f<fire or f>stop:return
        danger=next((impact for impact,src,c,_,_ in b.hostile.shells if c==(a.row,a.col) and 0<impact-f<=10),None)
        if danger and not retreated:
            op=out(f,E);b.actions[f].append(op);added.append(op);retreated=True
        elif f%4==0 and not ready_once and ready(a,f):
            op=cast(f,E);b.actions[f].append(op);added.append(op);ready_once=True
    b.hostile.coroutines=call
    return added

def play(job):
    i,p,a,b=job;key=a,b
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=a,map_random_seed=b)
        if len(cache)>=3:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,2000)
    q,cp=cache[key];v=make(q,p) if i else q;added=[]
    if cp.playable:
        node=cp.node(v['actions'],end=4840)
        if i:added=react(node,p)
        d=node.run()
    else:node=cp.prefix;d=cp.prefix_report
    es=d['events'];kills={x['target']:x['frame'] for x in es if x['kind']=='enemy_killed'}
    g='w0-f0-a9-n0'
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],added=added,
                sponsor=kills.get('w0-f4-a0-n0'),gun=kills.get(g),logo=L in node.operators,
                damage=round(sum(e.get('damage',0) for e in es if e.get('operator_id')==E and e.get('target')==g)))

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);rg=random.Random(tag);opts=[()]
    for tile,dr in [('E9','r'),('E9','u'),('D9','u'),('F11','l'),('C6','r')]:
        for deploy in (2465,2520,2650):
            for stop in (2960,3100):
                opts.append((deploy,tile,dr,stop,deploy+195,2700,0))
    while len(opts)<56:
        tile,dr=rg.choice([('E9','r'),('E9','u'),('D9','u'),('F11','l'),('C6','r')])
        deploy=rg.choice((2390,2450,2465,2490,2540,2600,2660,2740))
        opts.append((deploy,tile,dr,rg.choice((2953,3010,3060,3100,3180)),deploy+165,rg.choice((2325,2400,2480,2580,2700)),rg.choice((0,0,-20,-40,20))))
    seeds=list(trial_seeds(n,tag))
    run_rows(here/f'volcano-bait-{tag}.jsonl',play,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
