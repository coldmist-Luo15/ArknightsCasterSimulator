import json
import sys
from pathlib import Path
from pinned_inputs import warm
warm()
from observed_timeline import RecalBattle,tables
q=json.loads(Path(sys.argv[1]).read_bytes())["request"]
b=RecalBattle(tables,q)
orig=b.hostile.coroutines
late = len(sys.argv)>2
def report():
 orig()
 lo,hi,step = (9500,11200,100) if late else (1900,3850,100)
 watch = {"w0-f11-a6-n0","w0-f11-a7-n0","w0-f11-a9-n0","w0-f12-a0-n0","w0-f12-a1-n0","w0-f13-a1-n0","w0-f13-a4-n0"} if late else {"w0-f3-a0-n0","w0-f3-a1-n0","w0-f0-a9-n0"}
 if lo<=b.frame<=hi and b.frame%step==0:
  targets=[(e.id,round(e.row,2),round(e.col,2),round(e.hp/2**32)) for e in b.live.values() if e.id in watch and not e.cursor.hidden]
  print(b.frame,b.dp,targets)
b.hostile.coroutines=report
b.run()
