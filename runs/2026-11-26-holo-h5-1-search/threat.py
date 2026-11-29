"""Measure the safe deployment windows in an actual replay, using hostile selectors' range and live bodies."""
from collections import defaultdict
from math import hypot
from trial import *
from arkengine.recal_battle import RecalBattle
from arkengine.recal_enemy_attacks import MAGES, ARTILLERY
from arkengine.fixed import ONE

p=Path(sys.argv[1])
q=json.loads(p.read_bytes())
b=RecalBattle(PinnedTables(),q)
old=b.hostile.objects
cells=[(r,c) for r in range(b.rows) for c in range(b.cols) if b.scene.tile(r,c)["buildableType"]=="RANGED"]
intervals=defaultdict(list)
samples={}
def scan():
    old()
    if b.frame<1800:
        return
    enemies=[e for e in b.live.values() if e.prefab in MAGES|{ARTILLERY} and not e.cursor.hidden]
    for r,c in cells:
        active=[e for e in enemies if hypot(e.row-r,e.col-c)<=e.unit["rangeRadius"]["m_value"]+.15]
        key=chr(65+r)+str(c+1)
        if not active:
            if intervals[key] and intervals[key][-1][1]==b.frame-1:
                intervals[key][-1][1]=b.frame
            else:
                intervals[key].append([b.frame,b.frame])
    if not b.frame%150:
        samples[b.frame]={"enemies":[[e.id,e.key[11:],round(e.row,1),round(e.col,1),round(e.hp/ONE)] for e in b.live.values() if not e.cursor.hidden],
                          "dp":b.dp,"ops":[[a.uid,a.row,a.col] for a in b.operators.values()]}
b.hostile.objects=scan
d=b.run()
(p.parent/(p.stem+"-tracks.json")).write_text(json.dumps(samples,ensure_ascii=False),encoding="utf8")
print(d['through_frame'],d['kills'])
for k,w in intervals.items():print(k,[p for p in w if p[1]-p[0]>=100])
