"""从完整输入复跑同一组换约、借开局、把主攻从致命弹道前移开的实验。"""

import argparse
import gzip
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from tools.contract_search import search, contract_revision, rules_for
from tools.contract_replay import qualifies
from tools.axis_compare import read_report, settled
from tools.rolling_checkpoints import engine_revision
from tools.eval_seeds import read_json, fingerprint

INPUTS = HERE / "inputs"


def summarize_run(doc):
    plan = doc["plan"]
    out = {}
    for k, candidate in doc["results"].items():
        [row] = candidate["runs"]
        score = candidate["selected_score"]
        assert row["stop"] in ("stage_victory_projected", "stage_defeat")
        assert row["score"] == score
        assert not row.get("pruned")
        assert row["credited"] == qualifies(row, score, no_deaths=plan["no_deaths"])
        assert row["objectives"]["killed"] + row["objectives"]["extra_killed"] == row["kills"]
        out[k] = dict(
            score=score,
            won=row["credited"],
            settled=settled(row),
            kills=row["kills"],
            hud=row["hud_count"],
            frame=row["through_frame"],
            rejected=len(row["rejected"]),
            deaths=len(row["defeats"]),
            first_leak=row["first_leak"],
            replay=row["replay_sha256"],
        )
    return out


def run(dst, workers):
    dst.mkdir(parents=True, exist_ok=False)
    logs = {}
    engine, rev = engine_revision(), contract_revision()

    def trial(code, q, **kw):
        points = rules_for(q).selection(q)[1]["score"]
        a = search(q, dst / code, workers=workers, **kw)
        assert a["plan"]["score"] == points
        assert a["plan"]["engine_revision"] == engine and a["plan"]["contract_revision"] == rev
        assert a["plan"]["pairs"][0] == (q["battle_random_seed"], q["map_random_seed"])
        logs[code] = a
        print(code, len(a["results"]), a["highest_won_score"], flush=True)
        return a

    for name, q in read_report(INPUTS / "arc-R06.json.gz").items():
        trial(name, q, no_deaths=True)
    arc = trial("A881", read_json(INPUTS / "arc-881.json"), no_deaths=True, exchanges=True, budget=32)
    variant = next(
        e["key"] for e in arc["plan"]["candidates"] if e["added"] == "gx_lyengs_2" and not e["removed"]
    )
    hard = read_json(dst / "A881" / (variant + ".json"))
    linked = trial("link", hard, opening=read_json(INPUTS / "arc-261.json"), no_deaths=True)
    variant = next(e["key"] for e in linked["plan"]["candidates"] if e["count"] == 13 and e["guarded"])
    trial("shift", read_json(dst / "link" / (variant + ".json")), no_deaths=True, rescue=linked, budget=16)
    trial("D22", read_json(INPUTS / "dimo-D22.json"), sidegrades=True)
    with gzip.open(dst / "study.json.gz", "xt", encoding="utf8") as stream:
        json.dump(logs, stream, ensure_ascii=False, separators=(",", ":"))
    return logs


def verify(logs):
    summary = {k: summarize_run(v) for k, v in logs.items()}
    wins = [s["baseline"] for k, s in summary.items() if k.startswith("A")]
    assert len(wins) == 10 and all(w["won"] and w["score"] == 815 for w in wins)
    assert len(summary["A881"]) == 22
    assert all(w["kills"] == 54 and w["hud"] == dict(processed=42, total=42) for w in wins)
    assert all(not w["won"] for rows in summary.values() for w in rows.values() if w["score"] > 815)
    assert summary["D22"]["baseline"]["hud"] == dict(processed=19, total=57)
    assert summary["D22"]["baseline"]["kills"] == 32
    assert summary["shift"]["baseline"]["deaths"] > 0
    assert any(
        x["settled"] and not x["deaths"] and not x["rejected"] and x["kills"] >= 20
        for x in summary["shift"].values()
    )
    assert len({v["plan"]["contract_revision"] for v in logs.values()}) == 1
    print(f"完整对照 {len(summary)} 组，共 {sum(len(v) for v in summary.values())} 局。最高胜局 815 分。")
    return fingerprint(summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="另写新目录，未提供时复核随附的压缩战报")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    docs = run(args.output, args.workers) if args.output else read_report(HERE / "study.json.gz")
    print(verify(docs))
