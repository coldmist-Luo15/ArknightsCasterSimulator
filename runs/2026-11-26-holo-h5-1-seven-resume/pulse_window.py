"""Explore the coupled frames of the last six skills; rank the two A2, the three lower A1 and operator survival separately."""
from rolling import *
from pinned_inputs import warm
from wing_evolution import encode,decode,input_order
import os
honor_buttons=os.environ.get('ARK_SEVEN_EXPLICIT_CASTS')=='1'
ground_finish=os.environ.get('ARK_SEVEN_GROUND_FINISH')=='1'
window_cut=int(os.environ.get('ARK_SEVEN_PULSE_CUT','8300'))
cache={}
def play(job):
    root,g=job
    if root not in cache:
        q=load(root);cache[root]=q,Checkpoint(q,window_cut)
    q,cp=cache[root];v=plan(dict(q,actions=[a for a in q['actions'] if a['frame']<window_cut]),add=[decode(t) for t in g])
    b=cp.node(v['actions']);old=b.hostile.coroutines;last={};injected=[];survival=0;prior=0
    def tick():
        nonlocal survival,prior
        old();f=b.frame
        if f%15:return
        if f>=9130:
            survival+=sum(1+(a.uid in (B,W,S,M,E,L)) for a in b.operators.values())*(1 if f<9600 else 2)
        if f<9320:return
        for u,a in tuple(b.operators.items()):
            if u not in b.cards or u!=L and f<9840 or f-last.get(u,-999)<110 or not ready(a,f):continue
            if honor_buttons and any(x[1]==u and x[2]=='skill' and f<=x[0]<=f+720 for x in g):continue
            act=cast(f,u);b.actions[f].append(act);injected.append(act);last[u]=f
    b.hostile.coroutines=tick;d=b.run();events=d['events'];dead={e['target'] for e in events if e['kind']=='enemy_killed'};loss=next(((e['target'],round(e['hp'])) for e in events if e['kind']=='enemy_escaped'),('',0))
    def hp(k):
        if k in dead:return 0
        return round(b.enemies[k].hp/2**32) if k in b.enemies else 96000
    groups=[['w0-f12-a0-n0','w0-f12-a1-n0'],[f'w0-f11-a{j}-n0' for j in (8,9,10)],['w0-f11-a6-n0','w0-f11-a7-n0'],[f'w0-f13-a{j}-n0' for j in range(5)]]
    pairs=[(sum(map(hp,ids)),sum(k in dead for k in ids)) for ids in groups]
    rec=dict(k=d['kills'],f=d['through_frame'],stop=d['stop'],unresolved=d['combat_unresolved'],life=d['remaining_life'],h=round(sum(e.hp for e in b.live.values())/2**32)+loss[1],loss=loss,p=pairs,s=survival)
    if ground_finish:
        rec['last_foes']=[hp(f'w0-f13-a{j}-n0') for j in (1,4,2,3)]
    return rec,injected

def fit(v,m):
    a,l,g,c=v['p'];f=v['f'];h=v['h'];s=v['s'];k=v['k'];win=v['stop']=='stage_victory_projected'
    groups=[(k,f,-h),(-h,f),(-a[0]-l[0],k,-h),(l[1]+a[1],-l[0]-a[0],-g[0]-c[0]),(-g[0]-.6*(a[0]+l[0]),-h),(-c[0]-.55*(l[0]+a[0]),-h),
            (f,-h),(s-h/1000,k,f),(k+f/70-h/2800+s/60,-h),(-g[0]-l[0]*.6,-c[0]),(-v['loss'][1]-l[0]*.7-a[0]*.5,k),(-a[0]-l[0]*.4,-h)]
    if ground_finish:
        runner,chief,third,fourth=v['last_foes'];other=max(0,h-runner-chief)
        groups.extend([(-runner-.35*other-.09*chief,k,-h),(-chief-.5*other-.1*runner,k,-h),
                       (-other-.20*(runner+chief),k,-h),(k,-h,-min(runner,chief)),(-third-fourth-.35*h,k),
                       (int(chief==0)+int(runner==0),k,-h),(-max(runner,chief)-.63*other,k),
                       (g[1]+a[1]+l[1],-h,-max(runner,chief))])
    return win,*groups[m]

def ordered(g):return tuple(sorted(set(g),key=input_order))
def perturb(g,r):
    v=list(g);op=r.choices(('time','dir','tile','drop','sale'),weights=(67,6,9,3,8))[0]
    if ground_finish and r.random()<.30:
        u=r.choices((L,T,W,B,E,S,M),weights=(4,4,5,4,3,3,3))[0]
        actions=[a for a in v if a[1]==u]
        if not actions:return g
        delta=r.choice((-1,1))*r.choice((1,2,3,5,8,14,23,33,53,81,110,195))
        if r.random()<.52:
            for a in actions:
                v.remove(a);v.append((max(window_cut,a[0]+delta),*a[1:]))
        else:
            a=r.choice(actions);v.remove(a);v.append((max(window_cut,a[0]+delta),*a[1:]))
        return ordered(v)
    if window_cut<8000 and r.random()<.21:
        actor=r.choice((W,W,M,S,B,T));moves=[a for a in v if a[1]==actor and a[2]=='skill']
        if not moves:return g
        delta=r.choice((-330,-210,-135,-75,-35,-15,9,25,58,115,195,280))
        for a in moves:
            if a[0]<8200 or r.random()<.70:
                v.remove(a);v.append((max(window_cut,a[0]+delta),*a[1:]))
        return ordered(v)
    u=r.choices((B,W,M,S,E,L,T),weights=(20,18,12,14,16,12,3))[0]
    if op=='sale':
        u=r.choice((T,L,B,S,E,M));v=[a for a in v if a[1]!=u or a[2]!='withdraw'];f=r.choice((0,0,0,8925,9160,9429,9433,9497,9530,9750))+r.choice((-12,-4,0,3,15,38)); 
        if f>window_cut:v.append((f,u,'withdraw','',''))
    elif op in ('dir','tile'):
        options=[a for a in v if a[2]=='put' and a[1] in (L,E)]
        if not options:return g
        a=r.choice(options);v.remove(a)
        t=r.choice(tiles) if op=='tile' else a[3];v.append((*a[:3],t,r.choice('lrud')))
    else:
        opts=[a for a in v if a[1]==u and (a[2]!='withdraw' or u==T)]
        if not opts:return g
        a=r.choice(opts);v.remove(a)
        if op=='time':
            sign=r.choice((-1,1));size=r.choices((1,3,8,16,35,75,160,320),weights=(2,3,5,4,4,3,2,1))[0];v.append((max(window_cut,a[0]+sign*r.randint(1,size)),*a[1:]))
        elif u in (B,S,M,W,E) and a[2]=='skill' and r.random()<.85:v.append(a);v.append((a[0]+r.randint(20,220),*a[1:]))
    return ordered(v)

if __name__=='__main__':
    w,tag,pop,gens=map(int,sys.argv[1:5]);root,*donors=sys.argv[5:];r=random.Random(tag);q=load(root);bank={};seen=set();best=[];idx=0
    initials=[ordered(encode(a) for a in load(n)['actions'] if a['frame']>=window_cut) for n in (root,*donors)]
    todo=list(dict.fromkeys(initials));stem=f'pulse-window-{tag}'
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/(stem+'.jsonl')).open('w',encoding='utf8',buffering=1) as out:
        for gen in range(gens):
            if gen:
                while len(todo)<pop:
                    pa=r.choice(best);ge=pa
                    if r.random()<.52:
                        pb=r.choice(best);mask={u for u in (B,W,M,E,S,L,T) if r.random()<.50};ge=ordered([a for a in pa if a[1] in mask]+[a for a in pb if a[1] not in mask])
                    for j in range(r.choices((1,2,3,5),weights=(6,6,3,1))[0]):ge=perturb(ge,r)
                    if ge in seen:continue
                    seen.add(ge);todo.append(ge)
            for g,(v,extra) in zip(todo,pool.map(play,[(root,g) for g in todo],chunksize=4)):
                v.update(i=idx,gen=gen);idx+=1;bank[g]=(v,extra);seen.add(g);print(json.dumps(v),file=out)
            elite=set()
            for m in range(20 if ground_finish else 12):
                distinct=set()
                for g in sorted(bank,key=lambda g:fit(bank[g][0],m),reverse=True):
                    v=bank[g][0];key=(v['f']//11,v['h']//750,v['p'][0][0]//650,v['p'][1][0]//600,v['s']//10)
                    if ground_finish:key+=tuple(h//300 for h in v['last_foes'][:2])
                    if key in distinct:continue
                    distinct.add(key);elite.add(g)
                    if len(distinct)==4:break
            best=list(elite)
            for g in best:
                v,extra=bank[g];path=here/f'{stem}-{v["i"]}-request.json'
                if not path.exists():path.write_text(json.dumps(plan(dict(q,actions=[a for a in q['actions'] if a['frame']<window_cut]),add=[decode(a) for a in g]+extra),indent=2),encoding='utf8')
                if v['stop']=='stage_victory_projected':print('CLEAR',v['i'],flush=True);sys.exit(0)
            ch=max((v for v,_ in bank.values()),key=lambda v:fit(v,0));print(gen,idx,ch['k'],ch['f'],ch['i'],min(v['h'] for v,_ in bank.values()),flush=True)
            if len(bank)>1700:bank={g:t for g,t in bank.items() if g in elite or t[0]['gen']>=gen-3}
            todo=[]
