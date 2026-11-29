"""Run a small set of timeline hypotheses from a common input and print the first breach."""
import json
from pathlib import Path
import sys
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(OUT.parents[1]))
from arkengine.caster_stage import run_caster_stage
from arkengine.opening_scene import PinnedTables

EY="char_180_amgoat"
SN="char_1046_sbell2"
MO="char_213_mostma"
AP="char_4229_aphris"
LA="char_1038_whitw2"
LO="char_4133_logos"

def put(frame,uid,tile,direction):
    return dict(frame=frame,operator_id=uid,row=ord(tile[0])-65,col=int(tile[1:])-1,direction=direction)
def op(f,uid,kind="skill"):
    return dict(frame=f,operator_id=uid,kind=kind)
def run(t,request,name,full=True):
    dest=OUT/"trials"
    dest.mkdir(exist_ok=True)
    (dest/(name+"-request.json")).write_text(json.dumps(request,ensure_ascii=False,indent=2),encoding="utf8")
    r=run_caster_stage(t,request)
    if full:
        (dest/(name+"-result.json")).write_text(json.dumps(r,ensure_ascii=False),encoding="utf8")
    print(name,r["through_frame"],r["kills"],r["dp"],[(e["frame"],e.get("enemy"),round(e.get("hp",0))) for e in r["events"] if e["kind"]=="enemy_escaped"],
          [(e["frame"],e.get("operator_id"),e.get("reason")) for e in r["events"] if e["kind"]=="operator_defeated" or e["kind"].endswith("_rejected")],flush=True)
    return r

if __name__=="__main__":
    t=PinnedTables()
    r=json.loads((OUT/"live24-request.json").read_bytes())
    for name,pos,direction,press in [("center","E5","RIGHT",1660),("bottom","C6","UP",1680),("cross","F7","DOWN",1740),("near","D9","LEFT",1810)]:
        acts=[*r["actions"][:2],op(1390,EY,"withdraw"),put(1390,SN,pos,direction),op(press,SN),
            put(2750,AP,"F7","DOWN"),op(3020,AP),put(3180,LA,"F5","RIGHT")]
        run(t,dict(r,actions=acts),"retreat24-"+name)
