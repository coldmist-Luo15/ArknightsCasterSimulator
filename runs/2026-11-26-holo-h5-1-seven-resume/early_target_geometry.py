import json
import sys
from itertools import product
from collections import defaultdict
from pathlib import Path
from pinned_inputs import warm
warm()
from observed_timeline import RecalBattle,tables,L
from arkengine.attack_range import range_cells
from study import pos

q=json.loads(Path(sys.argv[1]).read_bytes())["request"]
b=RecalBattle(tables,q)
base=b.hostile.coroutines
candidates={}
for tile in ("C6","E5","F5","F7","E9","D9","F11"):
 for face in ("LEFT","RIGHT","UP","DOWN"):
  where={**pos(tile),"direction":face}
  cells=range_cells(b.cards[L]["base_range"],where,b.rows,b.cols)
  candidates[tile,face]=(where,cells)
valid=defaultdict(list)
def report():
 base()
 f=b.frame
 if f%25 or not 2300<=f<=3290:
  return
 for (tile,face),(where,area) in candidates.items():
  targets=b.targets(None,area)
  t=[e.id for e in targets]
  if t and t[0]=="w0-f3-a0-n0":
    valid[tile,face].append(f)
b.hostile.coroutines=report
b.run()
for k,fs in sorted(valid.items(),key=lambda r:-len(r[1])):
 print(k,min(fs),max(fs),len(fs),fs)
