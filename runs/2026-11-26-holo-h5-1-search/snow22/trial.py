"""Replay a named, hand-built seven-caster route using the normal Recal engine."""
import json
import os
import sys
from pathlib import Path

from arkengine.opening_scene import PinnedTables
from arkengine.recal_battle import RecalBattle

DIR=Path(__file__).parent
DEVICE="trap_006_antidr"


def main():
    plan=json.loads((DIR/(sys.argv[1]+".json")).read_bytes())
    q=json.loads((DIR.parent/"request-22.json").read_bytes())
    replacements=plan.get("runes",{"tyokai_fightback_3":"tyokai_immue_3"})
    q["recal_rune_ids"]=[replacements.get(r,r) for r in q["recal_rune_ids"]]
    q["squad"]=[p for p in q["squad"] if p["operator"] in plan["squad"]]
    if "杜林" in plan["squad"]:
        q["squad"].append(dict(operator="杜林"))
    if "玛露西尔" in plan["squad"]:
        q["squad"].append(dict(operator="玛露西尔",skill=3,module="Y"))
    for pick in q["squad"]:
        if pick["operator"]=="谬因":
            pick["skill"]=plan.get("aphris",3)
    q["battle_random_seed"]=plan.get("seed",0)
    q["actions"]=[]
    table=PinnedTables()
    b=RecalBattle(table,q)
    keys={v["name"]:k for k,v in b.cards.items()}
    keys["装置"]=DEVICE
    for f,name,action,*params in plan["axis"]:
        uid=keys[name]
        if action=="d":
            r,c,d=params
            a=dict(kind="deploy",row=r,col=c,direction=d)
        elif action=="s":
            a=dict(kind="skill")
        elif action=="r":
            a=dict(kind="withdraw")
        elif action=="relay":
            r,c,d,index=params
            a=dict(kind="relay_deploy",row=r,col=c,direction=d,relay=index)
        elif action=="rr":
            a=dict(kind="relay_withdraw",relay=params[0])
        a.update(frame=f,operator_id=uid)
        q["actions"].append(a)
        b.actions[f].append(a)
    if len(sys.argv)>2:
        q["end_frame"]=int(sys.argv[2])
    (DIR/"last-request.json").write_text(json.dumps(q,ensure_ascii=False,indent=2),encoding="utf-8")
    samples = []
    normal_move = b.movement
    def track(enemy):
        normal_move(enemy)
        if enemy.id in ("w0-f0-a9-n0","w0-f3-a0-n0","w0-f3-a1-n0","w0-f5-a0-n0","w0-f6-a0-n0",
                         "w0-f7-a1-n0","w0-f7-a2-n0","w0-f8-a0-n0","w0-f9-a0-n0") and b.frame%60==0:
            samples.append([b.frame,enemy.id,round(enemy.row,2),round(enemy.col,2),round(enemy.hp/2**32)])
    if os.environ.get("H5_TRACE"):
        profile_track=track
        def track(enemy):
            profile_track(enemy)
            if b.frame >= 4200 and b.frame % 15 == 0:
                threat=b.hostile.profiles.get(enemy.key)
                samples.append(dict(f=b.frame,id=enemy.id,key=enemy.key,r=enemy.row,c=enemy.col,
                                    h=enemy.hp/2**32,rad=enemy.radius,
                                    hostile=threat and (threat["kind"],threat.get("radius"),threat["limit"])))
    b.movement = track
    result=b.run()
    (DIR/"samples.json").write_text(json.dumps(samples),encoding="utf-8")
    (DIR/"last-result.json").write_text(json.dumps(result,ensure_ascii=False),encoding="utf-8")
    keys={v:k for k,v in keys.items()}
    print(result["stop"],result["through_frame"],result["kills"],result["spawned"],"dp",b.dp)
    for e in b.events:
        kind=e["kind"]
        if kind in ("enemy_escaped","skill_button_rejected","deploy_rejected","operator_defeated","blessing_consumed","skill_button","enemy_killed","token_gained","skill_pressed"):
            print(e["frame"],kind,keys.get(e.get("operator_id"),""),e.get("target",""),e.get("outcome") or e.get("reason") or "",e.get("hp",""))
    print("closest",[(e.id,e.key,(round(e.row,1),round(e.col,1)),round(e.hp/2**32),e.priority()[1]) for e in sorted(b.live.values(),key=lambda e:e.priority()[1])[:9]])

if __name__=="__main__":
    main()
