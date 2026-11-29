"""Give the volcano its charge before the first enemy caster can attack a second operator."""
from trial import *

t=PinnedTables()
r=json.loads((OUT/"trials/sponsor-open-top-request.json").read_bytes())
MC="char_4141_marcil"
NY="char_4146_nymph"
for loc,face in (("F5","LEFT"),("C6","UP"),("F7","LEFT")):
    logos_pos="F7" if loc!="F7" else "F5"
    acts=[put(361,SN,"E5","RIGHT"),op(704,SN),put(935,EY,loc,face),
          put(1505,LO,logos_pos,"LEFT"),op(1945,LO),op(2130,EY),
          op(1850,SN,"withdraw"),put(1960,MC,"E5","LEFT"),op(2055,MC),
          put(2630,NY,"C6" if loc!="C6" else "D9","UP"),op(3205,NY),
          put(3275,LA,"F11","LEFT"),op(3610,LA),put(4010,MO,"E9","LEFT"),op(4660,MO),
          op(4405,LO),op(5120,EY),op(6050,LA),put(5635,SN,"E5","RIGHT"),op(5885,SN)]
    run(t,dict(r,actions=sorted(acts,key=lambda a:a["frame"])),"volcano-first-"+loc)
