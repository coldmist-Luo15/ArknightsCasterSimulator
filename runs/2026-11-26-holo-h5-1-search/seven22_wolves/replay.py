"""Seven-caster H5-1 route with cruise wolves on F11 and Durin in the final slot."""
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[2]))
from arkengine.opening_scene import PinnedTables
from arkengine.recal_battle import RecalBattle

SNOW, WOLF, MOST, EYJA = "char_1046_sbell2","char_1038_whitw2","char_213_mostma","char_180_amgoat"
MARC, LOGOS, DURIN = "char_4141_marcil","char_4133_logos","char_501_durin"


def place(frame, uid, r, c, face):
    return dict(frame=frame,operator_id=uid,row=r,col=c,direction=face)


def button(frame, uid, kind="skill"):
    return dict(frame=frame,operator_id=uid,kind=kind)


def run(t, name, actions):
    q=json.loads((OUT.parent / "tactical24/wolf24_logos_blast-request.json").read_bytes())
    q["squad"]=[dict(operator_id=u,skill=3,module=m) for u,m in (
        (SNOW,"Y"),(WOLF,"X"),(MOST,"Y"),(EYJA,"X"),(MARC,"Y"),(LOGOS,"D"))]+[dict(operator_id=DURIN)]
    q["recal_rune_ids"]=["global_squadnum_2" if k=="global_pcharnum_3" else k
                         for k in q["recal_rune_ids"] if k!="global_costrecovery_2"]
    q["actions"] = [a for a in q["actions"] if a["frame"]<4450] + actions
    b=RecalBattle(t,q)
    d=b.run()
    assert d["score"]==22 and d["squad_size"]==7
    late=[e for e in d["events"] if e["frame"]>4450 and e["kind"] in
          ("enemy_escaped","operator_defeated","deploy_rejected","skill_rejected","enemy_killed","arts_dodge")]
    print(name,d["through_frame"],d["kills"],[(e["frame"],e["kind"],e.get("operator_id"),e.get("target"),e.get("hp"),e.get("reason")) for e in late][-19:],flush=True)
    for suffix,obj in (("request",q),("result",d)):
        (OUT/(name+"-"+suffix+".json")).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding="utf-8")
    return d


if __name__ == "__main__":
    t=PinnedTables()
    base=[place(4600,MARC,3,8,"LEFT"),button(4855,MARC),button(4943,MOST,"withdraw"),
          place(4610,LOGOS,4,8,"LEFT"),button(5300,LOGOS),button(5500,MARC,"withdraw")]
    run(t,"burst_then_wolves",base+[place(5550,DURIN,3,8,"UP"),button(5950,WOLF),
        place(6020,SNOW,3,8,"LEFT"),button(6270,SNOW),place(7000,EYJA,5,4,"RIGHT"),button(7380,EYJA)])
