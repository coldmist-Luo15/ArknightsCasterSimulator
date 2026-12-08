"""在同一批战斗与地图种子上比较两条固定操作轴，保留每对整局结算。"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys


def read_axis(path):
    raw = path.read_bytes()
    request = json.loads(raw)
    if not request.get("stage_id") or not request.get("squad") or "actions" not in request:
        raise ValueError(f"{path} 需要关卡、编队和操作")
    return request, sha256(raw).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--trials", type=int, required=True)
    parser.add_argument("--sample-seed", type=int, required=True)
    parser.add_argument("--workers", type=int, help="并行进程数")
    parser.add_argument("--sample-map-seed", action="store_true", help="每对试验重抽地图种子")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.trials < 1:
        parser.error("--trials 至少为 1")
    if args.workers is not None and args.workers < 1:
        parser.error("--workers 至少为 1")
    if args.output.resolve() in (args.baseline.resolve(), args.candidate.resolve()):
        parser.error("结果路径与输入请求重合")
    if not Path("tools/run_caster_seeds.py").is_file():
        parser.error("请在 ArknightsCasterSimulator 仓库根目录运行")
    sys.path.insert(0, str(Path.cwd()))
    from tools.run_caster_seeds import DEFAULT_WORKERS, evaluate_batch, trial_seeds

    try:
        baseline, base_hash = read_axis(args.baseline)
        candidate, candidate_hash = read_axis(args.candidate)
        if baseline.get("stage_id") != candidate.get("stage_id"):
            raise ValueError("两条请求的 stage_id 需一致")
        if not args.sample_map_seed and baseline.get("map_random_seed") != candidate.get("map_random_seed"):
            raise ValueError("两条请求的 map_random_seed 需一致")
        if sorted(baseline.get("recal_rune_ids", [])) != sorted(candidate.get("recal_rune_ids", [])):
            raise ValueError("两条请求的全息词条需一致")
        fixed_map = None if args.sample_map_seed else baseline.get("map_random_seed")
        seeds = trial_seeds(args.trials, args.sample_seed, fixed_map)
        base, variant = evaluate_batch([baseline, candidate], seeds, workers=args.workers or DEFAULT_WORKERS,
                                       include_scope=True)
        transitions = Counter()
        pairs = []
        for before, after in zip(base.pop("runs"), variant.pop("runs"), strict=True):
            transitions[before["outcome"] + "_to_" + after["outcome"]] += 1
            pairs.append(dict(baseline=before, candidate=after))
        report = dict(stage_id=baseline["stage_id"], sample_seed=args.sample_seed,
                      map_seed_mode="sampled" if fixed_map is None else "fixed",
                      baseline=dict(request=str(args.baseline), sha256=base_hash, **base),
                      candidate=dict(request=str(args.candidate), sha256=candidate_hash, **variant),
                      transitions=transitions, pairs=pairs)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(dict(transitions=transitions, baseline_wins_by_scope=base["wins_by_scope"],
                              candidate_wins_by_scope=variant["wins_by_scope"]), ensure_ascii=False))
    except (KeyError, ValueError, OSError) as exc:
        parser.exit(2, f"整局配对失败：{exc}\n")


if __name__ == "__main__":
    main()
