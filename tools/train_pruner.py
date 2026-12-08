"""从已结算种子的 JSONL 检查点训练可离线推理的剪枝器。"""
import argparse
import json
from hashlib import sha256
from math import ceil, isfinite
from pathlib import Path

from arkengine.battle_features import FEATURE_NAMES
from .light_model import fit, fit_regression, score
from .eval_seeds import write_json
from .rolling_checkpoints import trajectory
from arkengine.arclight_scene import STAGE


def split_regression(samples, vectors, labels, backend, coverage):
    # The same RNG stream on different axes stays on the same side of the split.
    ids=[(abs(s["battle_random_seed"]),abs(s["map_random_seed"])) for s in samples]
    streams=sorted(set(ids),key=lambda pair:sha256(str(pair).encode("ascii")).digest())
    size=min(len(streams)-1,max(1,ceil(len(streams)*.25)))
    held=set(streams[:size])
    fit_rows=[i for i,k in enumerate(ids) if k not in held]
    model=fit_regression(FEATURE_NAMES,[vectors[i] for i in fit_rows],[labels[i] for i in fit_rows],backend)
    errors={}
    for i,k in enumerate(ids):
        if k in held:
            errors[k]=max(errors.get(k,0.),score(model,vectors[i])-labels[i])
    rank=ceil((size+1)*coverage)
    model["calibration"]=dict(method="split_trajectory_max_residual",coverage=coverage,
        margin=sorted(errors.values())[rank-1] if 1<=rank<=size else None,rank=rank,
        calibration_streams=size,fit_streams=len(streams)-size,calibration_seed_pairs=sorted(held),
        unit="maximum over checkpoints and axes sharing an RNG stream")
    return model


def train(path, backend="auto", target="auto", *, calibrate=True, coverage=.95):
    if not 0<coverage<1:
        raise ValueError("残差覆盖水平必须在 0 到 1 之间")
    samples = []
    pairs = set()
    complete_seed_ids = True
    with path.open(encoding="utf-8-sig") as stream:
        for line in stream:
            if not line.strip():
                continue
            sample = json.loads(line)
            if sample.get("pruned") or sample.get("outcome") not in ("win", "loss"):
                continue
            if sample["feature_names"] != list(FEATURE_NAMES):
                raise ValueError("检查点的字段顺序与当前版本不一致")
            samples.append(sample)
            if "battle_random_seed" in sample and "map_random_seed" in sample:
                pairs.add((sample["battle_random_seed"], sample["map_random_seed"]))
            else:
                complete_seed_ids = False
    if not samples:
        raise ValueError("没有已结算的训练样本")
    stages={s.get("stage_id") for s in samples if s.get("stage_id")}
    is_arc=STAGE in stages
    revisions={(s.get("engine_revision"),s.get("main_operator")) for s in samples}
    if is_arc and len(revisions)!=1:
        raise ValueError("弧光样本的引擎或主干员特征口径不一致")
    if is_arc and (stages!={STAGE} or any(not s.get("axis_sha256") or s.get("stage_id")!=STAGE or s.get("scope_status")!="observed" for s in samples)):
        raise ValueError("弧光滚动训练只接受同一主图、轴身份明确的已验证局")
    games={trajectory(s):s["outcome"] for s in samples} if complete_seed_ids else {}
    game_wins=sum(v=="win" for v in games.values())
    small=is_arc and (len(games)<100 or game_wins<10)
    if small:
        backend,target="python","remaining-hp"
    fields = {"remaining-hp":"final_remaining_hp_ratio", "leaks":"final_leaks"}
    if target == "auto":
        target = next((name for name, key in fields.items() if all(s.get(key) is not None for s in samples)), "win")
    vectors = [s["features"] for s in samples]
    wins = sum(s["outcome"] == "win" for s in samples)
    if target == "win":
        model = fit(FEATURE_NAMES, vectors, [int(s["outcome"] == "win") for s in samples], backend)
    else:
        if target not in fields:
            raise ValueError("未知剪枝训练目标")
        labels = [s.get(fields[target]) for s in samples]
        if any(type(v) not in (int, float) or not isfinite(v) or v < 0 or (target == "remaining-hp" and v > 1) for v in labels):
            raise ValueError(f"完整回放需要有效的 {fields[target]} 终局标签")
        model = (split_regression(samples,vectors,labels,backend,coverage) if calibrate and complete_seed_ids
                 else fit_regression(FEATURE_NAMES,vectors,labels,backend))
        model.update(target_min=min(labels),target_max=max(labels))
    if is_arc:
        if small and model["backend"]=="constant":
            model.update(backend="python",intercept_only=True,ridge=.01,weights=[0.]*len(FEATURE_NAMES),
                         center=[0.]*len(FEATURE_NAMES),scale=[1.]*len(FEATURE_NAMES))
        model["engine_revision"],model["main_operator"]=revisions.pop()
        model.update(stage_id=STAGE, trajectories=len(games),winning_trajectories=game_wins,shadow_only=small,
                     training_policy="small_sample_python_hp_ridge" if small else "rolling")
    if complete_seed_ids:
        model["training_seed_pairs"] = sorted(pairs)
    return dict(model, task="battle_pruner", target=target, samples=len(samples), winning_samples=wins)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset", "--samples", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--backend", choices=("auto", "python", "numpy", "sklearn", "lightgbm"), default="auto")
    p.add_argument("--target", choices=("auto", "remaining-hp", "leaks", "win"), default="auto",
                   help="默认按可用终局标签优先选有效血量回归、其次漏怪回归；只有胜负标签的旧数据保留分类")
    p.add_argument("--no-calibration", action="store_true", help="回归仅使用点预测，供误剪对照")
    p.add_argument("--coverage",type=float,default=.95,help="按独立种子流取单侧残差分位数")
    args = p.parse_args()
    try:
        model = train(args.dataset, args.backend, args.target, calibrate=not args.no_calibration,coverage=args.coverage)
        write_json(args.output, model)
    except (ValueError, OSError, ImportError, KeyError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
