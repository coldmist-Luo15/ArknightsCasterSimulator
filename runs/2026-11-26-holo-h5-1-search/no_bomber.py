from trial import *

t=PinnedTables()
r=json.loads((OUT/"live24-request.json").read_bytes())
# Use the squad-limit rune and leave the starting-enemy group empty. Still 22 points.
r["recal_rune_ids"]=[{"global_pcharnum_3":"global_squadnum_2","enemy_silenceImmue_a":"enemy_silenceImmue_b"}.get(k,k) for k in r["recal_rune_ids"] if k!="emppnt_more_2"]
for loc,direction in (("F7","DOWN"),("E5","RIGHT"),("C6","UP")):
    for third,spot,face in [(LO,"F7" if loc!="F7" else "F11","LEFT"),(AP,"E9","LEFT")]:
        # The snow arena aims through the opening three lanes, then the ranged card covers the A1 turning corridor.
        acts=[put(721,SN,loc,direction),op(977,SN),put(1921,LA,"F5","RIGHT"),
              op(2110,LA),op(3300,SN),put(3410,third,spot,face),op(3775,third)]
        run(t,dict(r,actions=acts),f"no-bomber22-{loc}-{third[5:9]}")
