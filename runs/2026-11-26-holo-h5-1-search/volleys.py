from trial import *
t=PinnedTables()
r=json.loads((OUT/"snow22/first-laser-request.json").read_bytes())
MA="char_4141_marcil"
r["squad"].append(dict(operator="玛露西尔",skill=3,module="Y"))
base=[a for a in r["actions"] if a["frame"]<3650 and not (a['operator_id']==LA and a['kind']=='skill')]
# Send the two used burst casters back as soon as their part of the opening ends.
base += [op(1208,EY,"withdraw"),op(2650,LA,"withdraw"),op(2820,SN,"withdraw"),op(3050,LO,"withdraw")]
for tag,location,face,press in [("center","F7","RIGHT",4190),("west","E5","RIGHT",4000),
                               ("lower","D9","LEFT",4350),("east","E9","LEFT",4270)]:
    # Early accumulation is enough to fund the fifth and sixth cards without giving up Aphris.
    acts=base+[put(3650,MA,location,face),op(press,MA),put(3950,MO,"F7" if location!="F7" else "E9","LEFT"),
          op(4620,MO),put(4910,EY,"D9" if location!="D9" else "E9","LEFT"),op(5290,EY)]
    run(t,dict(r,actions=sorted(acts,key=lambda a:a["frame"])),"volley22-"+tag)
