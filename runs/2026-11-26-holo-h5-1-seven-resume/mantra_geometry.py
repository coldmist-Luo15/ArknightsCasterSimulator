import json
from pathlib import Path
from pinned_inputs import warm
warm()
from observed_timeline import RecalBattle,tables,T
q=json.loads(Path("aphris-lasers-south-ammo-reserve-1787257439-1190258882.json").read_bytes())["request"]
q["end_frame"]=8659
b=RecalBattle(tables,q)
old=b.hostile.coroutines
def tick():
 old()
 if b.frame in (7492,8656,8659):
  t=b.operators.get(T)
  print(b.frame,"T",bool(t),"active",t.handler.active if t else None,"wide",t.handler.wide if t else None)
  if t:
   print("members",list(t.handler.members), "target",[(e.id, e.row,e.col) for e in b.targets(t,t.handler.wide)])
b.hostile.coroutines=tick
b.run()
