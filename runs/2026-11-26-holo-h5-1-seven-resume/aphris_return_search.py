"""Reserve Snow's third deployment around the actual northern artillery release."""
import json
from time import perf_counter

from checkpoint import Checkpoint
from observed_timeline import L,S,W,cast,here,ready,run_caster_stage,same_inputs,tables,valid_win
from study import out,plan,put


PROOF="aphris-tail-two-cover-9001.json"
CASES={
 "base":None,
 "last-pulse-f7":(6731,10408,"F7","r",10409,"E5","r"),
 "last-pulse-e9":(6731,10408,"E9","l",10409,"E5","r"),
 "last-pulse-e9-up":(6731,10408,"E9","u",10409,"E5","r"),
 "late-f7-west":(6798,10474,"F7","l",10475,"E5","r"),
 "late-e9":(6798,10474,"E9","l",10475,"E5","r"),
 "late-down":(6798,10474,"F7","d",10475,"E5","r"),
 "late-e9-focus":(6798,10474,"E9","d",10475,"F7","d"),
 "east-guard":(6798,10474,"F7","r",10476,"D9","u"),
}
SHIFT_SNOW = {
 "snow-pulse-f7":(5691,6733,10409,"F7","r",10410,"E5","r"),
 "snow-pulse-e9":(5691,6733,10409,"E9","l",10410,"E5","r"),
 "snow-pulse-earlier":(5678,6728,10404,"F7","d",10405,"E5","r"),
 "snow-pulse-earliest":(5662,6712,10388,"F7","r",10389,"E5","r"),
}
SPLIT_SHOT = {
 "northern-bait-e9":(6798,10474,"F7","r",10410,"E9","l"),
 "northern-bait-e9-snow-down":(6798,10474,"F7","d",10410,"E9","u"),
 "northern-bait-f7-snow-north":(6798,10474,"C6","u",10410,"F7","r"),
 "northern-bait-f7-snow-east":(6798,10474,"C6","r",10410,"F7","r"),
 "northern-bait-f7-snow-south":(6798,10474,"C6","d",10410,"F7","r"),
 "northern-bait-e9-snow-c6":(6798,10474,"C6","r",10410,"E9","l"),
}


def run():
    q=json.loads((here/PROOF).read_bytes())["request"]
    start=perf_counter()
    import sys
    shift=len(sys.argv)>1 and sys.argv[1]=="shift"
    split=len(sys.argv)>1 and sys.argv[1]=="split"
    cp=Checkpoint(q,5630 if shift else 10000 if split else 6731)
    assert cp.playable
    print("prefix",round(perf_counter()-start,3),flush=True)
    cases=SHIFT_SNOW if shift else SPLIT_SHOT if split else CASES
    for name,c in cases.items():
        start=perf_counter()
        if c:
            if shift:
                early,*setup=c
            else:
                early,setup=None,c
            leave,arrive,tile,face,other,loc,head=setup
            old_frames=[a["frame"] for a in q["actions"] if (a["operator_id"]==S and a["frame"]>=6731) or (a["operator_id"]==L and a["frame"]>=10474)]
            first=[cast(early,S)] if early else []
            if early:
                old_frames.append(5736)
            v=plan(q,drop=old_frames,add=first+[out(leave,S),put(arrive,S,tile,face),put(other,L,loc,head)])
        else:
            v=q
        b=cp.node(v["actions"])
        old=b.hostile.coroutines
        triggers=set()
        def act():
            old()
            f=b.frame
            if not c or f<10660 or b.life<=0:
                return
            for uid in (S,L,W):
                a=b.operators.get(uid)
                if not a or uid in triggers or not ready(a,f):
                    continue
                if uid==S and (f<a.handler.frozen_until or not b.targets(a,a.handler.skill)):
                    continue
                if uid==L and not b.targets(a,a.handler.skill_cells):
                    continue
                if uid==W and not any(not e.cursor.hidden for e in b.live.values()):
                    continue
                triggers.add(uid)
                b.actions[f].append(cast(f,uid))
        b.hostile.coroutines=act
        d=b.run()
        leak=next(((e["target"],round(e["hp"])) for e in d["events"] if e["kind"]=="enemy_escaped"),None)
        late_shots=[(e["frame"],e["source"],e["target"]) for e in d["events"] if e["kind"]=="artillery_mark" and e["frame"]>=10370]
        losses=[(e["frame"],e["operator_id"]) for e in d["events"] if e["kind"]=="operator_defeated" and e["frame"]>=10400]
        remaining={u:round(e["hp"]) for u,e in d["remaining"].items()} if d["kills"]>=57 else {}
        print(name,d["kills"],d["through_frame"],leak,round(perf_counter()-start,3),late_shots,losses,remaining,flush=True)
        if d["kills"]>60 or (d["kills"]==60 and not split) or valid_win(d):
            pending=[a for f,x in b.actions.items() if f>d["through_frame"] for a in x]
            req=plan(v,drop=[a["frame"] for a in v["actions"]],add=same_inputs(d)+pending)
            assert run_caster_stage(tables,req)==d
            (here/f"aphris-snow-split-{name}.json").write_text(json.dumps(dict(request=req,result=d)),encoding="utf8")


if __name__=="__main__":
    from pinned_inputs import warm
    warm()
    run()
