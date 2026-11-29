from trial import *
t=PinnedTables()
r=json.loads((OUT/"tactical24/wolf24_logos_blast-request.json").read_bytes())
r["recal_rune_ids"]=[("global_squadnum_2" if k=="global_pcharnum_3" else k) for k in r["recal_rune_ids"] if k!="global_costrecovery_2"]
r["squad"]=[c for c in r["squad"] if c.get("operator") not in ("澄闪","谬因")]
NY="char_4146_nymph"
r["squad"].append(dict(operator="妮芙",skill=3,module="X"))
base=r["actions"]
run(t,r,"income-original")
for tag,pos,face in (("left","E5","RIGHT"),("lower","C6","UP"),("main","F7","LEFT"),("west","F5","RIGHT")):
    start=4960 if pos=="C6" else 4390
    acts=[*base,put(start,NY,pos,face),op(start+560,NY),op(5790,MO,"withdraw"),
          put(6960,EY,"E5" if pos!="E5" else "F5","RIGHT"),op(7300,EY)]
    run(t,dict(r,actions=sorted(acts,key=lambda a:a["frame"])),"stable22-"+tag)
