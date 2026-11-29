"""Search fixed player inputs using the actual DP, free platforms, ready skills and attack locks from each parent replay."""
from wing_evolution import encode,decode,input_order
from rolling import *
from arkengine.attack_range import range_cells
from pinned_inputs import warm
import os
endurance = os.environ.get('ARK_SEVEN_LINE_SURVIVAL') == '1'
finish_focus = os.environ.get('ARK_SEVEN_FINISH_TARGETS') == '1'
space={};common={}
dirlist='lrud'
def square(r,c):return chr(65+r)+str(c+1)
def node(root,cut):
    if (root,cut) not in space:
        q=load(root);q.pop('end_frame',None);space[root,cut]=q,Checkpoint(q,cut)
    return space[root,cut]
def evaluate(job):
    root,cut,g=job;q,cp=node(root,cut);b=cp.node([decode(t) for t in g]);old=b.hostile.coroutines;hints=[];fd=cut
    reserves=[0.,0.,0.,0.,0.,0.]
    step=105 if cut>6100 else 165
    def observe():
        old();f=b.frame
        if (f-cut)%step:return
        occupied=tuple(sorted(square(a.row,a.col) for a in b.operators.values()))
        offers=[];skills=[]
        for u in b.cards:
            if u==A:continue
            if (a:=b.operators.get(u)) is not None:
                if ready(a,f):skills.append(u)
            elif f>=b.ready_at[u] and b.dp>=int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u]))):offers.append(u)
        if b.inventory.get(J) and b.dp>=40:offers.append(J)
        if endurance and f>=8850:
            live=sum(1+.5*(u in (W,M,B,S,E)) for u in b.operators if u in b.cards)
            device=any(a.uid==J for a in b.operators.values())
            late=sum(1 for u in b.cards if u not in b.operators and b.ready_at[u]<=f+210)
            eop=b.operators.get(E);mop=b.operators.get(M);wop=b.operators.get(W)
            reserves[0]+=float(device)*step/120
            reserves[1]+=(live+.55*late)*max(0,f-9220)*step/24000
            if f>=9780:
                reserves[2]+=step/70*(live+.55*late)
                reserves[3]+=step/90*((W in b.operators)+(S in b.operators)+(M in b.operators)+.3*late)
            if eop and eop.handler.mode is not None:reserves[4]+=step/30
            if wop and mop:reserves[5]+=step/120
        if not offers and not skills and f%2: return
        enemies=tuple((round(e.row,1),round(e.col,1),3 if e.id.startswith('w0-f12-') else 2 if 'emppnt' in e.key or e.id.startswith('w0-f11-') else 1)
            for e in b.live.values() if not e.cursor.hidden)
        hints.append((f,occupied,tuple(offers),tuple(skills),enemies))
    b.hostile.coroutines=observe;d=b.run();es=d['events'];dead={e['target'] for e in es if e['kind']=='enemy_killed'}
    leak=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),('',0))
    items=[s for bucket in b.spawns.values() for s in bucket]
    health={}
    for s in items:
        uid=s['instance_id']
        if uid in dead:health[uid]=0
        elif uid in b.enemies:health[uid]=max(0,round(b.enemies[uid].hp/2**32))
        else:health[uid]=round(b.scene.enemies[s['enemy_key']]['attributes']['maxHp']['m_value'])
    large=sum(v for k,v in health.items() if k.startswith('w0-f12-'))
    tail=sum(health.get(f'w0-f11-a{a}-n0',0) for a in (8,9,10))
    guns=sum(health.get(k,0) for k in ('w0-f9-a1-n0','w0-f11-a6-n0','w0-f11-a7-n0'))
    early=sum(v for k,v in health.items() if k.startswith(('w0-f0-','w0-f1-','w0-f2-','w0-f3-','w0-f4-')))
    danger=leak[1]
    for e in b.live.values():
        if e.cursor.hidden:continue
        distance=max(0,e.priority()[1]*.1)
        danger+=health[e.id]/(1+distance*.22)**2
    downs=[(e['frame'],e['operator_id']) for e in es if e['kind']=='operator_defeated' and e['frame']>=cut]
    locks=[(e['frame'],e['release_frame'],e['targets'][0]) for e in es if e['frame']>=cut and e['kind']=='enemy_attack_start' and e['attack']=='artillery' and e['targets']]
    blessed=[(e['frame'],e.get('operator_id')) for e in es if e['kind']=='blessing_consumed' and e['frame']>=cut]
    ignored={(e['frame'],e.get('operator_id')) for e in es if e['kind'].endswith('_rejected') and e.get('operator_id')!=B}
    effective=tuple(a for a in g if (a[0],a[1]) not in ignored)
    if not effective:effective=g
    fits=[(len(o),f) for f,o,_,_,_ in hints if f>=cut+400]
    strength=sum((n-1)*min(1,max(.25,(f-6500)/2300)) for n,f in fits)*step/240
    runner=(root,cut)
    rec=dict(k=d['kills'],f=d['through_frame'],stop=d['stop'],life=d['remaining_life'],unresolved=d['combat_unresolved'],count=d['scheduled'],
             h=sum(health.values()),a2=large,tail=tail,gun=guns,near=round(danger),e=early,loss=leak[1],support=round(strength,2),alive=len(b.operators),
             ak=sum(k.startswith('w0-f12-') for k in dead),low=sum(f'w0-f11-a{a}-n0' in dead for a in (8,9,10)),bad=len(ignored))
    if endurance:rec['reserve']=[round(i,2) for i in reserves]
    if finish_focus:
        rec['finish_hp']=[health.get(f'w0-f{wave}-a{slot}-n0',0) for wave,slot in ((11,6),(11,7),(13,1),(13,3),(13,4))]
    return rec,(hints,downs,locks,blessed),effective
def field_setup(q):
    b=RecalBattle(tables,q)
    for u,c in b.cards.items():
        if u==A:continue
        for t in tiles:
            for d in dirlist:
                rg=c['skill_range'] if u in (S,E,B,T,M) and c['skill_range'] else c['base_range']
                common[u,t,d]=set(range_cells(rg,put(0,u,t,d),b.rows,b.cols))
def orient(u,site,snap,rg):
    if u==J:return 'l'
    pts=snap[-1]
    if not pts:return rg.choice(dirlist)
    ranks=[(sum(w for r,c,w in pts if (round(r),round(c)) in common.get((u,site,d),())),d) for d in dirlist]
    if rg.random()<.2:return rg.choice(dirlist)
    m=max(x[0] for x in ranks);return rg.choice([d for n,d in ranks if n==m])
def order(v):return tuple(sorted(set(v),key=input_order))
def mutate(g,context,rng,cut,upper):
    hints,downs,locks,blessed=context
    if not hints:return g
    v=list(g);d0=lambda:rng.choice((-1,1))*rng.choice((2,5,10,18,32,56,96,165,255,370))
    if endurance and rng.random()<.27:
        places=[a for a in g if a[2]=='put' and a[1]!=J]
        if len(places)>=2 and rng.random()<.48:
            a,b=rng.sample(places,2)
            if a[1]!=b[1] and a[3]!=b[3]:
                v.remove(a);v.remove(b);v.extend(((a[0],a[1],a[2],b[3],rng.choice(dirlist)),(b[0],b[1],b[2],a[3],rng.choice(dirlist))))
                return order(v)
        if places:
            a=rng.choice(places);f,u,_,site,head=a
            if f>cut+150 and rng.random()<.58:
                # Exchange one middle-wave card and its skill for a later entrance.
                delta=rng.choice((-520,-310,-140,270,500,750,1060,1370,1690))
                v=[(max(cut,x[0]+delta),*x[1:]) if x[1]==u and x[0]>=f else x for x in v]
            else:
                f=max(cut+2,f+rng.randrange(120,690,9));v.append((f,u,'withdraw','',''))
                ret=f+rng.choice((3370,3490,3680,3790))
                if ret<upper:
                    v.append((ret,u,'put',rng.choice(tiles),rng.choice(dirlist)));v.append((ret+rng.choice((175,240,305,425)),u,'skill','',''))
            return order(x for x in v if x[0]<upper)
    choice=rng.choices(('skill','put','edit','draw','death','lock','rotate','burst','timeline','delete','relocate'),weights=(16,18,12,8,5,9,6,9,7,4,6))[0]
    h=rng.choice(hints);f,occupied,offers,skills,es=h
    if choice=='skill':
        pool=[x for x in hints if x[3]]
        if not pool:return g
        h=rng.choice(pool);u=rng.choice(h[3]);ff=max(cut,h[0]+rng.choice((0,0,0,6,25,44,70)))
        if rng.random()<.45:v=[a for a in v if not (a[1]==u and a[2]=='skill' and abs(a[0]-ff)<210)]
        v.append((ff,u,'skill','',''))
    elif choice in ('put','draw'):
        pool=[x for x in hints if x[2] and len(x[1])<len(tiles)]
        if not pool:return g
        h=rng.choice(pool);f,occupied,offers,_,_=h;u=rng.choice(offers)
        free=[t for t in tiles if t not in occupied]
        if not free:return g
        nxt=min(hints,key=lambda x:abs(x[0]-(f+(360 if u in (B,E,M) else 180))))
        if rng.random()<.64 and u!=J:
            cand=[(sum(w for row,col,w in nxt[-1] if (round(row),round(col)) in common.get((u,t,d),())),t,d) for t in free for d in dirlist]
            top=sorted(cand,key=lambda x:x[0],reverse=True)[:max(2,len(cand)//4)];_,t,d=rng.choice(top)
        else:t=rng.choice(free);d=orient(u,t,nxt,rng)
        f=max(cut,f+rng.choice((0,0,0,9,22,51)))
        v.append((f,u,'put',t,d))
        if u!=J:
            delay={E:(70,115,175,230,310,385),L:(195,235,300,355,460),M:(650,705,850,910),S:(175,195,240,320),W:(355,410,460,500),B:(16,55,155,310),T:(195,235,270,350),N:(60,100,150)}.get(u,(320,))
            ff=f+rng.choice(delay);v.append((ff,u,'skill','',''))
            if u==B and rng.random()<.4:v.append((ff+rng.choice((80,150,210,300)),u,'skill','',''))
    elif choice=='lock' and locks:
        f,release,u=rng.choice(locks)
        if u==J or '#' in u:return g
        v.append((rng.randint(f,max(f,release-1)),u,'withdraw','',''))
    elif choice=='death' and downs:
        f,u=rng.choice(downs)
        if u==J:return g
        v.append((max(cut,f-rng.choice((1,5,15,45,100,170))),u,'withdraw','',''))
    elif choice=='burst':
        op=[a for a in v if a[2]=='skill']
        if not op:return g
        a=rng.choice(op);ff=max(cut,a[0]+d0())
        if a[1]==B and rng.random()<.5:
            v=[o for o in v if not(o[1]==B and o[2]=='skill' and a[0]<o[0]<a[0]+465)]
            if rng.random()<.3:v.append((a[0]+rng.randint(100,355),B,'skill','',''))
        else:
            v.remove(a);v.append((ff,*a[1:]))
    elif choice in ('rotate','relocate'):
        opts=[a for a in v if a[2]=='put']
        if not opts:return g
        a=rng.choice(opts);f,u,_,t,d=a
        h=min(hints,key=lambda x:abs(x[0]-f));future=min(hints,key=lambda x:abs(x[0]-(f+350)))
        if choice=='relocate':
            ok=[s for s in tiles if s not in h[1] and s!=t]
            if not ok:return g
            t=rng.choice(ok)
        d=orient(u,t,future,rng)
        if choice=='rotate' and d==a[4]:d=rng.choice(dirlist)
        v.remove(a);v.append((f,u,'put',t,d))
    elif choice=='timeline':
        if not v:return g
        key=rng.choice(v);shift=d0();v=[(max(cut,a[0]+shift),*a[1:]) if a[1]==key[1] and a[0]>=key[0] else a for a in v]
    elif choice=='delete':
        if v:v.remove(rng.choice(v))
    else:
        if not v:return g
        a=rng.choice(v);v.remove(a);v.append((max(cut,a[0]+d0()),*a[1:]))
    return order(a for a in v if a[0]<upper)
def fitness(v,mode):
    win=v['stop']=='stage_victory_projected' and not v['unresolved']
    k=v['k'];f=v['f'];h=v['h'];a=v['a2'];tail=v['tail'];gun=v['gun'];near=v['near'];s=v['support']
    vals=[
        (k,f,-h),(f,-near,-h),(-h,k,f),(-near,k,f),(-a-tail,-h,k),(-tail-a*.22,-near,k),(-a,-near,k),
        (-gun-.30*tail,k,f),(s+f/100+k*.7,-h),(k*1.4+f/85-h/8500-near/8000,-v['bad']),(-v['e'],k,f),
        (v['ak']+v['low'],k,-h),(f//230,k,-v['loss']),(-v['gun']*.65-v['a2']*.8-v['tail']*.7-v['near']*.8,k)]
    if endurance:
        dev,power,late,core,fire,duo=v['reserve']
        vals.extend([(power+k*.55+f/190-h/8000,-h),(late+k*.7+f/120-h/4500,-near),
                     (core+k/2+f/160-near/4000,-h),(dev+k*.8+f/150-h/6500,late),
                     (fire+f/170-h/3800+k*.6,-near),(duo+f/150+k*.8-h/4300,-near),
                     (v['ak']+v['low'],late+k/2-h/3500,-near),(late-gun/1800+f/150,k)])
    if finish_focus:
        south,north,runner1,runner3,runner4=v['finish_hp']
        other=max(0,h-sum(v['finish_hp']))
        for group in ((south,),(runner1,),(runner3,),(south,runner1),(south,runner3),(runner1,runner3),(north,runner4)):
            vals.append((-sum(group)-.45*other-.15*h,k,f))
        vals.extend([(-other-.32*h,k,f),(k,-h,-near),
                     (k*6000-h-.8*max(v['finish_hp'])-.6*other,f)])
    return win,*vals[mode],-v['bad']
def main():
    warm()
    tag,w,cut,pop,gens=map(int,sys.argv[1:6]);root,*donors=sys.argv[6:];q=load(root);field_setup(q)
    rng=random.Random(tag);bank={};pop0=[];idx=0;name=f'axis-search-{tag}';healthfile=here/(name+'.jsonl')
    for donor in [root,*donors]:
        v=load(donor)
        acts=[a for a in v['actions'] if a['frame']>=cut and (a['operator_id'] in {x['operator_id'] for x in q['squad']} or a['operator_id']==J) and a.get('kind','put') in ('put','skill','withdraw')]
        g=order(encode(a) for a in acts)
        if g not in pop0:pop0.append(g)
    elite=[];todo=pop0
    def save(g):
        gen,r,c,ident=bank[g];path=here/f'{name}-{ident}-request.json'
        if not path.exists():path.write_text(json.dumps(plan(dict(q,actions=[a for a in q['actions'] if a['frame']<cut]),add=[decode(a) for a in g]),indent=2),encoding='utf8')
    with ProcessPoolExecutor(w,initializer=warm) as pool,healthfile.open('w',encoding='utf8',buffering=1) as out:
        for gen in range(gens):
            uniq=set(todo)
            if gen:
                while len(todo)<pop:
                    parent=rng.choice(elite);child=parent;ctx=bank[parent][2]
                    if len(elite)>1 and rng.random()<.16:
                        other=rng.choice(elite);pivot=rng.randrange(cut+50,max(cut+51,bank[parent][1]['f']+1))
                        if rng.random()<.5:child=order([a for a in child if a[0]<pivot]+[a for a in other if a[0]>=pivot])
                        else:
                            u=rng.choice([a[1] for a in child] or [S]);child=order([a for a in child if a[1]!=u]+[a for a in other if a[1]==u])
                    for _ in range(rng.choices((1,2,3,5),weights=(5,4,2,1))[0]):child=mutate(child,ctx,rng,cut,15100)
                    if child in uniq or child in bank:continue
                    uniq.add(child);todo.append(child)
            jobs=[(root,cut,g) for g in todo]
            for raw,(rec,ctx,g) in zip(todo,pool.map(evaluate,jobs,chunksize=3),strict=True):
                # Between generations use the accepted fixed inputs. Keep every original outcome indexed.
                if g not in bank:
                    bank[g]=(gen,rec,ctx,idx)
                    print(json.dumps(dict(rec,i=idx,gen=gen)),file=out);idx+=1
                    if rec['stop']=='stage_victory_projected' and not rec['unresolved']:save(g);print('CLEAR',idx-1,flush=True);return
            picks=set()
            for mode in range((22 if endurance else 14)+(10 if finish_focus else 0)):
                shapes=set()
                for g in sorted(bank,key=lambda a:fitness(bank[a][1],mode),reverse=True):
                    v=bank[g][1];shape=(v['k'],v['f']//20,v['h']//1500,v['a2']//800,v['tail']//650,v['gun']//1000)
                    if shape in shapes:continue
                    shapes.add(shape);picks.add(g)
                    if len(shapes)>=3:break
            elite=sorted(picks);todo=[]
            for g in elite:save(g)
            best=max(bank.values(),key=lambda x:fitness(x[1],0))
            print(gen,len(bank),len(elite),best[1]['k'],best[1]['f'],best[3],min(v[1]['h'] for v in bank.values()),flush=True)
            if len(bank)>2200:
                active=set(elite);limit=gen-6
                bank={g:v for g,v in bank.items() if g in active or v[0]>=limit}
if __name__=='__main__':main()
