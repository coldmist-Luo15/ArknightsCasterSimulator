"""Use the third deployment window when the northern cannon is the last enemy."""
import json
import sys
from math import hypot

from pinned_inputs import warm
warm()
from checkpoint import Checkpoint
from observed_timeline import B,E,L,M,S,T,W,NORTH_GUN,here,price,ready,same_inputs,tables,valid_win
from study import cast,plan,pos,put,run_caster_stage
from arkengine.attack_range import circle_in_range,range_cells


def evaluate(stem):
    source=here/f"{stem}.json"
    q=json.loads(source.read_bytes())["request"]
    cp=Checkpoint(q,11100)
    if not cp.playable:
        print(stem,cp.prefix_report["kills"],cp.prefix_report["through_frame"])
        return
    b=cp.node(q["actions"])
    prev=b.hostile.coroutines
    inputs=[]
    visited=set()
    sites=[(t,pos(t)) for t in ("F7","F5","E5","C6","D9","E9","F11")]
    directions={"r":"RIGHT","l":"LEFT","u":"UP","d":"DOWN"}
    choices=(E,B,L,S,M,T,W)
    shapes={(u,t,heading):range_cells(b.cards[u]["base_range"],{**loc,"direction":d},b.rows,b.cols)
            for u in choices for t,loc in sites for heading,d in directions.items()}
    def issue(a):
        inputs.append(a)
        b.actions[a["frame"]].append(a)
    def late():
        prev()
        f=b.frame
        if b.life<=0 or set(b.live)!={NORTH_GUN} or f<max(b.spawns):
            return
        e=b.live[NORTH_GUN]
        if e.cursor.hidden or e.hp>11000*2**32:
            return
        for actor in tuple(b.operators.values()):
            if actor.uid in visited and ready(actor,f) and f>=actor.deployed_frame+90 and not any(a.get("kind")=="skill" and a["operator_id"]==actor.uid for a in inputs):
                cells=getattr(actor.handler,"skill_cells",getattr(actor.handler,"skill",None))
                if isinstance(cells,(list,tuple)) and circle_in_range(e.row,e.col,e.radius,cells,box_query=True):
                    issue(cast(f,actor.uid))
        if any(u in b.operators for u in visited):
            return
        for u in choices:
            if u in visited or u in b.operators or b.ready_at[u]>f or b.dp<price(b,u):
                continue
            for tile,loc in sites:
                r,c=loc["row"],loc["col"]
                if (r,c) in b.occupied() or hypot(e.row-r,e.col-c)<=2.42:
                    continue
                faces=[heading for heading in directions if circle_in_range(e.row,e.col,e.radius,shapes[u,tile,heading],box_query=True)]
                if faces:
                    issue(put(f,u,tile,faces[0]))
                    visited.add(u)
                    return
    b.hostile.coroutines=late
    d=b.run()
    print(stem,d["kills"],d["through_frame"],valid_win(d),inputs,flush=True)
    if inputs or valid_win(d):
        expanded=plan(q,drop=[a["frame"] for a in q["actions"]],add=same_inputs(d))
        assert run_caster_stage(tables,expanded)==d
        (here/f"extra-deployment-{stem}.json").write_text(json.dumps(dict(request=expanded,result=d,actions=inputs)),encoding="utf8")


if __name__=="__main__":
    for n in sys.argv[1:]:
        evaluate(n)
