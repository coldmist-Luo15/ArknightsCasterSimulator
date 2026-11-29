"""Only pay for an opening decoy when the cannon actually starts a shot toward Logos."""
from rolling import *
from experiment_rows import run_rows
from tools.run_caster_seeds import trial_seeds
cache=OrderedDict()
gun='w0-f0-a9-n0'

def apply(b,p):
    tile,until,gap,early,volcano,keep_base,try_again=p
    old=b.hostile.coroutines;ops=[]
    b.actions[2899]=[x for x in b.actions[2899] if x['operator_id']!=E]
    b.actions[2953]=[x for x in b.actions[2953] if x['operator_id']!=E]
    used=False;gone=False;placed2=False;lit=False
    def add(x):
        b.actions[x['frame']].append(x);ops.append(x)
    def play():
        nonlocal used,gone,placed2,lit
        old();f=b.frame
        if f<2680:return
        g=b.live.get(gun)
        c=b.hostile.states.get(gun)
        if not used and f<=until and E not in b.operators and b.dp>=b.cards[E]['panel_attributes']['cost']:
            needed=g is not None and c is not None and c.release==f+gap and c.targets and c.targets[0].uid==L
            prevent=keep_base and f==2899 and g is not None
            if needed or prevent:
                if tuple(pos(tile).values()) not in b.occupied():add(put(f,E,tile,'l'));used=True
        if used and not gone and f<=3360:
            a=b.operators.get(E)
            if a and (f>until+120 or any(src.id==gun and (a.row,a.col)==center and impact==f+60
                    for impact,src,center,_,_ in b.hostile.shells)):
                add(out(f,E));gone=True
        if not used and not placed2 and f>=early and f%6==0 and E not in b.operators and b.dp>=b.cards[E]['panel_attributes']['cost'] and (2,5) not in b.occupied():
            b.actions[8473]=[x for x in b.actions[8473] if x['operator_id']!=E]
            add(put(f,E,'C6','l'));placed2=True
        if not lit and (not used and placed2 or try_again and f>=8708) and f>=volcano and f%4==0 and E in b.operators and ready(b.operators[E],f):
            add(cast(f,E));lit=True
    b.hostile.coroutines=play
    return ops

def evaluate(job):
    i,p,war,nav=job;key=war,nav
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=war,map_random_seed=nav)
        if len(cache)>=4:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,2670)
    q,cp=cache[key];moves=[]
    if cp.playable:
        b=cp.node(q['actions'])
        if i:moves=apply(b,p)
        d=b.run()
    else:d=cp.prefix_report
    es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=war,map=nav,k=d['kills'],f=d['through_frame'],stop=d['stop'],moves=moves,
                mid=dead.get('w0-f9-a1-n0'),drop=dead.get('w0-f4-a0-n0'),life=d['remaining_life'],unresolved=d['combat_unresolved'])

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);opts=[()]
    for tile in ('D9','F11'):
        for early,fire in [(7220,7600),(7570,7960),(7650,8380),(7960,8630)]:
            for keep in (False,True):
                opts.append((tile,3140,5,early,fire,keep,True))
    seeds=list(trial_seeds(n,tag))
    run_rows(here/f'conditional-eyja-{tag}.jsonl',evaluate,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
