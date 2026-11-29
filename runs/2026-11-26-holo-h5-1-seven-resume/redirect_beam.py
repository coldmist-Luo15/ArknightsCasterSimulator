"""Use the actual relay card in S3, choosing new turns as the sponsor, A1s and artillery leave the previous firing line."""
from rolling import *
from pinned_inputs import warm
from arkengine.caster_ranges import DIRECTION
from arkengine.caster_catalog import caster_loadout_options,pick_caster
from functools import lru_cache
mem={}
@lru_cache(maxsize=90)
def layouts(origin,heading,rows,cols,length,legal):
    legal=set(legal);layouts={}
    def branch(path,left,dr,turns):
        if not left:
            layouts.setdefault((turns,tuple(path)),None);return
        delta=DIRECTION[dr];n=(path[-1][0]+delta[0],path[-1][1]+delta[1])
        if n in path or not(0<=n[0]<rows and 0<=n[1]<cols):
            layouts.setdefault((turns,tuple(path)),None);return
        walked=path+(n,);branch(walked,left-1,dr,turns)
        if len(turns)<3 and n in legal:
            for new,step in DIRECTION.items():
                if step[0]*delta[0]+step[1]*delta[1]<0:continue
                branch(walked,left+1,new,turns+((n,new),))
    branch((origin,),length,heading,())
    choices={}
    for turns,path in layouts:
        key=frozenset(path)
        if key not in choices or len(choices[key])>len(turns):choices[key]=turns
    return [(path,turns) for path,turns in choices.items()]

def run_case(job):
    i,root,old,sd=job;r=random.Random(sd);key=root,old
    if key not in mem:
        q=plan(load(root),squad={old:pick_caster(caster_loadout_options(tables),A,3)})
        mem[key]=q,Checkpoint(q,945)
    q,cp=mem[key];v=dict(q,actions=[a.copy() for a in q['actions'] if a['operator_id']!=old])
    b=cp.node(v['actions']);oldtick=b.hostile.coroutines;fixed=[];sold=set();bought=set();used=[];last=-9999;head=0;desired=();checked=-9999;num=0
    oldplace=[a for a in q['actions'] if a['operator_id']==old and 'row' in a];oldout=[a for a in q['actions'] if a['operator_id']==old and a.get('kind')=='withdraw']
    choices=[];hold=r.choice((0,0,9,55,110,155))
    for j,a in enumerate(oldplace):
        orig=chr(65+a['row'])+str(a['col']+1)
        options=[orig,orig,orig,'D9','E9','F7','F11','F5','E5','C6']
        t=r.choice(options);direction=r.choice(('l','r','u','d')) if t!=orig or r.random()<.6 else a['direction'][0].lower()
        choices.append((max(950,a['frame']+r.choice((0,0,0,8,30,100))),t,direction,orig))
    spacing=r.choice((60,90,120,150,180));reserve=r.choice((0,2,5,8,12));relspend=r.choice((1,3,3))
    legal=tuple((y,x) for y in range(b.rows) for x in range(b.cols) if b.scene.tile(y,x)['buildableType'] in ('MELEE','RANGED','ALL') and b.scene.tile(y,x)['playerSideMask']=='ALL' and {'row':y,'col':x} not in (b.scene.level['tilesDisallowToLocate'] or []))
    length=max(c['col'] for c in b.cards[A]['base_range']['grids']);targetbias=r.choice((.7,1.,1.5,2.,3.));penc=r.choice((.4,1.2,2.2))
    def add(a):fixed.append(a);b.actions[a['frame']].append(a)
    def clock():
        nonlocal last,checked,desired,num,head
        oldtick();f=b.frame
        if f%3:return
        a=b.operators.get(A)
        if a is None:
            for j,(t,tile,d,orig) in enumerate(choices):
                if j in bought or f<t or f<b.ready_at[A]:continue
                if j+1<len(choices) and f>choices[j+1][0]-111:continue
                price=int(b.cards[A]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[A])))
                if b.dp<price:continue
                if tuple(pos(tile).values()) in b.occupied():
                    if f-t<100:continue
                    tile=next((s for s in (orig,'D9','F11','F7','C6','E9','F5','E5') if tuple(pos(s).values()) not in b.occupied()),None)
                if tile:
                    add(put(f,A,tile,d));bought.add(j);head=f;last=-9999;checked=-9999;desired=();break
            return
        for j,act in enumerate(oldout):
            if j in sold or f<act['frame'] or f-act['frame']>6 or j not in bought:continue
            sold.add(j)
            if len(choices)>1 and j==0:
                add(out(f,A));return
        h=a.handler;card=h.field.card
        if ready(a,f) and f-last>250 and f-head>=hold:
            add(cast(f,A));last=f;used.append(f);checked=-9999;return
        if f-checked>=spacing or f-last==3:
            checked=f; data=Counter()
            for e in b.live.values():
                if e.cursor.hidden:continue
                tile=round(e.row),round(e.col)
                wt=1.8
                if e.id=='w0-f4-a0-n0':wt=6.8
                elif 'emppnt' in e.key:wt=4.*targetbias
                elif 'lazerd' in e.key:wt=3.5
                elif 'lunmag' in e.key:wt=2.9
                data[tile]+=wt
            for ally in b.operators.values():
                if ally.uid in (E,B,L,M,W,S,T):data[ally.row,ally.col]+=penc
            stock=card.capacity if card.boosted else min(card.capacity,relspend)
            current={((x['row'],x['col']),x['direction']) for x in card.active.values()}
            occupied=b.occupied();forms=layouts((a.row,a.col),a.direction,b.rows,b.cols,length,legal)
            best=-1e10;ideal=()
            for path,turns in forms:
                if len(turns)>stock or any(t in occupied for t,d in turns):continue
                score=sum(data[t] for t in path)-1.3*len(turns)+2.2*sum(el in current for el in turns)
                if score>best:best=score;ideal=turns
            desired=ideal
        active={((x['row'],x['col']),x['direction']):k for k,x in card.active.items()}
        for el,k in active.items():
            if el not in desired:
                add(dict(frame=f,operator_id=A,kind='relay_withdraw',relay=k));return
        if card.ready and b.dp>=card.cost+reserve:
            for (y,x),d in desired:
                if ((y,x),d) in active:continue
                un=f'beam{num}';num+=1;add(dict(frame=f,operator_id=A,kind='relay_deploy',relay=un,row=y,col=x,direction=d));return
    b.hostile.coroutines=clock;d=b.run();ev=d['events'];loss=next(((e['target'],round(e['hp'])) for e in ev if e['kind']=='enemy_escaped'),('',0));dead={e['target'] for e in ev if e['kind']=='enemy_killed'}
    rec=dict(i=i,old=old,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],loss=loss,casts=used,relay=sum(e['kind']=='relay_deploy' for e in ev),withdraw=sum(e['kind']=='relay_withdraw' and e.get('cause')=='manual' for e in ev),drop='w0-f4-a0-n0' in dead,h=round(sum(x.hp for x in b.live.values())/2**32)+loss[1])
    return rec,plan(v,add=fixed)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={}
    jobs=[(i,r.choice(roots),r.choices((B,M,T,W,E),weights=(5,4,3,2,1))[0],r.randrange(2**30)) for i in range(n)]
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'redirect-beam-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(run_case,jobs,chunksize=2):
            print(json.dumps(v),file=log);key=v['old'],v['root'],v['k'],bool(v['withdraw']),v['drop'];val=(v['f'],-v['h'])
            if val>best.get(key,()):
                best[key]=val;(here/f'redirect-beam-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
