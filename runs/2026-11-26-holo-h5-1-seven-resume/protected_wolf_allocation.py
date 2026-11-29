"""Infer the second wolf launch window from nearest-target geometry in one replay."""
import json
from math import hypot, pi

from checkpoint import Checkpoint
from observed_timeline import W,here,ready
from pinned_inputs import warm
from replay_southern_policy import MID
from study import plan
from arkengine.baked_mount import single as f32
from arkengine.whitw_wolves import _nearest, _xy_step


CASES=((1628992184,818739297),(1407735752,1982040983),(1899906739,1061351616))


def inspect(seed,terrain):
    stem='left' if seed!=1899906739 else 'mature-windup'
    path=here/f'logos-response-{stem}-{seed}-{terrain}.json'
    q=json.loads(path.read_bytes())['request']
    cp=Checkpoint(q,6450)
    inputs=plan(q,drop=[6642])['actions']
    b=cp.node(inputs,end=7090)
    wolf=b.operators[W]
    h=wolf.handler
    count=1+int(h.board['attack@cnt'])+int(h.stage(6687)==3)
    spread_frames=0
    positions=[]
    for i in range(count):
        w=h._spawn(i,h.angle+2*pi*i/count)
        frames=0
        while w['clock']>h.step:
            w['clock']-=h.step
            frames+=1
            w['speed']=min(h.straight['_finalSpeed'],f32(w['speed']+f32(h.dt*h.straight['_deltaSpeedPerSec'])))
            w['position']=_xy_step(w['position'],w['direction'],w['speed'],h.dt)
        spread_frames=frames+1
        positions.append(w['position'])
    total=spread_frames+5
    tick=b.hostile.coroutines
    valid=set()
    candidates={}
    def record():
        tick()
        now=b.frame
        if now>=6450 and ready(wolf,now):
            valid.add(now)
        cast=now-total
        if cast not in valid or MID not in b.live or b.live[MID].cursor.hidden:
            return
        live=[dict(id=e.id,row=e.row,col=e.col) for e in b.live.values() if not e.cursor.hidden]
        chosen=[_nearest(pos,h.origin,live) for pos in positions]
        if chosen.count(MID)>=2:
            target=next(x for x in live if x['id']==MID)
            margins=[]
            for pos,uid in zip(positions,chosen):
                if uid!=MID:
                    continue
                d=lambda item:hypot(item['col']-pos[0],item['row']-pos[1])
                margins.append(min(d(x) for x in live if x['id']!=MID)-d(target))
            candidates[cast]=[chosen,round(min(margins),3)]
    b.hostile.coroutines=record
    b.run()
    spans=[]
    for frame,(targets,margin) in candidates.items():
        if spans and spans[-1][-1][0]+1==frame:
            spans[-1].append((frame,targets,margin))
        else:
            spans.append([(frame,targets,margin)])
    print(seed,'earliest',min(valid,default=None),'choices',
          [(s[0][0],s[-1][0],max(s,key=lambda x:x[2])) for s in spans],flush=True)


if __name__=='__main__':
    warm()
    for case in CASES:
        inspect(*case)
