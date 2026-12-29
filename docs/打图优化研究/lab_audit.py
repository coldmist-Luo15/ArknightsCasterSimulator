"""离线核对 arknights-agent-lab 涤墨公开计划与日志，只读取四份文本。"""
import argparse
import csv
import hashlib
import io
import json
from collections import Counter
from pathlib import Path


def audit(root):
    digests = {}

    def read(name):
        raw = (root / name).read_bytes().replace(b"\r\n", b"\n")
        digests[name] = hashlib.sha256(raw).hexdigest()
        if name.endswith(".tsv"):
            return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig")), delimiter="\t"))
        return json.loads(raw)["steps"]

    attempts = read("results/attempts.tsv")
    old, new = read("results/plan900.json"), read("results/plan920.json")
    times = read("own60011_timeline.tsv")
    if len({a["run"] for a in attempts}) != len(attempts):
        raise ValueError("场次重复，须先区分中断和重开")
    a, b = ({x["id"]: x for x in plan} for plan in (old, new))
    if len(a) != len(old) or len(b) != len(new):
        raise ValueError("步骤编号重复")
    if list(b) != [r["step"] for r in times] or {r["part"] for r in times} != {"own60011"}:
        raise ValueError("胜局时刻表和计划不对应")
    return dict(sha256_lf=digests, attempts=len(attempts),
                by_phase=Counter(f"{r['phase']}_{r['score']}" for r in attempts),
                confirmed=[r["run"] for r in attempts if r["confirmed_clear"] == "1"],
                last_logged=dict(Counter(r["last_event"] for r in attempts).most_common(10)),
                steps_900=len(a), steps_920=len(b),
                shared_order=[k for k in a if k in b] == [k for k in b if k in a],
                removed=[k for k in a if k not in b], added=[k for k in b if k not in a],
                changed={k: sorted(f for f in a[k].keys() | b[k].keys()
                                   if f not in a[k] or f not in b[k] or a[k][f] != b[k][f])
                         for k in a if k in b and a[k] != b[k]},
                operations=Counter(x["op"] for x in new),
                missing_game_time=[r["step"] for r in times if not r["game_t"]],
                flagged=[r["step"] for r in times if r["error"]],
                end={k: times[-1][k] for k in ("step", "game_t", "enemies")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="2026-12-11_cc-bokusen-shokaku 目录")
    print(json.dumps(audit(parser.parse_args().root), ensure_ascii=False, indent=2))
