"""在固定打法和同源种子上精修整数操作帧，并用独立种子比较原轴和候选轴。"""
import argparse
from hashlib import sha256
from importlib.util import find_spec
import json
from math import log1p
from pathlib import Path
from random import Random
from statistics import fmean

from .eval_seeds import DEFAULT_WORKERS, evaluate, read_json, seed_pool, stream_key, write_json
from .seed_simulation import Settings


def at_ready(record):
    return record["status"] == "accepted" and record["frame"] in (record.get("sp_ready_since"), record.get("deployable_since"))


def receipts(report, i):
    return [r["input_records"][i] for r in report["runs"] if "input_records" in r and
            r["input_records"][i]["status"] != "not_reached"]


def valid(report):
    return (bool(report["runs"]) and not report.get("early_stopped") and not report.get("pruned_count") and
            len(report["runs"]) == report.get("total_target_seeds", len(report["runs"])) and
            all(row["outcome"] in ("win", "loss") and "input_records" in row for row in report["runs"]) and
            not report["combat_unresolved_detected"] and not report["support_only_operators"] and
            not report["unsettled_count"] and all(r["status"] in ("accepted", "not_reached")
            for row in report["runs"] for r in row.get("input_records", ())))


def pauses(actions, frames):
    placements, groups, group = {}, [], []
    for i, (a, f) in enumerate(zip(actions, frames)):
        uid = a.get("instance_id", a["operator_id"])
        if "row" in a and "col" in a:
            placements[uid] = (a["row"], a["col"])
        tile = placements.get(uid)
        if group and f-group[-1]["frame"] >= 15:
            groups.append(group)
            group = []
        group.append(dict(index=i, frame=f, operator_id=a["operator_id"], kind=a.get("kind", "deploy"), tile=tile))
    groups.append(group)
    return [g for g in groups if len({tuple(e["tile"]) for e in g if e["tile"] is not None}) > 1]


def rank(report, target, comfort=0.):
    failures = report["failure_summary"]
    rate = report["pass_rate"]
    # A measured extra win has priority even when the two axes leak very different enemies.
    smooth = 1000*rate-10*(failures["mean_leaks_on_fail"] or 0)-5*(failures["mean_key_enemy_rem_hp_ratio"] or 0)
    return (valid(report), rate >= target, rate, smooth+comfort)


def paired_changes(left, right):
    """同池实际胜败翻转。待核和异常无胜负标签，不把它们当作被另一轴救回的失败局。"""
    def index(rows):
        keyed = {(r["battle_random_seed"], r["map_random_seed"]): r["outcome"] for r in rows}
        if len({stream_key(k) for k in keyed}) != len(rows):
            raise ValueError("动作对照的种子对重复")
        return keyed
    a, b = index(left["runs"]), index(right["runs"])
    if not a or a.keys() != b.keys():
        raise ValueError("动作对照需要完整同池")
    results = {("win", "win"): "both_win", ("loss", "win"): "rescued",
               ("win", "loss"): "harmed", ("loss", "loss"): "both_loss"}
    counts = dict.fromkeys([*results.values(), "unverified"], 0)
    for k, outcome in a.items():
        counts[results.get((outcome, b[k]), "unverified")] += 1
    return counts


def sensitivity(cells, center, i):
    """以精确帧为基准，偏一帧的损失与收益分列。没有实测的误触分布时不代入概率。"""
    return [dict(offset=f-center, frame=f, reached=len(receipts(col, i)),
                 rejected=sum(r["status"] != "accepted" for r in receipts(col, i)),
                 **paired_changes(cells[center], col)) for f, col in sorted(cells.items())]


def local_stats(cells, center, i):
    """A window is contiguous, and keeps every paired winning seed and confirmed input."""
    base = cells[center]
    def indexed(col):
        return {(r["battle_random_seed"], r["map_random_seed"]): r for r in col["runs"]}
    by_frame = {f: indexed(col) for f, col in cells.items()}
    if any(len(rows) != len(cells[f]["runs"]) or rows.keys() != by_frame[center].keys()
           for f, rows in by_frame.items()):
        raise ValueError("容错区间须按同一批完整双种子比较")
    wins = {k for k, r in by_frame[center].items() if r["outcome"] == "win"}
    reached = receipts(base, i)
    def accepted(f):
        col = cells[f]
        rec = receipts(col, i)
        return bool(rec) and valid(col) and all(r["status"] == "accepted" for r in rec)
    def survives(f):
        return accepted(f) and bool(wins) and all(by_frame[f][k]["outcome"] == "win" and
            by_frame[f][k]["input_records"][i]["status"] == "accepted" for k in wins)
    def interval(test):
        if not test(center):
            return None
        lo = hi = center
        while lo-1 in cells and test(lo-1):
            lo -= 1
        while hi+1 in cells and test(hi+1):
            hi += 1
        return [lo, hi]
    before_rng = all(r["frame_hooks"] and (r["first_rng_frame"] is None or center < r["first_rng_frame"])
                     for r in base["runs"])
    consistent = len(cells) >= 2 and len(base["runs"]) >= 2 and all(len({
        (r["outcome"], len(r["leaks"]), r["key_enemy_hp_ratio"], r["input_records"][i]["status"])
        for r in col["runs"] if "input_records" in r}) == 1 for col in cells.values())
    node_type = "deterministic" if before_rng or (consistent and reached) else "rng_sensitive"
    return dict(node_type=node_type, window=interval(survives), feasible_window=interval(accepted),
                paired_wins=len(wins), reached_seeds=len(reached), checked_frames=sorted(cells))


def comfort(stats, center, minimum):
    window = stats["window"]
    if not window:
        return 0.
    width = window[1]-window[0]+1
    if stats["node_type"] == "deterministic":
        return -.25*max(0, minimum-width)
    return .2*log1p(width) + .05*min(center-window[0], window[1]-center)


def compact(report):
    return {k: v for k, v in report.items() if k != "runs"}


def optimize(q, *, indices=None, shift=3, budget=20, seeds_eval=20, seeds_final=100, target=.10,
             min_window=2, workers=DEFAULT_WORKERS, base_seed=0, key_enemies=(), double_random=False):
    if min(budget, seeds_eval, seeds_final, min_window, workers) < 1 or shift < 0 or not 0 <= target <= 1:
        raise ValueError("检查预算、样本数、帧边界及目标通过率")
    actions = q["actions"]
    if any("when" in a for a in actions):
        raise ValueError("条件轴的原定帧不等于实按帧，请用 tools.axis_experiment 比较触发条件和观察延迟")
    if q.get("end_frame") is not None:
        raise ValueError("整局精修需要移除 end_frame")
    base = tuple(a["frame"] for a in actions)
    if not base or any(type(f) is not int or f < 0 for f in base) or tuple(sorted(base)) != base:
        raise ValueError("精修需要按时间排列的非负整数帧操作，同帧沿用输入顺序")
    pool = seed_pool(q, seeds_eval, base_seed, double_random=double_random)
    final = seed_pool(q, seeds_final, base_seed+1, exclude=pool, double_random=double_random)
    settings = Settings(inputs=True, key_enemies=tuple(key_enemies))
    cache = {}
    def request(frames):
        return dict(q, actions=[dict(a, frame=f) for a, f in zip(actions, frames, strict=True)])
    def measure(frames, *, full=False):
        key = (frames, full)
        if key not in cache:
            previous = cache.get((frames, False)) or cache.get((frames, True))
            cache[key] = previous if previous and not previous["early_stopped"] else evaluate(request(frames), pool,
                settings=settings, workers=workers, early_stop=not full, target=target)
        return cache[key]
    baseline = measure(base, full=True)
    if baseline["combat_unresolved_detected"] or baseline["support_only_operators"] or baseline["unsettled_count"]:
        raise ValueError("基准回放缺少已结算的整队结果，请检查 eval_seeds 的机制与结算记录")
    anchors = [i for i in range(len(base)) if (seen := receipts(baseline, i)) and all(map(at_ready, seen))]
    tune = tuple(i for i in range(len(base)) if i not in anchors) if indices is None else tuple(indices)
    if len(set(tune)) != len(tune) or any(not 0 <= i < len(base) for i in tune):
        raise ValueError("--tune-indices 使用从 0 开始且不重复的动作索引")
    def quality(frames, report, bonus=0.):
        signals = [r for i in tune for r in receipts(report, i)]
        cues = fmean(float(at_ready(r) or r.get("integer_cost", False)) for r in signals) if signals else 0.
        return rank(report, target, bonus+.2*cues-.08*sum(len(g)-1 for g in pauses(actions, frames)))
    def bounded(frames):
        return all(f >= 0 and abs(f-old) <= shift for f, old in zip(frames, base)) and tuple(sorted(frames)) == frames
    best, best_key = base, quality(base, baseline)
    visited = {base}
    rng = Random(base_seed)
    algorithm = "python_mu_lambda"
    if tune and shift and budget > 1:
        mean = [0.] * len(tune)
        sigma = max(1., shift/2)
        population = min(24, max(4, 4+2*len(tune)))
        es = None
        if find_spec("cma") and find_spec("numpy") and len(tune) > 1:
            import cma
            es = cma.CMAEvolutionStrategy(mean, sigma, dict(seed=1+base_seed%(2**31-2), popsize=population,
                                                            verbose=-9, verb_log=0))
            algorithm = "cma_es"
        stagnant = 0
        while len(visited) < budget and stagnant < 4:
            batch = es.ask() if es else [[rng.gauss(m, sigma) for m in mean] for _ in range(population)]
            ranked = []
            old, before_count = best_key, len(visited)
            for j, vector in enumerate(batch):
                frames = list(base)
                for i, value in zip(tune, vector):
                    frames[i] += max(-shift, min(shift, round(float(value))))
                frames = tuple(frames)
                key = (False, False, -1., -1e12)
                if bounded(frames) and (frames in visited or len(visited) < budget):
                    visited.add(frames)
                    report = measure(frames)
                    key = quality(frames, report)
                    if not report["early_stopped"] and key > best_key:
                        best, best_key = frames, key
                ranked.append((key, j))
            ranked.sort(reverse=True)
            if es:
                order = {j: place for place, (_, j) in enumerate(ranked)}
                es.tell(batch, [order[j] for j in range(len(batch))])
            else:
                elite = [batch[j] for _, j in ranked[:max(1, len(batch)//3)]]
                mean = [fmean(col) for col in zip(*elite)]
                sigma = max(.65, min(float(shift), sigma*(1.25 if best_key > old else .85)))
            stagnant = stagnant+1 if len(visited) == before_count else 0

    def sweep(frames, i):
        cells = {}
        for f in range(max(0, base[i]-shift), base[i]+shift+1):
            trial = (*frames[:i], f, *frames[i+1:])
            if bounded(trial):
                cells[f] = measure(trial, full=True)
        return cells
    for i in tune:
        cells = sweep(best, i)
        def local_key(f):
            variant = (*best[:i], f, *best[i+1:])
            stats = local_stats(cells, f, i)
            return (quality(variant, cells[f], comfort(stats, f, min_window)), -abs(f-best[i]))
        selected = max(cells, key=local_key)
        best = (*best[:i], selected, *best[i+1:])
    if not valid(measure(best, full=True)):
        raise ValueError("已测范围内没有所有已执行动作均有成功回执的候选轴")
    nodes = []
    for i, frame in enumerate(best):
        cells = sweep(best, i)
        stats = local_stats(cells, frame, i)
        stats["sensitivity"] = sensitivity(cells, frame, i)
        window = stats["window"]
        nodes.append(dict(index=i, frame=frame, tuned=i in tune, ready_anchor=i in anchors,
                          precise_pause=bool(window and stats["node_type"] == "deterministic" and window[1]-window[0]<2),
                          **stats))
    # Freeze the request before the holdout. Both axes always finish the same independent pairs.
    confirmation = Settings(prefix=False, inputs=True, key_enemies=tuple(key_enemies))
    before = evaluate(q, final, settings=confirmation, workers=workers, target=target)
    after = before if base == best else evaluate(request(best), final, settings=confirmation, workers=workers, target=target)
    best_request = request(best)
    encoded = json.dumps(best_request, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    report = dict(algorithm=algorithm, request_sha256=sha256(encoded).hexdigest(), search_seed_pairs=pool, final_seed_pairs=final,
                  sampling="double_random" if double_random else "fixed_map", final_paired=paired_changes(before, after),
                  search_budget=budget, search_candidates=len(visited), evaluated_axes=len({frames for frames, _ in cache}),
                  tune_indices=tune, ready_anchors=anchors, target_pass_rate=target, deterministic_min_window=min_window,
                  training_before=compact(baseline), training_after=compact(measure(best, full=True)),
                  nodes=nodes, pause_packs=pauses(actions, best), final_before=before, final_after=after,
                  final_inputs_confirmed=valid(after), target_met=valid(after) and after["pass_rate"] >= target)
    return best_request, report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--request", type=Path, required=True)
    p.add_argument("--output-dir", type=Path, required=True)
    p.add_argument("--tune-indices", help="从 0 开始的原始动作索引，以逗号分隔")
    p.add_argument("--max-shift", type=int, default=3)
    p.add_argument("--budget", type=int, default=20, help="进化搜索候选数，末轮逐手扫描单列")
    p.add_argument("--seeds-eval", type=int, default=20)
    p.add_argument("--seeds-final", type=int, default=100)
    p.add_argument("--base-seed", type=int, default=0)
    p.add_argument("--double-random", action="store_true", help="同时重抽战斗与地图种子。默认保留原地图种子")
    p.add_argument("--target-pass-rate", type=float, default=.10)
    p.add_argument("--deterministic-min-window", type=int, default=2)
    p.add_argument("--workers", type=int, default=DEFAULT_WORKERS)
    p.add_argument("--key-enemy", action="append", default=[])
    a = p.parse_args()
    try:
        indices = tuple(map(int, a.tune_indices.split(","))) if a.tune_indices is not None else None
        q, report = optimize(read_json(a.request), indices=indices, shift=a.max_shift, budget=a.budget,
            seeds_eval=a.seeds_eval, seeds_final=a.seeds_final, target=a.target_pass_rate, min_window=a.deterministic_min_window,
            workers=a.workers, base_seed=a.base_seed, key_enemies=a.key_enemy, double_random=a.double_random)
        write_json(a.output_dir/"best_request.json", q)
        write_json(a.output_dir/"optimization_report.json", report)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
