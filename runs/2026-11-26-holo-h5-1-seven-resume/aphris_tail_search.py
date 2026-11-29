"""Compare a few late handoffs from the same established F8985 battle state."""
import json
from time import perf_counter

from checkpoint import Checkpoint
from observed_timeline import L,S,W,cast,here,ready,run_caster_stage,same_inputs,tables,valid_win
from study import plan,put,relay


STEM="aphris-lasers-snow-return-arc-1787257439-1190258882"
OPTIONS={
    "current":[],
    "logo-amid-guard":[put(9514,L,"F7","r")],
    "logo-after-south-mark":[put(9588,L,"C6","u")],
    "logo-second-wolf":[put(9755,L,"E9","l")],
    "logo-left-groups":[put(10017,L,"E5","r")],
    "logo-for-snow":[put(10475,L,"E5","r")],
    "logo-side-second":[put(10481,L,"F7","d")],
}

def choices(q,logo_frames):
    for name,inputs in OPTIONS.items():
        yield name,q if name=="current" else plan(q,drop=logo_frames,add=inputs)
    for onset in (9001,9016,9031,9046,9061,9086,9108):
        yield f"two-cover-{onset}",plan(q,drop=logo_frames+[9031,9330,10474],add=[
            cast(onset,W),relay(9256,"ordinary_tip","E7","u"),put(10474,S,"F7","r"),put(10475,L,"E5","r")])


def run():
    source=json.loads((here/f"{STEM}.json").read_bytes())["request"]
    q=source
    t=perf_counter()
    cp=Checkpoint(q,8985)
    assert cp.playable
    print("prefix",round(perf_counter()-t,3),flush=True)
    drawn=[a["frame"] for a in q["actions"] if a["operator_id"]==L and a["frame"]>=8985]
    for name, candidate in choices(q,drawn):
        start=perf_counter()
        b=cp.node(candidate["actions"])
        if name.startswith("two-cover-"):
            old=b.hostile.coroutines
            done=set()
            def check():
                old()
                f=b.frame
                if f<10650 or b.life<=0:
                    return
                for uid in (S,L,W):
                    a=b.operators.get(uid)
                    if not a or uid in done or not ready(a,f):
                        continue
                    if uid==S:
                        if f<a.handler.frozen_until or not b.targets(a,a.handler.skill):
                            continue
                    if uid==L and not b.targets(a,a.handler.skill_cells):
                        continue
                    done.add(uid)
                    b.actions[f].append(cast(f,uid))
            b.hostile.coroutines=check
        d=b.run()
        killed={e["target"]:e["frame"] for e in d["events"] if e["kind"]=="enemy_killed"}
        loss=next(((e["target"],round(e["hp"])) for e in d["events"] if e["kind"]=="enemy_escaped"),None)
        print(name,d["kills"],d["through_frame"],loss,round(perf_counter()-start,3),
              {uid:killed.get(uid) for uid in ("w0-f11-a1-n0","w0-f11-a9-n0","w0-f13-a1-n0","w0-f13-a4-n0")},flush=True)
        if d["kills"]>59 or valid_win(d):
            future=[a for f,row in b.actions.items() if f>d["through_frame"] for a in row]
            replay=plan(candidate,drop=[a["frame"] for a in candidate["actions"]],add=same_inputs(d)+future)
            assert run_caster_stage(tables,replay)==d
            (here/f"aphris-tail-{name}.json").write_text(json.dumps(dict(request=replay,result=d)),encoding="utf8")


if __name__=="__main__":
    from pinned_inputs import warm
    warm()
    run()
