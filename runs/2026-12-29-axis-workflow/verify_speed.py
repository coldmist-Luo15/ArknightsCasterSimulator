"""重放本轮程序基准。计时比对限同机。输入使用已存的局部回归和一份九轴开发对照。"""
import argparse
import json
import sys
from hashlib import sha256
from pathlib import Path
from statistics import median
from time import perf_counter
from unittest.mock import patch

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]))
from arkengine.caster_prefabs import _json_values  # noqa: E402
from tools import test_compare_kill_counter as case  # noqa: E402
from tools.axis_experiment import load_study, run_study, select_pairs  # noqa: E402
from tools.eval_seeds import fingerprint  # noqa: E402
from tools.rolling_checkpoints import engine_revision  # noqa: E402


def trajectories():
    old = json.loads((here/"motion-reference.json").read_bytes())
    expected = {r["end"]:r["digest"] for r in old["before"]["records"]}
    records = []
    run = case.run_opening

    def measured(q):
        start = perf_counter()
        data = run(q)
        elapsed = perf_counter()-start
        raw = json.dumps(_json_values(data), ensure_ascii=False, sort_keys=True, allow_nan=False,
                         separators=(",",":")).encode()
        record = dict(end=q["end_frame"], seconds=round(elapsed,3), size=len(raw), digest=sha256(raw).hexdigest())
        if record["digest"] != expected[record["end"]]:
            raise ValueError(f"回放有差异，先对照历史基准 {record}")
        records.append(record)
        print(record,flush=True)
        return data

    with patch.object(case, "run_opening", measured):
        case.CounterIntervalTests().test_p146_lin_kills_swordsman_while_projectile_is_in_flight()
        case.CounterIntervalTests().test_no_hit_attachment_when_lin_kills_the_trace_target_in_flight()
    return records


def strategies():
    spec, requests, _ = load_study(here.parent/"2026-12-29-dimo-decisions/handoff.json")
    pairs = select_pairs(spec, requests["baseline"], None, None)
    ignored = {"snapshot_frames","replay_sha256","prefix_checked_before","settled_before_branch","verified_from_f0"}
    timings = []
    for reuse in (False,True,True,False,False,True):
        start = perf_counter()
        study = run_study(spec, requests, pairs, workers=1, reuse=reuse)
        elapsed = perf_counter()-start
        rows = [row for b in study["batches"].values() for row in b["runs"]]
        if len(rows)!=9 or any(r["outcome"]=="error" or r.get("prefix_issue") for r in rows):
            raise ValueError("对照组异常")
        digest = fingerprint([{k:v for k,v in r.items() if k not in ignored} for r in rows])
        n = sum(bool(r.get("snapshot_frames")) for r in rows)
        if n != (8 if reuse else 0):
            raise ValueError("实际分支数与预期不一致")
        timings.append(dict(reuse=reuse, seconds=round(elapsed,3), resumed=n, summary_sha256=digest))
        print(timings[-1],flush=True)
    if len({t["summary_sha256"] for t in timings}) != 1:
        raise ValueError("相同输入的逐局战斗结果不一致")
    return dict(measurements=timings, full=median(t["seconds"] for t in timings if not t["reuse"]),
                reuse=median(t["seconds"] for t in timings if t["reuse"]))


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    a = p.parse_args()
    if a.output.exists():
        p.error("请选择新输出文件")
    data = dict(python=sys.version, engine=engine_revision(), motion=trajectories(), study=strategies())
    a.output.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
