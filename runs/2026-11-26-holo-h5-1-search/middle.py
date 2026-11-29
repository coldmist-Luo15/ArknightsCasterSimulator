from trial import *

t=PinnedTables()
r=json.loads((OUT/"trials/retreat24-bottom-request.json").read_bytes())
base=r["actions"][:5]
for pos,dir in (("F11","LEFT"),("E9","LEFT"),("D9","LEFT"),("F7","DOWN")):
    acts=[*base,put(2490,LO,pos,dir),op(2880,LO),op(2994,SN,"withdraw"),
          put(3590,MO,"D9" if pos!="D9" else "E9","LEFT"),op(4250,MO)]
    run(t,dict(r,actions=acts),"logos24-"+pos)
