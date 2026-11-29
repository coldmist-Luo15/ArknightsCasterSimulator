"""Convert the sponsor at 74 HP into a device and reserve the 40 DP for deployment."""
from trial import *

t=PinnedTables()
r=json.loads((OUT/"logos22/cross_dark_prior-request.json").read_bytes())
ny="char_4146_nymph"
device="trap_006_antidr"
for tag,press,refund in (("window",5950,False),("cash",5950,True),("pulse",5940,True),("tail",5962,True)):
    acts=[dict(a,frame=press) if a["frame"]==5933 else a for a in r["actions"] if a["frame"]<7500]
    if refund:
        acts.extend([op(6332,LO,"withdraw"),op(6422,ny,"withdraw")])
    acts.append(put(7185,device,"F7","DOWN"))
    result=run(t,dict(r,actions=sorted(acts,key=lambda a:a["frame"])),"pickup-"+tag)
    print(tag,result["remaining"].get("w0-f4-a0-n0"),[e for e in result["events"] if e["kind"]=="token_gained"],flush=True)
