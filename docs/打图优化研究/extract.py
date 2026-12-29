"""从历史开发记录抽取紧凑的候选×配对局矩阵，不运行战斗。"""

import gzip
import json
from pathlib import Path

here = Path(__file__).resolve().parent
runs = here.parents[1] / "runs"
h = runs / "2026-12-17-arclight-815h"
g = runs / "2026-12-15-arclight-815g"


def read(p):
    with (gzip.open if p.suffix == ".gz" else open)(p, "rb") as f:
        return json.load(f)


def extract():
    result = {}
    for p in sorted((h / "segments").glob("H[0-9][0-9].json.gz")):
        d = read(p)
        cfg = d["config"]
        assert d["engine"] == cfg["engine"] and cfg["source"] == "R06"
        names = list(cfg["plans"])
        rows = {}
        for key, row in d["rows"].items():
            if not key.split(".")[0].isdigit():
                continue
            assert set(row) == set(names)
            cells = []
            for name in names:
                x = row[name]
                win = (
                    x["stop"] == "stage_victory_projected"
                    and not x["issue"]
                    and x["life"] > 0
                    and x["scope"] == "observed"
                    and x["leak"][0] == "W"
                )
                cells.append([int(win), x["f"], int(bool(x["issue"])), x["stop"], x["scope"]])
            rows[key] = cells
        result[cfg["code"]] = {
            "names": names,
            "rows": rows,
            "start": cfg["frame"],
            "end": cfg["end"],
            "source": cfg["source"],
            "n": len(rows),
            "elapsed": d["elapsed"],
        }
    return result


if __name__ == "__main__":
    data = extract()
    raw = json.dumps(data, ensure_ascii=False).encode("utf8")
    (here / "matrix.json.gz").write_bytes(gzip.compress(raw, mtime=0))
    print(len(data), sum(len(x["rows"]) for x in data.values()))
