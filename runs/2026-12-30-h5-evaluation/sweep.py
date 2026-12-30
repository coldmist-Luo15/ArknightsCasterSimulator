"""每张内置图逐配置锁单人，先产出战前表，再以同一个开发种子对跑到自然结算。"""

from pathlib import Path
import sys, gzip, json, time
from concurrent.futures import ProcessPoolExecutor
from collections import Counter

HOME = Path(__file__).resolve().parent
ROOT = HOME.parents[1]
sys.path.insert(0, str(ROOT))
from tools.axis_draft import default_pool, draft
from tools.axis_search_log import preflight
from tools.axis_solve import audit_options
from tools.axis_review import ReplayRunner
from tools.axis_experiment import sample_pairs
from tools.axis_compare import clean, settled, read_report
from tools.axis_revision import solver_revision
from tools.eval_seeds import fingerprint
from tools.rolling_checkpoints import engine_revision


def run(data):
    stage, code, seed, pick, path = data
    key = "-".join([code, pick["operator_id"], str(pick["skill"]), str(pick.get("module"))])
    directory = path / key
    directory.mkdir(parents=True, exist_ok=True)
    meta = dict(stage=stage, code=code, loadout=pick)
    d = draft(stage, pool=[pick], required=[pick["operator_id"]], max_operators=1)
    idx = next((i for i, p in enumerate(d["plans"]) if p["strategy"] == "relay"), 0)
    plan = d["plans"][idx]
    (directory / "search_log.md").write_text(
        preflight(d, [f"{i + 1} 号" for i in range(len(d["plans"]))])
        + f"\n本组只回放第 {idx + 1} 号，按整张图连续计算至自然结算。\n",
        encoding="utf-8",
    )
    q = audit_options(plan["request"])
    assert [op["operator_id"] for op in q["squad"]] == [pick["operator_id"]]
    pairs = sample_pairs(q, "random", 1, seed)
    runner = ReplayRunner(q, [], digest=True)
    r = runner.run(1, pairs[0])
    if r["outcome"] == "error":
        return dict(**meta, error=r["reason"], request=q)
    assert r["stop"] in ("stage_defeat", "stage_victory_projected")
    events = runner.report.get("events", [])
    counts = Counter(e["kind"] for e in events)
    return dict(
        **meta,
        request=q,
        hash=fingerprint(q),
        replay=r.get("replay_sha256"),
        pairs=pairs,
        full=clean(r),
        settled=settled(r),
        result=r["outcome"],
        end=r["through_frame"],
        kills=r["kills"] if r["kills"] is not None else len(r["killed_at"]),
        first_leak=r["first_leak"],
        receipts=r["receipt_counts"],
        rejected=r["rejected"],
        unconfirmed=r.get("unconfirmed"),
        signals=r.get("axis_decisions"),
        emitted={
            k: n
            for k, n in counts.items()
            if k
            in (
                "relay_deploy",
                "relay_withdraw",
                "relay_extra_impact",
                "beam_impact",
                "channel_hit",
                "necras_skill_start",
                "servant_spawn",
                "servant_summon_attempt",
                "servant_upgrade",
                "servant_tile_selected",
            )
            or "blast" in k
        },
    )


def run_safe(data):
    try:
        return run(data)
    except Exception as e:
        return dict(stage=data[0], code=data[1], loadout=data[3], error=f"{type(e).__name__} {e}")


def main():
    src = read_report(HOME.parent / "2026-12-29-axis-solver/grids/grid-history.json.gz")
    tag = sys.argv[1]
    if Path(tag).name != tag or not tag.strip() or (HOME / (tag + ".json.gz")).exists():
        raise ValueError("请指定未用过的文件名前缀")
    dst = ROOT / ".arkdata" / "h5-evaluation-1230" / tag
    dst.mkdir(parents=True, exist_ok=False)
    include = sys.argv[3:]
    jobs = [
        (s, v["code"], v["base"], p, dst)
        for s, v in src.items()
        for p in default_pool(s)
        if not include or v["code"] in include or p["operator_id"] in include
    ]
    print("start", len(jobs), flush=True)
    solver = solver_revision()
    engine = engine_revision()
    start = time.monotonic()
    with (
        ProcessPoolExecutor(max_workers=int(sys.argv[2])) as pool,
        (dst / "log.jsonl").open("x", encoding="utf8") as logfile,
    ):
        rows = []
        for n, r in enumerate(pool.map(run_safe, jobs), 1):
            rows.append(r)
            logfile.write(json.dumps(r, ensure_ascii=False) + "\n")
            logfile.flush()
            if n % 20 == 0:
                print(
                    n, sum(bool(e.get("error")) for e in rows), round(time.monotonic() - start, 2), flush=True
                )
    if solver != solver_revision():
        print("WARNING solver changed since launch")
    assert engine == engine_revision()
    with gzip.open(HOME / (tag + ".json.gz"), "xt", encoding="utf8") as stream:
        json.dump(
            dict(engine=engine, solver=solver, same_solver=solver == solver_revision(), cases=rows),
            stream,
            ensure_ascii=False,
        )
    print(Counter((r.get("full"), r.get("settled"), bool(r.get("error"))) for r in rows))


if __name__ == "__main__":
    main()
