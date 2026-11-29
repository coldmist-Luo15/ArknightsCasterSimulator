"""Preserve the late lock's active duration when its designated target has not entered range."""
from rolling import *
from experiment_rows import run_rows
cache=OrderedDict()
mages={'w0-f13-a1-n0','w0-f13-a2-n0','w0-f13-a3-n0','w0-f13-a4-n0'}
south='w0-f11-a6-n0'

def policy(b,p):
    floor_frame,deadline,aim,guard,focus = p
    old=b.hostile.coroutines;inputs=[];b.actions[9876]=[a for a in b.actions[9876] if a['operator_id']!=L]
    def watch():
        old();f=b.frame
        if f<floor_frame or (f%3 and f!=9876):return
        caster=b.operators.get(L)
        if not caster or not ready(caster,f):return
        if inputs and f-inputs[-1]['frame']<1480:return
        n=b.mantra
        current=b.live.get(south)
        if f<deadline and not inputs:
            need=guard and n and n.active and n.grants<3 and current and current.id in n.members and not n.can_interrupt(current)
            if not (need and f>=9876):
                targets=b.targets(caster,caster.handler.skill_cells)
                check=targets[:1] if focus else targets
                if not targets or aim!='all' and not any(e.id in mages for e in check):return
        a=cast(f,L);b.actions[f].append(a);inputs.append(a)
    b.hostile.coroutines=watch
    return inputs

def run(job):
    i,p,a,b=job;key=a,b
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=a,map_random_seed=b)
        if len(cache)>=3:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,9750)
    q,cp=cache[key];ops=[]
    if cp.playable:
        bd=cp.node(q['actions'])
        if i:ops=policy(bd,p)
        d=bd.run()
    else:d=cp.prefix_report
    if i and d['stop']=='stage_victory_projected':
        z=plan(dict(q,actions=[x for x in q['actions'] if not(x['frame']==9876 and x['operator_id']==L)]),add=ops)
        (here/f'delay-lock-{i}-{a}-{b}-request.json').write_text(json.dumps(z,indent=2),encoding='utf8')
    es=d['events']
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],moves=ops,
                life=d['remaining_life'],unresolved=d['combat_unresolved'],
                loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None))

if __name__=='__main__':
    w,tag=map(int,sys.argv[1:])
    opts=[()]+[(start,deadline,aim,guard,spec) for start in (9850,9876) for deadline in (9930,10030,10110)
               for aim in ('all','mages') for guard in (True,False) for spec in ((False,) if aim=='all' else (False,True))]
    pools={}
    for name in ('pairs-2026112622','pairs-271330','pairs-271333','pairs-271354','east-handoff-271365'):
        for line in (here/(name+'.jsonl')).read_bytes().splitlines():
            r=json.loads(line)
            if r.get('route',r.get('request')) not in ('nov27-bait-clear-tail','nov27-bait-clear-tail-request.json'):continue
            if r.get('f',r.get('frame',0))>=9850:pools[r['battle'],r['map']]=None
    run_rows(here/f'delay-lock-{tag}.jsonl',run,[(i,p,a,b) for a,b in pools for i,p in enumerate(opts)],w)
