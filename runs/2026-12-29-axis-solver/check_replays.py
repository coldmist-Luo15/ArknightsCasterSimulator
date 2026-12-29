"""把 eval_seeds 的每局回放与带有输入回执的实验逐条对齐。"""

from collections import Counter
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.axis_compare import clean, pair, read_report
from tools.axis_experiment import BASE, run_study
from tools.eval_seeds import write_json, fingerprint


def check(folder, stage, workers):
    q = read_report(folder / (stage + "-morphs.json"))
    source = read_report(folder / (stage + "-m100.json"))
    seeds = [pair(r) for r in source["runs"]]
    spec = dict(question="按原批跑种子逐局核对手动输入回执", milestones=[], candidates=[])
    out = folder / (stage + "-receipts.json")
    if not out.exists():
        study = run_study(spec, {BASE: q}, seeds, workers=workers, purpose="validation", digest=True)
        write_json(out, study)
    study = read_report(out)
    batch = study["batches"][BASE]
    assert study["purpose"] == "validation" and not study["reuse"] and batch["request_sha256"] == fingerprint(q)
    assert len(batch["runs"]) == len(seeds) == 100
    receipt = Counter()
    for a, b in zip(source["runs"], batch["runs"], strict=True):
        assert pair(a) == pair(b)
        assert a["replay_sha256"] == b["replay_sha256"], (pair(a), a["replay_sha256"], b["replay_sha256"])
        assert a["scope_status"] == "observed" and not a["pruned"] and not a["leaks"]
        assert a["remaining_life"] == b["remaining_life"] and clean(b)
        receipt.update((r["index"], r["status"], r.get("receipt"), r.get("frame")) for r in b["axis_decisions"])
    print(stage, batch["clean_count"], batch["diversity"], receipt, flush=True)


if __name__ == "__main__":
    for stage in ("main_01-07", "main_00-04"):
        check(Path(sys.argv[1]), stage, int(sys.argv[2]))
