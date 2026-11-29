import json
import sys
from pathlib import Path
for f in sys.argv[1:]:
 d=json.loads(Path(f).read_bytes())["result"]
 print(f,d["kills"],d["remaining"].get("w0-f0-a9-n0"))
 for e in d["events"]:
  if e.get("source")=="w0-f0-a9-n0" and e["kind"] in ("enemy_attack_start","artillery_mark","artillery_hit") or e["kind"]=="operator_defeated":
    print(e)
