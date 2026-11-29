"""Use two separate cheap deployments to leave Mostima's slow intact after the second shell."""
from rolling import *
from experiment_rows import run_rows
from tools.run_caster_seeds import trial_seeds
D='char_501_durin'
cache=OrderedDict()
gun='w0-f0-a9-n0'

def build(q,p):
    asnow,ssnow,mantra,t_tile,t_dir,cast1,leave1,logo2,early_e,late_e,p0=p
    moves=[]
    for a in q['actions']:
        f,u=a['frame'],a['operator_id']
        if u==B:continue
        if u==S and f==1670:a=out(asnow,S)
        if u==S and f==5448:a=put(asnow+3676,S,'F5','r')
        if u==S and f==5736:a=cast(asnow+3930,S)
        if u==T and f==1938:a=put(mantra,T,t_tile,t_dir)
        if u==T and f==2219:a=cast(cast1,T)
        if u==T and f==2700:a=out(leave1,T)
        if u==T and f==7020:a=put(max(7020,leave1+3361),T,'D9','l')
        if u==L and f==2743:a=cast(logo2,L)
        if u==E and f in (2899,2953):continue
        if u==E and f==8473:a=put(late_e,E,'C6','l')
        if u==E and f==8708:a=cast(late_e+250,E)
        moves.append(a)
    if ssnow:moves.append(cast(ssnow,S))
    if early_e:moves.append(put(early_e,E,'E9','r'))
    for uid,f in ((L,logo2),(W,3404),(M,4900),(S,asnow+3930),(E,late_e+250),(T,9550)):
        moves.extend(cast(t,uid) for t in range(f+12,f+174,12))
    return plan(dict(q,actions=moves))

def policy(b,p):
    old=b.hostile.coroutines;placed=set();retreated=set();moves=[]
    first_tile=p[-1]
    def add(a):
        b.actions[a['frame']].append(a);moves.append(a)
    def watch():
        old();f=b.frame
        if not 2710<f<3400:return
        e=b.live.get(gun);c=b.hostile.states.get(gun)
        if e and c and c.release==f+5 and c.targets and c.targets[0].uid==L:
            for uid,where in ((D,first_tile),(E,'E9' if first_tile!='E9' else 'D9')):
                if uid in placed or uid in b.operators or b.dp<b.cards[uid]['panel_attributes']['cost']:continue
                if tuple(pos(where).values()) in b.occupied():continue
                add(put(f,uid,where,'l'));placed.add(uid);break
        for impact,src,coord,_,_ in b.hostile.shells:
            if src.id!=gun or impact!=f+72:continue
            for uid in (D,E):
                a=b.operators.get(uid)
                if a and (a.row,a.col)==coord and uid not in retreated:
                    add(out(f,uid));retreated.add(uid)
        if f%4==0 and f>=3070:
            for uid in (D,E):
                if uid in b.operators and uid not in retreated:
                    add(out(f,uid));retreated.add(uid)
    b.hostile.coroutines=watch
    return moves

def sim(job):
    i,p,a,b=job;key=(a,b,bool(i))
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=a,map_random_seed=b)
        if i:q=plan(q,squad={B:{'operator_id':D}})
        if len(cache)>=4:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,1630)
    q,cp=cache[key];v=build(q,p) if i else q
    if cp.playable:
        bd=cp.node(v['actions'],end=6020)
        if i:ops=policy(bd,p)
        d=bd.run()
    else:bd=cp.prefix;d=cp.prefix_report
    es=d['events'];dead={x['target']:x['frame'] for x in es if x['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],gun=dead.get(gun),
                drop=dead.get('w0-f4-a0-n0'),first=[(x['frame'],x['target']) for x in es if x['kind']=='artillery_mark' and x['source']==gun])

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);r=random.Random(tag);opts=[()]
    for site,dr in [('E5','l'),('C6','u'),('F5','d'),('C6','l')]:
        for s in (1670,1940,2370,2700):
            for cast0 in (2219,2370):
                opts.append((s,0,1938,site,dr,cast0,2700,2743,0,8473,'F11'))
    while len(opts)<62:
        site,dr=r.choice([('E5','l'),('C6','u'),('F5','d'),('C6','l'),('C6','r')]);tc=r.choice((2160,2219,2280,2350,2440))
        opts.append((r.choice((1670,1790,1910,2040,2420,2640,2850)),0,r.choice((1938,1980,2010,2080)),
                     site,dr,tc,r.choice((2680,2770,2880,2990)),r.choice((2743,2755,2790)),r.choice((0,0,2550,2700)),
                     r.choice((8100,8370,8473)),r.choice(('D9','F11','E9'))))
    seeds=list(trial_seeds(n,tag))
    run_rows(here/f'durin-decoys-{tag}.jsonl',sim,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
