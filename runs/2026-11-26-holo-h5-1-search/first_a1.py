"""Cover the first A1 before its first shot, or hold the hostile projectile inside Logos S3."""
from trial import *

t=PinnedTables()
r=json.loads((OUT/"trials/sponsor-open-top-request.json").read_bytes())
MC="char_4141_marcil"
NY="char_4146_nymph"
for k,loface,loc,face in (("rift","LEFT","F5","LEFT"),("center","LEFT","C6","UP"),("escort","RIGHT","F5","LEFT")):
    actions=[put(361,SN,"E5","RIGHT"),op(704,SN),put(935,LO,"F7",loface),
             put(1652,MC,loc,face),op(1770,MC),op(1940,LO),op(1950,SN,"withdraw"),
             put(2220,NY,"E5","LEFT"),op(2785,NY),put(2880,LA,"F11","LEFT"),op(3280,LA),
             put(3650,MO,"E9","LEFT"),op(4320,MO),put(4350,EY,"D9","LEFT"),op(4800,EY),
             op(4495,LO),op(5650,LA),put(5650,SN,"E5","UP"),op(5900,SN)]
    run(t,dict(r,actions=sorted(actions,key=lambda a:a["frame"])),"first-a1-"+k)
