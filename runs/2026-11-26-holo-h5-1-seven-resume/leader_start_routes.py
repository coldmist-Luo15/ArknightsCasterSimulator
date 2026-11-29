from pinned_inputs import warm
warm()
from observed_timeline import load, ROUTE, tables, RecalBattle
from study import plan
q=load(ROUTE)
q=plan(q,runes={"emppnt_more_2":"lunmag_strong_2"})
b=RecalBattle(tables,q)
for f in b.spawns:
 if f<700:
  for a in b.spawns[f]:
   path=b.scene.level["routes"][a["route_index"]]
   print(a["instance_id"],a["enemy_key"],a["frame"],path["startPosition"],path["endPosition"],[(p["type"],p["position"]) for p in path["checkpoints"]])
