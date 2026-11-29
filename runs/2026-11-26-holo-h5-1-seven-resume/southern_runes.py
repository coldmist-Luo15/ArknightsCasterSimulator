from pinned_inputs import warm
warm()
from observed_timeline import load, ROUTE, tables, RecalBattle
from study import plan
from itertools import accumulate
q=load(ROUTE)
for label,changes in (("base",{}),("onegun",{"emppnt_level_up_2":"global_costrecovery_2"}),("quickreturn",{"char_respawntime_2":"global_costrecovery_2"}),("noextra",{"start_more":"start_more"})):
 if label=="noextra":
    continue
 b=RecalBattle(tables,plan(q,runes=changes))
 print(label, b.scene.level["options"]["initialCost"],b.scene.level["options"]["costIncreaseTime"],len(b.schedule))
 if label=="base":
    for w,wv in enumerate(b.scene.level["waves"]):
        for f,frag in enumerate(wv["fragments"]):
            for i,a in enumerate(frag["actions"]):
                if "emppnt" in a.get("key","") or a.get("hiddenGroup"):
                    print(w,f,i,a.get("key"),a.get("hiddenGroup"),a.get("routeIndex"))
 for f,spawns in b.spawns.items():
    for src in spawns:
        text=str(src)
        if "emppnt" in text:
            print(f,text[:450])
