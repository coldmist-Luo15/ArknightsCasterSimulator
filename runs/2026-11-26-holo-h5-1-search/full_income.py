from trial import *
t=PinnedTables()
r=json.loads((OUT/"tactical24/wolf24_logos_blast-request.json").read_bytes())
r["recal_rune_ids"]=[("global_squadnum_2" if k=="global_pcharnum_3" else k) for k in r["recal_rune_ids"] if k!="global_costrecovery_2"]
r["squad"]=[c for c in r["squad"] if c.get("operator") not in ("澄闪","谬因")]
NY="char_4146_nymph"
r["squad"].append(dict(operator="妮芙",skill=3,module="X"))
base=[a for a in r["actions"] if a["operator_id"]!=EY and a["frame"]<6460]
for tag,pos,face in (("left","E5","RIGHT"),("bottom","C6","UP"),("right","E9","LEFT"),("top","F5","RIGHT")):
    acts=[*base,put(940,EY,pos,face),op(1398,EY),op(1910,EY,"withdraw"),
          put(4390,NY,"F7","LEFT"),op(4860,NY),put(5720,SN,"E9","LEFT"),op(5970,SN),
          put(5660,EY,"F5","RIGHT"),op(6060,EY)]
    run(t,dict(r,actions=sorted(acts,key=lambda a:a["frame"])),"income22-"+tag)
