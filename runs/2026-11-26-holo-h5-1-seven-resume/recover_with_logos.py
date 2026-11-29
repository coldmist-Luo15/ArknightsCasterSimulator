"""Withdraw Logos after his opening job so he can enter a broken line before the first leak."""
from rolling import *
from experiment_rows import run_rows
cache=OrderedDict()
first_gun='w0-f0-a9-n0'

def apply(b,p):
    withdraw,from_frame,mine,left,other,aim,again,keep = p
    old=b.hostile.coroutines;added=[];removed=[];retreated=False;bought=False;last_skill=0
    def add(a):
        b.actions[a['frame']].append(a);added.append(a)
    def cancel(f,u):
        for a in list(b.actions[f]):
            if a['operator_id']==u:b.actions[f].remove(a);removed.append(a)
    def watch():
        nonlocal retreated,bought,last_skill
        old();f=b.frame
        if not retreated and f>=withdraw and f<=5710 and L in b.operators and b.inventory[J]:
            cancel(5754,L);add(out(f,L));retreated=True
        if not retreated:return
        operators=b.operators
        if not bought and f>=from_frame and f<9576 and f%4==0 and (T not in operators or M not in operators or not keep):
            if b.ready_at[L]<=f and L not in operators and b.dp>=int(b.cards[L]['panel_attributes']['cost']*1.5):
                for tile,face0 in (mine,left,other):
                    rc=pos(tile);coord=(rc['row'],rc['col'])
                    if coord in b.occupied():continue
                    if any((row[0]-coord[0])**2+(row[1]-coord[1])**2<=info['splash']**2 for at,src,row,pow,info in b.hostile.shells if at>f):continue
                    cancel(9576,M);cancel(9576,L);cancel(9876,L)
                    add(put(f,L,tile,face0));bought=True;break
        if f<from_frame or f%4:return
        a=operators.get(L)
        if a and ready(a,f) and (bought or again and f>=10477):
            if last_skill and f-last_skill<1480:return
            if aim and f<9950 and not b.targets(a,a.handler.skill_cells):return
            add(cast(f,L));last_skill=f
    b.hostile.coroutines=watch
    return added,removed

def run(job):
    i,p,war,nav=job;key=war,nav
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=war,map_random_seed=nav)
        if len(cache)>=3:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,4170)
    q,cp=cache[key]
    ins,removed=[],[]
    if cp.playable:
        b=cp.node(q['actions'])
        if i:ins,removed=apply(b,p)
        d=b.run()
    else:d=cp.prefix_report
    if i and d['stop']=='stage_victory_projected':
        v=plan(dict(q,actions=[x for x in q['actions'] if x not in removed]),add=ins)
        (here/f'recover-logos-{i}-{war}-{nav}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
    es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=war,map=nav,k=d['kills'],f=d['through_frame'],stop=d['stop'],moves=ins,
                middle=dead.get('w0-f9-a1-n0'),south=dead.get('w0-f11-a6-n0'),
                loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None))

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);rng=random.Random(tag);opts=[()]
    spots=[(('E9','u'),('D9','l'),('C6','r')),(('D9','l'),('C6','d'),('E9','u')),
           (('C6','r'),('E5','d'),('E9','u')),(('F7','d'),('D9','u'),('C6','r'))]
    for positions in spots:
        for earliest in (8100,8550,8830,9060,9280,9470):
            for keep in (False,True):
                opts.append((4260,earliest,*positions,True,True,keep))
    while len(opts)<65:
        opts.append((rng.choice((4228,4260,4330,4450)),rng.choice((8000,8250,8500,8750,8970,9280)),*rng.choice(spots),
                     rng.choice((False,True)),True,rng.choice((False,True))))
    rows=[json.loads(l) for l in (here/'pairs-271354.jsonl').read_bytes().splitlines()]
    pool=[(x['battle'],x['map']) for x in rows if x['route']=='nov27-bait-clear-tail' and x['f']>=8100]
    rng.shuffle(pool);seeds=list(dict.fromkeys([(1727549616,1664913877),(1361227615,1311128542),(304125712,365853692),*pool[:n]]))
    run_rows(here/f'recover-logos-{tag}.jsonl',run,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
