"""Test an alternative seventh caster with two deployments and skill-ready inputs."""
from rolling import *
from experiment_rows import run_rows
from arkengine.caster_catalog import caster_loadout_options,pick_caster
cat=None
GG='char_377_gdglow'

def battle(job):
    global cat
    i,p,war,nav=job
    if cat is None:cat=caster_loadout_options(tables)
    uid,slot,branch,at,tile,di,begin,delay,leave=p
    q=load('nov27-bait-clear-tail')
    q.update(battle_random_seed=war,map_random_seed=nav)
    if i:
        q=plan(q,squad={E:pick_caster(cat,uid,slot,branch=branch)})
        moves=[]
        for a in q['actions']:
            f,u,k=a['frame'],a['operator_id'],a.get('kind','put')
            if u==E:
                a=dict(a,operator_id=uid)
                if f==8473:a=put(at,uid,tile,di)
                if f==8708:continue
            if u==B and f==6426 and tile=='F7':a=put(f,B,'C6','l')
            if u==T and f==7020 and tile=='D9':a=put(f,T,'C6','r')
            if u==S and f==5448 and tile=='F5':a=put(f,S,'C6','r')
            moves.append(a)
        q=plan(dict(q,actions=moves))
    b=RecalBattle(tables,q);old=b.hostile.coroutines;extra=[];when=None;last=-999
    if i:
        def watch():
            nonlocal last,when
            old();f=b.frame
            if f<begin or f%6:return
            a=b.operators.get(uid)
            if not a or not ready(a,f) or f-last<24:
                when=None;return
            if when is None:when=f
            if f-when>=delay:
                command=cast(f,uid);b.actions[f].append(command);extra.append(command);last=f;when=None
        b.hostile.coroutines=watch
    d=b.run();es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    if d['stop']=='stage_victory_projected' and i:
        dest=here/f'seventh-{i}-{war}-{nav}-request.json'
        dest.write_text(json.dumps(plan(q,add=extra),indent=2),encoding='utf8')
    return dict(i=i,params=p,battle=war,map=nav,k=d['kills'],f=d['through_frame'],stop=d['stop'],drop=dead.get('w0-f4-a0-n0'),
                gun=dead.get('w0-f9-a1-n0'),south=dead.get('w0-f11-a6-n0'),missed=[(e['frame'],e['reason']) for e in es if e['kind']=='deploy_rejected' and e['operator_id']==uid],
                loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None))

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);r=random.Random(tag)
    opts=[(E,3,'CCR-X',8473,'C6','l',8708,0,0)]
    for uid,skill,branch in [(N,2,'PRI-X'),(N,2,'PRI-Y'),(N,3,'PRI-Y'),(GG,3,'FUN-X'),(GG,3,'FUN-Y'),(E,3,'CCR-Y')]:
        for at,tile,dr,first in [(7810,'C6','r',8000),(8380,'C6','l',8660),(8130,'D9','l',8320),(8170,'F7','d',8400)]:
            opts.append((uid,skill,branch,at,tile,dr,first,0,0))
    rows=[json.loads(l) for l in (here/'pairs-271330.jsonl').read_bytes().splitlines()]
    pool=[(v['battle'],v['map']) for v in rows if v['route']=='nov27-bait-clear-tail' and v['k']>=36]
    r.shuffle(pool);seeds=list(dict.fromkeys([(304125712,365853692),(299196511,1672095373),(551317787,2086239378),*pool[:n]]))
    run_rows(here/f'seventh-caster-{tag}.jsonl',battle,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
