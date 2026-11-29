"""Measure accepted module, skill and seventh-card choices on the same first and final enemies."""
from rolling import *
from pinned_inputs import warm
from arkengine.caster_catalog import caster_loadout_options,pick_caster
from tools.run_caster_seeds import trial_seeds
GG='char_377_gdglow'
catalog=None

def transfer(job):
    global catalog
    i,root,(battle,terrain),old,new,skill,branch,delay=job
    if catalog is None:catalog=caster_loadout_options(tables)
    change=pick_caster(catalog,new,skill,branch=branch)
    q=plan(load(root),squad={old:change})
    q.update(battle_random_seed=battle,map_random_seed=terrain)
    pattern=[a.copy() for a in q['actions']]
    for a in pattern:
        if a['operator_id']==old:a['operator_id']=new
    q['actions']=pattern
    reactive=old!=new or skill!=load(root)['squad'][next(j for j,c in enumerate(load(root)['squad']) if c['operator_id']==old)]['skill']
    if reactive:q['actions']=[a for a in pattern if not(a['operator_id']==new and a.get('kind')=='skill')]
    b=RecalBattle(tables,q);orig=b.hostile.coroutines;fixed=[];since=None;last=-9999
    special=old==W and skill==1
    def clock():
        nonlocal since,last
        orig();f=b.frame
        if f%5 or not reactive:return
        a=b.operators.get(new)
        if a is None or special and a.handler.active or not ready(a,f):
            since=None;return
        if since is None:since=f
        if f-since<delay or f-last<45:return
        act=cast(f,new);b.actions[f].append(act);fixed.append(act);last=f
    b.hostile.coroutines=clock;d=b.run();events=d['events'];lost=next(((e['target'],round(e['hp'])) for e in events if e['kind']=='enemy_escaped'),('',0))
    rec=dict(i=i,root=root,old=old,new=new,skill=skill,branch=branch,delay=delay,battle=battle,map=terrain,k=d['kills'],f=d['through_frame'],stop=d['stop'],life=d['remaining_life'],count=d['scheduled'],h=round(sum(x.hp for x in b.live.values())/2**32)+lost[1],loss=lost)
    return rec,plan(q,add=fixed)

if __name__=='__main__':
    w,tag=map(int,sys.argv[1:3]);roots=sys.argv[3:];jobs=[];best={}
    warm(); cat=caster_loadout_options(tables)
    # Confirm the deployment choices explicitly offered for the stage roster.
    variations=[(M,M,3,'SPC-X'),(E,E,3,'CCR-Y'),(L,L,2,'CCR-Y'),(L,L,3,'CCR-D'),(W,W,1,'FUN-X')]
    for old in (E,W,M,B,T):
        variations.extend((old,new,skill,branch) for new,skill in ((GG,3),(N,2),(N,3)) for branch in cat[new]['modules'])
    seeds=[(1674068556,1579515129),(1872340855,173489531),(1366782771,266965547),(1611494018,1765025481),*trial_seeds(3,tag)]
    for root in roots:
        for spec in variations:
            for s in seeds:
                for wait in ((0,120) if spec[0]!=spec[1] or spec[2] in (1,2) and spec[0]!=L else (0,)):
                    jobs.append((len(jobs),root,s,*spec,wait))
    random.Random(tag).shuffle(jobs)
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'squad-transfer-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as out:
        for v,q in pool.map(transfer,jobs,chunksize=2):
            print(json.dumps(v),file=out);key=v['old'],v['new'],v['branch'],v['battle']
            score=v['k'],v['f'],-v['h']
            if score>best.get(key,()):
                best[key]=score
                (here/f'squad-transfer-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
