from crossfire import *

def start(route):
    q=load(cases[route]);ds=[a for a in q['actions'] if 6505<=a['frame']<=8000];
    jf=next(a['frame'] for a in ds if a['operator_id']==J)
    def times(uid):return [a['frame'] for a in ds if a['operator_id']==uid]
    sf,sc=times(S);ef,ec=times(E);wf,=times(W)
    return ('F7',jf,'E9',sf,'l',sc,'F11',ef,'d',ec,wf,'E5','r',0,'D9','l',0)

def mutate(p,rng):
    v=list(p);j,s,e=v[0],v[2],v[6];x=rng.choices(range(len(v)),weights=(3,12,3,10,3,13,3,9,4,14,7,2,2,3,2,2,3))[0]
    highcells=('F7','E9','D9','F11','C6','F5','E5');dirs=('l','d','u','r')
    if x in (0,2,6,11,14):
        pool=highcells if x else (*highcells,'F9','E10','D10','E8','F8','F10','E7','C10')
        if x in (0,2,6):
            p0=rng.choice(pool)
            if p0 in (j,s,e) and p0!=v[x]:
                for at in (0,2,6):
                    if v[at]==p0 and (at==0 or v[x] in highcells):v[at]=v[x];break
                else:return tuple(v)
            v[x]=p0
        else:v[x]=rng.choice(pool)
    elif x in (4,8,12,15):v[x]=rng.choice(dirs)
    elif x in (13,16):v[x]=rng.choice((0,1,18,35,73,120,200,330,490))
    else:
        lo,hi={1:(6630,7270),3:(6506,7390),5:(6770,7860),7:(6937,7730),9:(7090,8260),10:(6570,7610)}[x]
        step=rng.choices((1,3,6,12,24,48,90,145,225),weights=(2,2,3,4,4,3,2,1,1))[0]*rng.choice((-1,1))
        v[x]=max(lo,min(hi,v[x]+step))
        if x==1 and abs(p[10]-p[1])<6 and rng.random()<.8:v[10]+=step
        if x==3 and rng.random()<.45:v[5]+=step
        if x==7 and rng.random()<.45:v[9]+=step
    return tuple(v)

def rank(r,objective):
    clear=r['stop']=='stage_victory_projected';g=r['wing_kills'];hp=r['wing_hp'];k=r['k'];f=r['f'];s=r['snow_end']
    if objective==0:return (clear,g,-hp,k,f)
    if objective==1:return (clear,k,f,-hp)
    if objective==2:return (clear,g,-hp,min(8350,s),f)
    if objective==3:return (clear,min(f,9400)//120,g,-hp,k)
    return (clear, (300000-hp)/3000+g*2+max(0,min(f,10000)-7800)/160,k,f)

if __name__=='__main__':
    route,tagstr,gens,size,w=sys.argv[1:];tag,gens,size,w=map(int,(tagstr,gens,size,w));rng=random.Random(tag);starting=start(route)
    allrows={};recent=[starting];pending=[starting];best_saved=set();index=0
    with ProcessPoolExecutor(w) as pool,(here/f'evo-{route}-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as stream:
        for gen in range(gens):
            seen=set(pending)
            while len(pending)<size:
                cand=rng.choice(recent)
                for _ in range(rng.choices((1,2,3,4,6),weights=(7,6,4,2,1))[0]):cand=mutate(cand,rng)
                if cand in seen or cand in allrows:continue
                seen.add(cand);pending.append(cand)
            jobs=[(index+i,route,o) for i,o in enumerate(pending)];index+=len(jobs)
            for r,v in pool.map(simulate,jobs,chunksize=2):
                p=tuple(r['p']);allrows[p]=r;print(json.dumps(r,ensure_ascii=False),file=stream)
                if r['wing_kills']==r['wing_count']==9 or r['k']>35 or r['f']>8900:
                    name=f'evo-{route}-{tag}-{r["i"]}';(here/(name+'-request.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8');best_saved.add(p)
                    if r['stop']=='stage_victory_projected':print('WIN',name,flush=True)
            top={starting};scope=list(allrows)
            for criterion in range(5):
                fav=sorted(scope,key=lambda p:rank(allrows[p],criterion),reverse=True);distinct=set()
                for p in fav:
                    row=allrows[p];sig=(row['k'],row['f']//12,row['wing_kills'],row['wing_hp']//190, p[0],p[2],p[6])
                    if sig not in distinct:top.add(p);distinct.add(sig)
                    if len(distinct)>=8:break
            recent=sorted(top);pending=[];best=max(allrows.values(),key=lambda x:rank(x,1));front=max(allrows.values(),key=lambda x:rank(x,0))
            print(gen+1,best['k'],best['f'],front['wing_kills'],front['wing_hp'],flush=True)
            if best['stop']=='stage_victory_projected':break
