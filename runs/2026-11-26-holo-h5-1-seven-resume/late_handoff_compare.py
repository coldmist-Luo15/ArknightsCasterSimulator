import json
from collections import defaultdict
from pathlib import Path

def rows(path):
    return [json.loads(line) for line in Path(path).read_bytes().splitlines() if line.endswith(b"}")]

def compare(path):
    buckets = defaultdict(dict)
    for record in rows(path):
        buckets[record["i"]][record["battle"], record["map"]] = record
    for name, group in buckets.items():
        print(name,len(group),sum(x["win"] for x in group.values()),max(x["k"] for x in group.values()),[(n,sum(x["k"]>=n for x in group.values())) for n in (45,50,55)])
    if "fixed" in buckets:
        for name, group in buckets.items():
            if name == "fixed":
                continue
            matched = group.keys() & buckets["fixed"].keys()
            deltas = [group[key]["k"]-buckets["fixed"][key]["k"] for key in matched]
            print("paired",name,len(matched),sum(k>0 for k in deltas),sum(k==0 for k in deltas),sum(k<0 for k in deltas))

if __name__=="__main__":
    import sys
    for path in sys.argv[1:]:
        compare(path)
