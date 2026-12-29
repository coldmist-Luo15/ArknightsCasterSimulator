"""固定算法后每图只输入 stage_id。所有正式战斗均由本地计算包从 F0 连续执行。"""

import argparse
from pathlib import Path
import sys
from time import perf_counter


def first_leak(b):
    return next((r.get("first_leak") for r in b["runs"] if r.get("first_leak")), None)


def measure(path, version, data):
    from tools.axis_compare import read_report, clean, settled, pending_reason

    base = path / version
    s0 = read_report(base / "step-00/result.json")["batches"]["baseline"]

    def describe(batch):
        sample = batch["runs"][0]
        return dict(
            people=len(batch["request"]["squad"]),
            actions=len(batch["request"]["actions"]),
            passed=sum(clean(r) for r in batch["runs"]),
            pending=sum(not settled(r) for r in batch["runs"]),
            through=sample.get("through_frame"),
            kills=len(sample.get("killed_at", {})),
            first_leak=first_leak(batch),
            rejected=len(sample.get("rejected", ())),
            reason=pending_reason(sample) if not settled(sample) else None,
            hash=batch["request_sha256"],
        )

    result = dict(
        status=data["status"], total=data["unique"], evaluations=data["replays"], initial=describe(s0)
    )
    if "retained" in data:
        origin = data["origins"][data["retained"]["hash"]]
        chosen = read_report(base / f"step-{origin['step']:02d}" / "result.json")["batches"][origin["name"]]
        result["retained"] = describe(chosen)
        result["direct"] = data.get("direct")
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("manifest", type=Path)
    cli.add_argument("out", type=Path)
    cli.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    cli.add_argument("--stages", nargs="+", help="只跑清单中的这些关卡，省略该参数才跑全部")
    cli.add_argument("--resume", action="store_true")
    args = cli.parse_args()
    root = args.root.resolve()
    sys.path.insert(0, str(root))
    from tools.axis_revision import solver_revision
    from tools.axis_solve import solve
    from tools.rolling_checkpoints import engine_revision
    from tools.eval_seeds import read_json, write_json

    plan = read_json(args.manifest)
    if plan["solver"] != solver_revision() or plan["engine"] != engine_revision():
        raise ValueError("求解器或计算包与冻结版不一致")
    if args.stages is not None:
        unknown = sorted(set(args.stages) - set(plan["stages"]))
        if unknown:
            cli.error("关卡不在冻结清单内 " + "、".join(unknown))
        if len(args.stages) != len(set(args.stages)):
            cli.error("同一分组中关卡不能重复")
    known = {x["map_key"] for x in read_json(root / "mechanics/prior_model.json")["cv"]["folds"]}
    args.out.mkdir(parents=True, exist_ok=args.resume)
    out = args.out / "table.json"
    table = read_json(out) if args.resume and out.is_file() else {}
    for i, stage in enumerate(plan["stages"]):
        if args.stages is not None and stage not in args.stages:
            continue
        if stage in table and args.resume:
            continue
        target = args.out / stage
        if target.exists():
            raise FileExistsError(target)
        row = table[stage] = dict(base=plan["start_base"] + i)
        start = perf_counter()
        print(stage, "start", flush=True)
        try:
            run = solve(
                target,
                stage=stage,
                workers=1,
                base=row["base"],
                trials=plan["trials"],
                budget=plan["budget"],
                rounds=plan["rounds"],
            )
            d = read_json(target / "draft.json")
            row.update(
                code=d["stage"]["code"],
                map_key=d["map_key"],
                known_prior_layout=d["map_key"] in known,
                enemies=len(d["tasks"]),
                versions={v: measure(target, v, r) for v, r in run["versions"].items()},
            )
            print(
                stage,
                [
                    (v, r["status"], r["initial"]["kills"], r.get("retained", {}).get("kills"))
                    for v, r in row["versions"].items()
                ],
                flush=True,
            )
        except (ValueError, KeyError, IndexError, TypeError, OSError) as exc:
            row["error"] = type(exc).__name__ + " " + str(exc)
            print(stage, row["error"], flush=True)
        row["elapsed"] = round(perf_counter() - start, 3)
        write_json(out, table)
    print(len(table), "stages", sum("error" in r for r in table.values()), "errors", flush=True)


if __name__ == "__main__":
    main()
