"""Divert successive opening shells onto two separate deployments and recover both cards."""
from rolling import *
from experiment_rows import run_rows
from tools.run_caster_seeds import trial_seeds

cache=OrderedDict()
gun_id='w0-f0-a9-n0'

def policy(b,p):
    fallback,first_tile,lead,pulse,wdelay,respawn_tile,los,*extras=p
    device_tile,device_after,snow_after,*wf = extras or ('',0,0)
    reserve_wolves=bool(wf and wf[0])
    snow_tile=wf[1] if len(wf)>1 else 'F5'
    old=b.hostile.coroutines
    actions=[]
    remove=[]
    first=False
    last=False
    evacuated=set()
    active=False
    pressed={}
    def append(a):
        b.actions[a['frame']].append(a);actions.append(a)
    def cancel(f,u):
        for a in list(b.actions[f]):
            if a['operator_id']==u:
                b.actions[f].remove(a);remove.append(a)
    def watch():
        nonlocal first,last,active
        old();f=b.frame
        if f<2700:return
        gun=b.live.get(gun_id);clock=b.hostile.states.get(gun_id)
        if f<=3200 and gun and clock and clock.targets and clock.release==f+lead and clock.targets[0].uid==L:
            if not first and E not in b.operators and f<2899 and b.dp>=b.cards[E]['panel_attributes']['cost']:
                cancel(2899,E);cancel(2953,E);append(put(f,E,first_tile,'l'));first=True
            elif not last and E not in b.operators and M not in b.operators and f<3150 and b.dp>=b.cards[M]['panel_attributes']['cost']:
                if first or fallback:
                    cancel(3296,M);append(put(f,M,'E9','l'));last=active=True
                    if reserve_wolves:
                        for t in (3404,6642,9031):cancel(t,W)
        if f<=3330:
            for end,src,center,atk,profile in b.hostile.shells:
                if src.id!=gun_id or end!=f+75:continue
                for u in (E,M):
                    a=b.operators.get(u)
                    if u in evacuated or not a or (a.row,a.col)!=center:continue
                    if u==E and not first or u==M and not last:continue
                    append(out(f,u));evacuated.add(u)
        if not active:return
        if f==7020 and (device_tile=='D9' or snow_tile=='D9') and (3,8) in b.occupied():
            cancel(7020,T);append(put(f,T,'E5','d'))
        if f==8473 and device_tile in ('E9','D9') and (2,5) in b.occupied() and (4,4) not in b.occupied():
            cancel(8473,E);append(put(f,E,'E5','d'))
        if f%5==0:
            if device_tile and f>=device_after and not pressed.get(J) and b.inventory[J] and b.dp>=40:
                rc=pos(device_tile)
                if (rc['row'],rc['col']) not in b.occupied():
                    cancel(5415,J);append(put(f,J,device_tile,'l'));pressed[J]=f
            if snow_after and f>=snow_after and b.ready_at[S]<=f and S not in b.operators and not pressed.get('snow'):
                if b.dp>=int(b.cards[S]['panel_attributes']['cost']*1.5) and tuple(pos(snow_tile).values()) not in b.occupied():
                    cancel(5448,S);append(put(f,S,snow_tile,'r'));pressed['snow']=f
            if M in evacuated and M not in b.operators and f>=b.ready_at[M] and f>=6500 and not pressed.get('reentry'):
                rc=pos(respawn_tile)
                if (rc['row'],rc['col']) not in b.occupied() and b.dp>=int(b.cards[M]['panel_attributes']['cost']*1.5):
                    append(put(f,M,respawn_tile,'l'));pressed['reentry']=f
            for u,t in [(W,wdelay),(L,los),(M,6500),(S,5580 if snow_after else 100000)]:
                a=b.operators.get(u)
                if a and f>=t and f-pressed.get(u,0)>440 and ready(a,f):
                    append(cast(f,u));pressed[u]=f
            if pulse and 3580<=f<3900 and E in b.operators and ready(b.operators[E],f) and E not in pressed:
                append(cast(f,E));pressed[E]=f
    b.hostile.coroutines=watch
    return actions,remove

def play(job):
    i,p,a,b=job;key=a,b
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=a,map_random_seed=b)
        if len(cache)>=3:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,2685)
    q,cp=cache[key]
    if cp.playable:
        node=cp.node(q['actions'])
        inputs,removed=policy(node,p) if i else ([],[])
        d=node.run()
    else:d=cp.prefix_report;inputs=[];removed=[]
    if i and d['stop']=='stage_victory_projected' and inputs:
        v=plan(dict(q,actions=[x for x in q['actions'] if x not in removed]),add=inputs)
        (here/f'two-decoys-{i}-{a}-{b}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
    es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                drop=dead.get('w0-f4-a0-n0'),gun=dead.get(gun_id),change=len(inputs),
                first_deaths=[(x['frame'],x['operator_id']) for x in es if x['kind']=='operator_defeated' and x['frame']<4200],
                loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None))

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:])
    opts=[()]+[(True,t,5,False,f,m,l) for t in ('D9','F11') for f in (3375,3440,3500)
            for m in ('E9','C6') for l in (3940,4150,4240)]
    seeds=list(trial_seeds(n,tag))
    run_rows(here/f'two-decoys-{tag}.jsonl',play,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
