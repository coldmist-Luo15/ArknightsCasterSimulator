"""Divert a visible artillery wind-up by deploying a later target before the release."""
from collections import OrderedDict
from math import hypot
from rolling import *
from experiment_rows import run_rows
from tools.run_caster_seeds import trial_seeds

first_gun='w0-f0-a9-n0'
mid_gun='w0-f9-a1-n0'
south='w0-f11-a6-n0'
cache=OrderedDict()

def react(b,p):
    opening,second,middle,late=p
    changes=[];moved=set();clock=b.hostile.coroutines
    def move(old,action):
        u=action['operator_id'];f=action['frame']
        for a in list(b.actions[old]):
            if a['operator_id']==u:
                b.actions[old].remove(a);changes.append(('remove',a))
        b.actions[f].append(action);changes.append(('add',action));moved.add((u,old))
    def watch():
        clock();f=b.frame
        if f<2660 or 3170<f<7310 or f>9570:return
        for enemy_id in ((first_gun,) if f<=3170 else (mid_gun,south)):
            gun=b.live.get(enemy_id);c=b.hostile.states.get(enemy_id)
            if gun is None or c is None or c.release is None or not c.targets:continue
            profile=b.hostile.profiles[gun.key]
            if f!=c.release-profile['wait']+5:continue
            target=c.targets[0].uid
            if b.mantra and b.mantra.can_interrupt(gun):continue
            if f<2899 and target==L and opening and (E,2899) not in moved:
                tile,dr=opening
                if E in b.operators:continue
                move(2899,put(f,E,tile,dr))
                if f+60<2953:move(2953,out(f+60,E))
            elif 2953<f<3152 and target==L and second:
                if M in b.operators or (M,3296) in moved:continue
                move(3296,put(f,M,'E9','l'))
            elif 7310<f<8473 and target in (M,T) and middle and (E,8473) not in moved:
                if E in b.operators or f<b.ready_at[E] or b.dp<int(b.cards[E]['panel_attributes']['cost']*1.5):continue
                if hypot(gun.row-2,gun.col-5)>profile['radius']:continue
                move(8473,put(f,E,'C6',middle))
            elif 9150<f<9576 and target in (T,M) and late and (L,9576) not in moved:
                if L in b.operators or f<b.ready_at[L] or b.dp<int(b.cards[L]['panel_attributes']['cost']*1.5):continue
                tile,dr=late;rc=pos(tile)
                if (rc['row'],rc['col']) in b.occupied() or hypot(gun.row-rc['row'],gun.col-rc['col'])>profile['radius']:continue
                move(9576,put(f,L,tile,dr))
                for a in list(b.actions[9576]):
                    if a['operator_id']==M:
                        b.actions[9576].remove(a);changes.append(('remove',a))
    b.hostile.coroutines=watch
    return changes

def play(job):
    i,p,war,nav=job
    earliest=2640 if p[0] or p[1] else 7300 if p[2] else 9120
    key=(war,nav,earliest)
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=war,map_random_seed=nav)
        if len(cache)>=5:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,earliest)
    q,cp=cache[key];actions=[]
    if cp.playable:
        b=cp.node(q['actions']);actions=react(b,p);d=b.run()
    else:d=cp.prefix_report
    if d['stop']=='stage_victory_projected' and actions:
        v=deepcopy(q)
        for op,a in actions:
            if op=='remove':v['actions'].remove(a)
            else:v['actions'].append(a)
        (here/f'cannon-response-{i}-{war}-{nav}-request.json').write_text(json.dumps(plan(v),indent=2),encoding='utf8')
    dead={e['target']:e['frame'] for e in d['events'] if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=war,map=nav,k=d['kills'],f=d['through_frame'],stop=d['stop'],drop=dead.get('w0-f4-a0-n0'),gun=dead.get(mid_gun),
                changed=[(a['frame'],a['operator_id']) for op,a in actions if op=='add'])

options=[
    (None,False,None,None),(('D9','l'),False,None,None),(('E9','u'),False,None,None),
    (('F11','l'),False,None,None),(('D9','u'),True,None,None),
    (None,False,'l',None),(None,False,'r',None),(None,False,None,('C6','r')),
    (None,False,None,('F7','l')),(('D9','l'),False,'r',('C6','r'))]

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);seeds=list(trial_seeds(n,tag))
    run_rows(here/f'cannon-response-{tag}.jsonl',play,[(i,p,a,b) for a,b in seeds for i,p in enumerate(options)],w)
