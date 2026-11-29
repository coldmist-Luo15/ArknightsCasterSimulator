"""Generate legal moving relay lines from observed enemy positions before complete reruns."""
from study import *
from collections import Counter
from itertools import combinations
import random

vec={'l':(0,-1),'r':(0,1),'u':(1,0),'d':(-1,0)}
def label(cell):
    return chr(65+cell[0])+str(cell[1]+1)
def parse(tile):
    return ord(tile[0])-65,int(tile[1:])-1

def generate():
    q=load('volcano_lower_lane')
    b=RecalBattle(tables,q)
    wanted={}
    tick=b.hostile.objects
    def log():
        tick()
        if 4800<=b.frame<=6800 and b.frame%30==0:
            wanted[b.frame]=[(e.id,(round(e.row),round(e.col))) for e in b.live.values() if not e.cursor.hidden]
    b.hostile.objects=log
    d=b.run()
    legal={(r,c) for r in range(b.rows) for c in range(b.cols) if b.scene.tile(r,c)['buildableType'] in ('MELEE','RANGED','ALL') and b.scene.tile(r,c)['playerSideMask']=='ALL'}
    base_length=max(g['col'] for g in b.cards[A]['base_range']['grids'])
    blocked={parse(x) for x in ['F11','E9','C6']}
    def walk(host,direction,relays):
        path=[host]; left=base_length; direction=direction
        while left:
            y,x=path[-1];dy,dx=vec[direction];n=(y+dy,x+dx)
            if not(0<=n[0]<b.rows and 0<=n[1]<b.cols) or n in path:break
            path.append(n);left-=1
            if n in relays:
                direction=relays[n];left+=2
        return path
    def layouts(host,face,relay=()):
        path=walk(host,face,dict(relay))
        yield relay,path
        if len(relay)==3:return
        i=path.index(relay[-1][0])+1 if relay else 1
        for n in path[i:]:
            if n not in legal or n in blocked:continue
            for dr in vec:
                yield from layouts(host,face,relay+((n,dr),))
    early,mid,late=Counter(),Counter(),Counter()
    six=Counter()
    for f,rows in wanted.items():
        for uid,cell in rows:
            if f<=5390 and ('-f5-' in uid or '-f6-' in uid):
                early[cell]+=2; six[uid,cell]+=1
            if f<=5390 and '-f7-' in uid: early[cell]+=.35
            if 5390<f<6150:
                if '-f4-' in uid:mid[cell]+=1.9
                if '-f7-' in uid:mid[cell]+=1.5
            if 6000<f<=6700:
                if '-f7-' in uid:late[cell]+=1.
                if '-f4-' in uid:late[cell]+=.7
                if 'f9-a7-' in uid:late[cell]+=2.5
    def value(path,weights):return sum(weights[c] for c in path)
    plans=[]
    for h in ['D9','F7','F5','E5']:
        host=parse(h)
        for face in vec:
            area={}
            for rel,path in layouts(host,face):
                key=frozenset(path)
                if key not in area or len(rel)<len(area[key]):
                    area[key]=rel
            first=sorted(((value(path,early),rel,path) for path,rel in area.items() if len(rel)<=2),key=lambda x:-x[0])[:9]
            later=sorted(((value(path,mid)+.6*value(path,late),rel,path) for path,rel in area.items()),key=lambda x:-x[0])[:50]
            for esc,r1,p1 in first:
                if esc<60:continue
                old=set(r1)
                for lsc,r2,p2 in later:
                    new=set(r2);adds=new-old;rem=old-new
                    if len(adds)>3-len(old) or adds==set() and rem==set():continue
                    # An outgoing token may free its tile, while a different charge pays for its replacement.
                    plans.append((esc,lsc,h,face,r1,r2))
            # Include a successful-looking initial static line, then release a junction after wave one.
            first3=sorted(((value(path,early),rel,path) for path,rel in area.items() if len(rel)==3),key=lambda x:-x[0])[:12]
            for esc,r1,p1 in first3:
                for i in range(len(r1)):
                    r2=r1[:i]+r1[i+1:];p2=walk(host,face,dict(r2))
                    plans.append((esc,value(p2,mid)+.6*value(p2,late),h,face,r1,r2))
    plans.sort(key=lambda v:-(v[0]*v[1]))
    selected=[];seen=set();quota=Counter()
    for early_sc,late_sc,h,face,r1,r2 in plans:
        sig=(h,face,tuple(sorted(r1)),tuple(sorted(r2)))
        if sig in seen or quota[h,face]>=20:continue
        seen.add(sig);quota[h,face]+=1
        start=5399
        add=[put(4465,A,h,face)]
        for i,(cell,dr) in enumerate(r1):
            add.append(relay(4720+10*i,'abc'[i],label(cell),dr))
        for i,p in enumerate(r1):
            if p not in r2:
                add.append(dict(frame=start,operator_id=A,kind='relay_withdraw',relay='abc'[i]))
        for i,(cell,dr) in enumerate(x for x in r2 if x not in r1):
            add.append(relay(start+1+i,'xyz'[i],label(cell),dr))
        selected.append((h,face,round(early_sc),round(late_sc),add))
    out=here/'bends-legal.json'
    out.write_text(json.dumps(selected),encoding='utf8')
    print('候选',len(selected),'分布',quota,flush=True)

if __name__=='__main__':
    generate()
