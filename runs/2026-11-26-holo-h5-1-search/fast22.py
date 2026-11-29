from trial import *
t=PinnedTables()
r=json.loads((OUT/"live24-request.json").read_bytes())
r["recal_rune_ids"]=[{"global_pcharnum_3":"global_squadnum_2","enemy_silenceImmue_a":"enemy_silenceImmue_b",
                       "enemy_speed_b":"enemy_speed_a"}.get(k,k) for k in r["recal_rune_ids"] if k!="global_costrecovery_2"]
for loc,direction in (("C6","UP"),("F7","DOWN"),("E5","RIGHT")):
    acts=[put(361,SN,loc,direction),op(604,SN),put(965,LA,"F11","LEFT"),op(1100,LA),
          put(1550,LO,"F7" if loc!="F7" else "E5","LEFT"),op(2035,LO),put(2300,MO,"E9","LEFT"),
          op(2948,MO),op(3015,SN)]
    run(t,dict(r,actions=acts),"fast22-"+loc)
