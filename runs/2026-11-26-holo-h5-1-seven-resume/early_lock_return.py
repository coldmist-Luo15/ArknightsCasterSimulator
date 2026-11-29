"""Try an earlier return for Logos without moving the established device."""
import json
import sys
from math import hypot

from checkpoint import Checkpoint
from experiment_rows import run_rows
from observed_timeline import L,M,E,T,here,ready,same_inputs,tables,valid_win
from study import cast,out,plan,put,run_caster_stage

WINGS={"w0-f11-a8-n0","w0-f11-a9-n0","w0-f11-a10-n0"}

def play(job):
    name,mode,seed,nav=job
    q=json.loads((here/f"logos-response-safehandoff-{seed}-{nav}.json").read_bytes())["request"]
    leave,site,head= {"west-lock":(5380,"E5","d"),"west-late-lock":(5500,"E5","d"),
                     "south-lock-if-safe":(5380,"C6","r")}[name]
    kept=[a for a in q["actions"] if not (a["operator_id"]==L and a["frame"]>=5754 or a["operator_id"]==M and a["frame"]==9576)]
    v=plan({**q,"actions":kept},add=[out(leave,L)])
    cp=Checkpoint(v,5300)
    if not cp.playable:
        d=cp.prefix_report
        return dict(i=name,battle=seed,map=nav,k=d["kills"],win=False,loss="prefix")
    b=cp.node(v["actions"])
    old=b.hostile.coroutines
    ops=[]
    r,c={"E5":(4,4),"C6":(2,5)}[site]
    inputs=set()
    def issue(key,action):
        inputs.add(key);ops.append(action);b.actions[b.frame].append(action)
    def react():
        old()
        f=b.frame
        if b.life<=0 or not 9010<=f<=10600:
            return
        actor=b.operators.get(L)
        if actor and ready(actor,f) and "cast" not in inputs:
            enemies=b.targets(actor,actor.handler.skill_cells)
            if enemies and (enemies[0].id in WINGS or f>=9890):
                issue("cast",cast(f,L))
        if "land" in inputs or actor or f<b.ready_at[L] or (r,c) in b.occupied():
            return
        if any(u.key=="enemy_1112_emppnt_2" and not u.cursor.hidden and not b.disarmed(u)
                and hypot(u.row-r,u.col-c)<=2.29 for u in b.live.values()):
            return
        issue("land",put(f,L,site,head))
    b.hostile.coroutines=react
    d=b.run()
    info=dict(i=name,battle=seed,map=nav,k=d["kills"],win=valid_win(d),actions=ops,
              loss=next(((e["target"],round(e["hp"])) for e in d["events"] if e["kind"]=="enemy_escaped"),None))
    if info["win"] or d["kills"]>=60 and ops:
        expanded=plan(v,drop=[a["frame"] for a in v["actions"]],add=same_inputs(d))
        assert run_caster_stage(tables,expanded)==d
        (here/f"early-lock-return-{name}-{seed}-{nav}.json").write_text(json.dumps(dict(request=expanded,result=d,record=info)),encoding="utf8")
    return info

if __name__=="__main__":
    pairs=[(628155088,196929602),(1257960646,842931806),(1601499280,1104354708),(1106834848,1419395519)]
    run_rows(here/f"early-lock-return-{sys.argv[1]}.jsonl",play,[(n,"probe",a,b) for a,b in pairs for n in sys.argv[2:]],3)
