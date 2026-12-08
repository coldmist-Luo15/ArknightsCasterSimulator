"""逐种子校验正式 CLI、F0 串行、快照串行和并行回放的完整结果。"""
import argparse
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from arkengine.opening_scene import ordinary_fragment_anchor
from .eval_seeds import evaluate, fingerprint, read_json, seed_pool, write_json
from .seed_simulation import Settings, tables_for


ROOT = Path(__file__).resolve().parents[1]


def check(request, pairs, workers, reference=(), *, timing_repeats=1):
    base = evaluate(request, pairs, settings=Settings(prefix=False, digest=True), workers=1)
    if any(r.get("through_frame") is None for r in base["runs"]):
        return dict(status="unavailable", reasons=sorted({r.get("reason", "未进入关卡时钟") for r in base["runs"]}))
    serial = evaluate(request, pairs, settings=Settings(digest=True), workers=1)
    parallel = evaluate(request, pairs, settings=Settings(digest=True), workers=workers)
    expected = {(r["battle"], r["map"]): r["sha256"] for r in reference}
    if expected and set(pairs) != set(expected):
        raise ValueError("本次种子对与归档不符")
    rows = []
    with TemporaryDirectory() as tmp:
        inp, out = Path(tmp)/"request.json", Path(tmp)/"replay.json"
        for (b,m), a, s, p in zip(pairs, base["runs"], serial["runs"], parallel["runs"], strict=True):
            write_json(inp, dict(request, battle_random_seed=b, map_random_seed=m))
            subprocess.run([sys.executable, "-S", "-m", "tools.run_caster_model", "--request", str(inp),
                            "--output", str(out)], cwd=ROOT, check=True, capture_output=True)
            direct = fingerprint(read_json(out))
            digests = [direct, a["replay_sha256"], s["replay_sha256"], p["replay_sha256"]]
            if (b,m) in expected:
                digests.append(expected[b,m])
            if len(set(digests)) != 1:
                raise ValueError(f"完整回放不一致 {request['stage_id']} {(b,m)} {digests}")
            rows.append(dict(battle=b, map=m, sha256=direct, through=a["through_frame"], outcome=a["outcome"],
                             first_rng_frame=a["first_rng_frame"], shared_through=p["snapshot_frames"],
                             frame_hooks=a["frame_hooks"]))
    trials = [dict(f0=base["elapsed_sec"], parallel=parallel["elapsed_sec"])]
    hashes = [r["sha256"] for r in rows]
    for trial in range(1, timing_repeats):
        timings = {}
        modes = ("parallel", "f0") if trial % 2 else ("f0", "parallel")
        for mode in modes:
            prefix = mode == "parallel"
            result = evaluate(request, pairs, settings=Settings(prefix=prefix, digest=True),
                              workers=workers if prefix else 1)
            if [r["replay_sha256"] for r in result["runs"]] != hashes:
                raise ValueError(f"计时复跑的完整回放不一致 {request['stage_id']} {mode}")
            timings[mode] = result["elapsed_sec"]
        trials.append(timings)
    seconds = dict(f0=median(t["f0"] for t in trials), prefix_serial=serial["elapsed_sec"],
                   parallel=median(t["parallel"] for t in trials))
    return dict(status="matched", seeds=len(rows), archived_matches=len(expected), runs=rows,
                seconds=seconds, workers=workers, speedup=seconds["f0"]/seconds["parallel"], timing_trials=trials)


def inventory(*, examples=True):
    files = {}
    for path in sorted((ROOT/"examples").glob("*.json")):
        q = read_json(path)
        if isinstance(q, dict) and q.get("scene_model") == "caster_combat" and {"stage_id","squad","actions"} <= q.keys():
            files.setdefault(q["stage_id"], path)
    with ZipFile(ROOT/"mechanics/stages-V079.zip") as archive:
        stages = json.loads(archive.read("excel/stage_table.json"))["stages"]
        levels = {s["levelId"].lower():key for key,s in stages.items() if s.get("levelId") and "#" not in key}
        for name in archive.namelist():
            if not name.startswith("levels/") or not Path(name).stem.startswith("level_"):
                continue
            stem = Path(name).stem
            stage = levels.get(name[7:-5], stem if "recalrune" in name else stem.removeprefix("level_"))
            if examples and stage in files:
                yield stage, read_json(files[stage]), files[stage].relative_to(ROOT).as_posix()
                continue
            grid = json.loads(archive.read(name))["mapData"]
            sites = [(r,c) for r,row in enumerate(reversed(grid["map"])) for c,t in enumerate(row)
                     if grid["tiles"][t]["buildableType"] in ("RANGED","ALL")]
            q = read_json(ROOT/"examples/0-4-iris-haze-s2.json")
            deploy = q["actions"][0]
            q.update(stage_id=stage, squad=q["squad"][:1], actions=[])
            if sites:
                r,c = sites[len(sites)//2]
                tile = grid["tiles"][grid["map"][-1-r][c]]
                if tile["effects"] or tile["blackboard"] or tile["playerSideMask"] != "ALL":
                    sites = [(rr,cc) for rr,cc in sites
                             if (t := grid["tiles"][grid["map"][-1-rr][cc]])["playerSideMask"] == "ALL"
                             and not t["effects"] and not t["blackboard"]]
                    if sites:
                        r,c = sites[len(sites)//2]
                q["actions"] = [dict(deploy, row=r, col=c)]
            yield stage, q, "原图普通关卡入口，爱丽丝 S2"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--reference", type=Path)
    source.add_argument("--request", type=Path, help="校验一份正式请求在四种运行方式下的完整回放")
    parser.add_argument("--seed-pair", type=int, nargs=2, action="append", metavar=("BATTLE","MAP"),
                        help="单请求的战斗、地图种子，可重复")
    parser.add_argument("--workers", type=int, default=4, help="单请求并行复验的进程数，默认 4")
    parser.add_argument("--inventory", action="store_true")
    parser.add_argument("--timing-repeats", type=int, default=1,
                        help="原归档基准的 F0 串行和多进程各复测次数，取各自墙钟中位数")
    parser.add_argument("--resume", action="store_true", help="在同一工作版本上续跑已完成的同组对照")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.timing_repeats < 1 or args.workers < 1:
        parser.error("计时次数和进程数至少为 1")
    if args.request:
        if args.inventory or args.resume:
            parser.error("--inventory 和 --resume 用于归档校验")
        q = read_json(args.request)
        pairs = [tuple(p) for p in args.seed_pair] if args.seed_pair else [
            (q.get("battle_random_seed", 0), q.get("map_random_seed", 0))]
        if len(set(pairs)) != len(pairs):
            parser.error("种子对有重复")
        result = check(q, pairs, args.workers, timing_repeats=args.timing_repeats)
        write_json(args.output, dict(result, stage_id=q["stage_id"], request_sha256=fingerprint(q)))
        return
    if args.seed_pair:
        parser.error("--seed-pair 需要 --request")
    old = read_json(args.reference)
    report = read_json(args.output) if args.resume and args.output.is_file() else {}
    checked = set()
    for name, case in old["cases"].items():
        q = read_json(ROOT/case["request"])
        checked.add(q["stage_id"])
        previous = report.get(name, {})
        if previous.get("status") == "matched" and len(previous.get("timing_trials", [])) >= args.timing_repeats:
            continue
        pairs = [(r["battle"],r["map"]) for r in case["runs"]]
        result = check(q, pairs, 4, case["runs"], timing_repeats=args.timing_repeats)
        result.update(request=case["request"], previous_speedup=case["four_worker_speedup"], stage_id=q["stage_id"])
        report[name] = result
        write_json(args.output, report)
    if args.inventory:
        h5 = old["cases"].get("H5-1")
        if h5:
            q = read_json(ROOT/h5["request"])
            map_seed = q.get("map_random_seed", 0)
            pairs = [(b, m) for m in (map_seed, map_seed ^ 1) for b in (q["battle_random_seed"], 0, 1)]
            label = "H5-1 两个地图种子"
            if report.get(label, {}).get("status") != "matched":
                report[label] = dict(check(q, pairs, 4), stage_id=q["stage_id"], request=h5["request"])
                write_json(args.output, report)
        for stage, q, source in inventory():
            if stage in checked or report.get(stage, {}).get("status") == "matched":
                continue
            q.pop("end_frame", None)
            result = check(q, seed_pool(q, 5, 53), 4)
            report[stage] = dict(result, request=source, stage_id=stage)
            write_json(args.output, report)
        for stage, q, source in inventory(examples=False):
            first = report.get(stage, {}).get("runs", [])
            key = stage+" native"
            if not first or report.get(key, {}).get("status") == "matched":
                continue
            if first[0]["frame_hooks"] and first[0]["outcome"] in ("win", "loss"):
                continue
            report[key] = dict(check(q, seed_pool(q, 5, 53), 4), stage_id=stage, request=source)
            write_json(args.output, report)
        for stage, label in (("main_01-09","1-9 V080"), ("main_04-02","4-2 V080")):
            q = read_json(ROOT/"examples/1-9-morphs-s3.json")
            q["stage_id"] = stage
            q["clock"]["fragment_start_frame"] = ordinary_fragment_anchor(tables_for(q), stage)
            if stage == "main_04-02":
                q["actions"][0].update(row=2, col=1)
            previous = report.get(label, {})
            if previous.get("status") == "matched" and previous.get("request_sha256") == fingerprint(q):
                continue
            report[label] = dict(check(q, seed_pool(q, 5, 53), 4), stage_id=stage,
                                 request="莫菲丝 S3，使用对应原图首波时钟", request_sha256=fingerprint(q))
            write_json(args.output, report)


if __name__ == "__main__":
    main()
