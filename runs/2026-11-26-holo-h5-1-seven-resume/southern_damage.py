"""Compare where the southern A1 takes damage in successful and failed timelines."""
import json
import sys
from collections import defaultdict
from pathlib import Path

WING = {"w0-f11-a9-n0", "w0-f11-a10-n0"}
GUNS = {"w0-f9-a1-n0", "w0-f11-a6-n0", "w0-f11-a7-n0"}

def show(file):
    source=json.loads(Path(file).read_bytes())
    d=source["result"]
    stats=defaultdict(float)
    print(file,d["kills"],d["through_frame"],d["remaining_life"], flush=True)
    for e in d["events"]:
        f,k,target=e["frame"],e["kind"],e.get("target")
        if target in WING and e.get("damage"):
            k0=(target,k,e.get("operator_id"),f//150*150)
            stats[k0]+=e["damage"]
        elif 8350<=f<=10280 and (k in {"operator_defeated","deploy","withdraw","enemy_escaped","artillery_mark","volcano_mode","volcano_mode_ended","mostima_key_mode","mostima_key_ended"} or k=="enemy_killed" and target in GUNS | WING):
            print(f,k,e.get("operator_id"),target,e.get("source"),e.get("row"),e.get("col"),e.get("impact_frame"))
    print("wing damage")
    for (u,k,op,f),amount in sorted(stats.items(),key=lambda x:x[0][-1]):
        print(u,k,op,f,round(amount))

if __name__=="__main__":
    for file in sys.argv[1:]:show(file)
