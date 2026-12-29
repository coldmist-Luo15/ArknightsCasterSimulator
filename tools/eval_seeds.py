"""按同源种子评估一条整局操作轴，可导出检查点、分阶段早停或在线剪枝。"""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
from statistics import fmean
from tempfile import NamedTemporaryFile
from time import perf_counter

from arkengine.battle_features import FEATURE_NAMES
from arkengine.arclight_scene import STAGE as ARCLIGHT
from .rolling_checkpoints import append_settled, engine_revision
from .run_caster_seeds import DEFAULT_WORKERS, trial_seeds, wilson_95
from .seed_simulation import Settings, prune_rule, run_seed, tables_for


def read_json(path):
    return json.loads(Path(path).read_bytes())


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2)+"\n"
    temporary = None
    try:
        with NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(payload)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def stream_key(pair):
    """BattleRandom 用种子的绝对值初始化。报告保留原符号，去重和排除按实际流。"""
    if (not isinstance(pair, (list, tuple)) or len(pair) != 2 or
            any(type(n) is not int or not -(1 << 31) <= n < 1 << 31 for n in pair)):
        raise ValueError("种子池需要有符号 32 位的战斗、地图种子")
    return abs(pair[0]), abs(pair[1])


def seed_pool(request, count, base=0, pool=None, *, exclude=(), double_random=False):
    if type(count) is not int or count <= 0:
        raise ValueError("局数须为正整数")
    if double_random and pool is not None:
        raise ValueError("显式种子表不能同时重新抽取双随机种子")
    fixed = None if double_random else request.get("map_random_seed", 0)
    used = {stream_key(p) for p in exclude}
    if pool is None:
        pairs = []
        for pair in trial_seeds(count + len(used) + 100, base, fixed):
            key = stream_key(pair)
            if key not in used:
                pairs.append(pair)
                used.add(key)
                if len(pairs) == count:
                    return pairs
        raise ValueError("无法生成所需的不重复种子对")
    pairs = []
    for entry in pool:
        if type(entry) is int:
            pair = (entry, fixed)
        elif isinstance(entry, dict):
            pair = (entry["battle_random_seed"], entry.get("map_random_seed", fixed))
        else:
            pair = entry
        stream_key(pair)
        pairs.append(tuple(pair))
    if len({stream_key(p) for p in pairs}) != len(pairs) or len(pairs) < count:
        raise ValueError("种子池有重复的种子对或长度不足")
    if any(stream_key(p) in used for p in pairs[:count]):
        raise ValueError("指定种子池与排除的种子重叠")
    return pairs[:count]


def fingerprint(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return sha256(raw.encode()).hexdigest()


def shadow_summary(request, pairs, settings, rows):
    hooked = [r for r in rows if r["frame_hooks"]]
    settled = [r for r in hooked if r["outcome"] in ("win", "loss")]
    wins = sum(r["outcome"] == "win" for r in settled)
    full_frames = sum(r["through_frame"]+1 for r in settled)
    models = {}
    for name, model in settings.shadow_pruners.items():
        flagged = [r for r in settled if name in r["shadow_signals"]]
        false_cuts = sum(r["outcome"] == "win" for r in flagged)
        saved = sum(max(0, r["through_frame"]-r["shadow_signals"][name]["frame"]) for r in flagged)
        saved_on_losses = sum(max(0, r["through_frame"]-r["shadow_signals"][name]["frame"])
                              for r in flagged if r["outcome"] == "loss")
        comparison, threshold = prune_rule(model, settings)
        models[name] = dict(backend=model["backend"], model_sha256=fingerprint(model),
            target=model.get("target", "win"), comparison=comparison, threshold=threshold,
            calibration=model.get("calibration"),
            estimated_saved_frames=saved, saved_frames_on_losses=saved_on_losses,
            estimated_saved_frame_ratio=saved/full_frames if full_frames else None,
            flagged_wins=false_cuts, kept_wins=wins-false_cuts, flagged_losses=len(flagged)-false_cuts,
            kept_losses=len(settled)-wins-(len(flagged)-false_cuts),
            false_prune_rate=false_cuts/wins if wins else None,
            false_prune_wilson_95=wilson_95(false_cuts, wins) if wins else None,
            win_fraction_among_flagged=false_cuts/len(flagged) if flagged else None)
    rules = {(m["comparison"], m["threshold"]) for m in models.values()}
    comparison, threshold = next(iter(rules)) if len(rules) == 1 else ("per_model", None)
    return dict(request_sha256=fingerprint(request), axis_sha256=axis_id(request), stage_id=request.get("stage_id"),
        min_progress=settings.min_progress,min_frame=settings.min_frame,seed_pairs_sha256=fingerprint(pairs),
        threshold=threshold, comparison=comparison, interval=settings.interval,
        milestone_frames=list(settings.milestones), main_operator=settings.primary,
        full_settled_frames=full_frames, settled_wins=wins, settled_losses=len(settled)-wins, without_frame_hooks=len(rows)-len(hooked),
        unsettled_with_hooks=len(hooked)-len(settled),
        settled_without_checkpoint=sum(not r["saw_checkpoint"] for r in settled), models=models)


def axis_id(request):
    return fingerprint({k:v for k,v in request.items() if k not in ("battle_random_seed","map_random_seed","trace_enemy_ids")})


def validate_arclight_pruner(request,settings):
    model=settings.pruner
    if not model or request.get("stage_id")!=ARCLIGHT:
        return
    calibr=model.get("calibration") or {}
    if (model.get("stage_id")!=ARCLIGHT or model.get("engine_revision")!=engine_revision() or model.get("shadow_only",True) or
            model.get("target")!="remaining-hp" or calibr.get("method")!="split_trajectory_max_residual" or calibr.get("margin") is None):
        raise ValueError("正式截断需要足量弧光局、胜例和有限的独立校准下界，请使用 --shadow-pruner")
    audit=(settings.shadow_audit or {}).get("shadow_audit",settings.shadow_audit or {})
    policy=dict(stage_id=ARCLIGHT,axis_sha256=axis_id(request),min_progress=settings.min_progress,
        min_frame=settings.min_frame,interval=settings.interval,milestone_frames=list(settings.milestones),main_operator=settings.primary)
    matches=[m for m in audit.get("models",{}).values() if m.get("model_sha256")==fingerprint(model) and
             m.get("threshold")==settings.max_rem_hp and m.get("flagged_wins")==0 and m.get("kept_wins",0)>=10]
    if not matches or any(audit.get(k)!=v for k,v in policy.items()) or any(audit.get(k) for k in
            ("unsettled_with_hooks","without_frame_hooks","settled_without_checkpoint")):
        raise ValueError("需要同轴、同模型和阈值的完整独立影子报告（至少10条保留胜例且无误剪）")


def failure_summary(rows):
    fails = [r for r in rows if r["outcome"] == "loss"]
    counts = [len(r["leaks"]) for r in fails]
    key_hp = [r["key_enemy_hp_ratio"] for r in fails if r["key_enemy_hp_ratio"] is not None]
    first = Counter(min(e["frame"] for e in r["leaks"]) for r in fails if r["leaks"])
    enemies = Counter(e["enemy"] for r in fails for e in r["leaks"])
    ratios = sorted(e["hp_ratio"] for r in fails for e in r["leaks"] if e["hp_ratio"] is not None)
    bins = [0]*10
    for ratio in ratios:
        bins[min(9, int(ratio*10))] += 1
    return dict(failed_seeds=len(fails), mean_leaks_on_fail=fmean(counts) if counts else None,
                min_leaks_on_fail=min(counts, default=None), mean_key_enemy_rem_hp_ratio=fmean(key_hp) if key_hp else None,
                min_key_enemy_rem_hp_ratio=min(key_hp, default=None), first_leak_frames=first.most_common(10),
                frequent_leaked_enemies=enemies.most_common(10), remaining_hp_ratio_histogram=dict(
                    upper_edges=[i/10 for i in range(1, 11)], counts=bins, observed=len(ratios)))


def early_reason(rows, target, near_leaks, near_hp):
    wins = sum(r["outcome"] == "win" for r in rows)
    unknown = sum(r["outcome"] not in ("win", "loss") for r in rows)
    if len(rows) == 10 and not wins and not unknown:
        if all(r["leaks"] and r["key_enemy_hp_ratio"] is not None and
               (len(r["leaks"]) > near_leaks or r["key_enemy_hp_ratio"] > near_hp) for r in rows):
            return "zero_of_ten_far_from_clear"
    if len(rows) == 30 and wilson_95(wins+unknown, len(rows))[1] < target:
        return "wilson_upper_below_target"
    return None


def _init_worker(request, settings, plans):
    global _job
    _job = (request, settings, plans, tables_for(request))


def _worker(pair):
    request, settings, plans, tables = _job
    return run_seed(request, pair, settings, plans.get(pair[1], {}), tables=tables)


def evaluate(request, pairs, *, settings=None, workers=DEFAULT_WORKERS, early_stop=False, target=.10,
             near_leaks=1, near_hp=.15, sample_sink=None):
    pairs, settings = list(pairs), settings or Settings()
    if not 0<=settings.min_progress<=1 or settings.min_frame is not None and settings.min_frame<0:
        raise ValueError("剪枝保护窗需要 0–1 的进度或非负帧")
    validate_arclight_pruner(request,settings)
    if not pairs or workers < 1 or not 0 <= target <= 1 or not 0 <= near_hp <= 1 or near_leaks < 0:
        raise ValueError("种子数、进程数或早停条件无效")
    if settings.interval < 1 or settings.cutoff is not None and settings.cutoff < -1 or not 0 <= settings.threshold <= 1:
        raise ValueError("检查点、前缀截断帧或剪枝阈值无效")
    if not 0 <= settings.max_rem_hp <= 1 or settings.max_leaks < 0 or not isfinite(settings.leak_margin) or settings.leak_margin < 0:
        raise ValueError("回归剪枝阈值或漏怪余量无效")
    if settings.shadow_pruners:
        if early_stop or settings.pruner is not None:
            raise ValueError("影子验证需要每个种子完整回放，请关闭早停和在线截断")
        # Positive and negative seed values initialize the same legacy random stream.
        streams = {(abs(b), abs(m)) for b, m in pairs}
        training = {(abs(b), abs(m)) for model in settings.shadow_pruners.values()
                    for b, m in model.get("training_seed_pairs", ())}
        if len(streams) != len(pairs) or streams & training:
            raise ValueError("影子验证种子流重复或与模型训练集重叠")
    for model in (*settings.shadow_pruners.values(), settings.pruner):
        if model is not None and (model.get("task") != "battle_pruner" or model.get("features") != list(FEATURE_NAMES)):
            raise ValueError("剪枝模型类型或特征版本不匹配")
        if model is not None:
            if model.get("stage_id") and model["stage_id"]!=request.get("stage_id"):
                raise ValueError("剪枝模型的训练关卡与请求不符")
            if model.get("engine_revision") and (model["engine_revision"]!=engine_revision() or model.get("main_operator")!=settings.primary):
                raise ValueError("剪枝模型的引擎或主干员特征版本不符")
            prune_rule(model, settings)
    start = perf_counter()
    rows, stages, plans = [], [], {}
    groups = Counter(m for _, m in pairs)
    ends = sorted({min(n, len(pairs)) for n in (10, 30, len(pairs))}) if early_stop else [len(pairs)]
    tables = tables_for(request)
    reason = None
    axis=axis_id(request)
    pool = None
    with ExitStack() as stack:
        for end in ends:
            by_map = defaultdict(list)
            for i in range(len(rows), end):
                by_map[pairs[i][1]].append(i)
            batch, pending = {}, []
            new_plans = False
            for map_seed, indices in by_map.items():
                if settings.prefix and groups[map_seed] > 1 and map_seed not in plans:
                    plan = plans[map_seed] = {}
                    i = indices.pop(0)
                    batch[i] = run_seed(request, pairs[i], settings, plan, capture=True, tables=tables)
                    new_plans = True
                pending.extend(indices)
            if workers == 1 or len(pending) <= 1:
                for i in pending:
                    batch[i] = run_seed(request, pairs[i], settings, plans.get(pairs[i][1], {}), tables=tables)
            else:
                if pool is None or new_plans:
                    if pool is not None:
                        pool.shutdown()
                    pool = stack.enter_context(ProcessPoolExecutor(max_workers=min(workers, len(pending)),
                        initializer=_init_worker, initargs=(request, settings, plans)))
                batch.update(zip(pending, pool.map(_worker, [pairs[i] for i in pending]), strict=True))
            for i in sorted(batch):
                row, samples = batch[i]
                rows.append(row)
                if sample_sink:
                    for sample in samples:
                        sample_sink(dict(sample, stage_id=request["stage_id"],axis_sha256=axis,scope_status=row["scope_status"],engine_revision=engine_revision(),
                            main_operator=settings.primary,feature_names=list(FEATURE_NAMES), battle_random_seed=pairs[i][0],
                            map_random_seed=pairs[i][1], outcome=row["outcome"], pruned=row["pruned"],
                            final_pass=row["outcome"] == "win" if row["outcome"] in ("win", "loss") else None,
                            final_leaks=len(row["leaks"]) if row["outcome"] in ("win", "loss") else None,
                            final_remaining_hp_ratio=row["final_remaining_hp_ratio"]))
            wins = sum(r["outcome"] == "win" for r in rows)
            unknown = sum(r["outcome"] not in ("win", "loss") for r in rows)
            upper = wilson_95(wins+unknown, end)[1]
            stages.append(dict(seeds=end, wins=wins, unknown=unknown, wilson_95_upper=upper, target=target))
            reason = early_reason(rows, target, near_leaks, near_hp) if early_stop and end < len(pairs) else None
            if reason:
                break
    first = [r["first_rng_frame"] for r in rows if r["first_rng_frame"] is not None]
    report = dict(pass_count=wins, evaluated_seeds=len(rows), total_target_seeds=len(pairs), pass_rate=wins/len(rows),
                pass_rate_bounds=[wins/len(rows), (wins+unknown)/len(rows)], wilson_95=wilson_95(wins, len(rows)) if not unknown else None,
                early_stopped=bool(reason), early_stop_reason=reason, stages=stages, target_pass_rate=target,
                pruned_count=sum(r["pruned"] for r in rows), unsettled_count=sum(r["outcome"]=="unsettled" for r in rows),
                checkpoint_capable_seeds=sum(r["frame_hooks"] for r in rows),
                first_rng_frame=min(first, default=None), elapsed_sec=perf_counter()-start,
                combat_unresolved_detected=any(r["combat_unresolved"] for r in rows),
                support_only_operators=sorted({uid for r in rows for uid in r["support_only"]}),
                applied_rules=sorted({name for r in rows for name in r["applied_rules"]}),
                failure_summary=failure_summary(rows), runs=rows)
    if settings.shadow_pruners:
        report["shadow_audit"] = shadow_summary(request, pairs, settings, rows)
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--request", type=Path, required=True)
    p.add_argument("--seeds", type=int, help="默认 100；提供种子池时默认取全池")
    p.add_argument("--base-seed", type=int, default=0)
    p.add_argument("--double-random", action="store_true", help="同时重抽战斗与地图种子。默认沿用请求中的地图种子")
    p.add_argument("--seed-pool", type=Path, help="JSON 战斗种子数组或 [战斗种子,地图种子] 数组")
    p.add_argument("--workers", type=int, default=DEFAULT_WORKERS)
    p.add_argument("--early-stop", action="store_true")
    p.add_argument("--target-pass-rate", type=float, default=.10)
    p.add_argument("--near-leaks", type=int, default=1)
    p.add_argument("--near-hp-ratio", type=float, default=.15)
    p.add_argument("--prefix-cutoff", type=int, help="允许共享的最后一帧，首次抽数会进一步限制")
    p.add_argument("--no-prefix", action="store_true")
    p.add_argument("--checkpoints", type=Path, help="导出逐行 JSON 训练样本")
    p.add_argument("--checkpoint-interval", type=int, default=300)
    p.add_argument("--checkpoint-frame", type=int, action="append", default=[])
    p.add_argument("--main-operator", help="读取技力与再部署的干员 ID")
    p.add_argument("--key-enemy", action="append", default=[], help="敌人 ID 或实例，可重复")
    p.add_argument("--pruner", type=Path)
    p.add_argument("--append-checkpoints",type=Path,help="追加同一地图的已核实完整终局，并按轴、种子与帧去重")
    p.add_argument("--pruner-audit",type=Path,help="弧光正式剪枝所用的独立影子评估 JSON")
    p.add_argument("--prune-min-progress",type=float,default=.30)
    p.add_argument("--prune-min-frame",type=int,help="显式指定前期保护结束帧，覆盖进度设置")
    p.add_argument("--shadow-pruner", action="append", type=Path, default=[],
                   help="只记录模型首次触发的帧和预测值，全池正常结算；可指定多个模型")
    p.add_argument("--exclude-report", action="append", type=Path, default=[],
                   help="避开这些 eval_seeds 报告用过的种子对；可重复")
    p.add_argument("--prune-threshold", type=float, default=.005)
    p.add_argument("--prune-max-rem-hp", type=float, default=.25, help="终局剩余有效血量比例容许上限")
    p.add_argument("--prune-max-leaks", type=int, default=0, help="容许漏怪数")
    p.add_argument("--prune-leak-margin", type=float, default=.5, help="漏怪回归预测超过上限加此余量才触发")
    p.add_argument("--replay-digest", action="store_true", help="计算完整正式回放的 SHA-256")
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    try:
        request = read_json(args.request)
        pool = read_json(args.seed_pool) if args.seed_pool else None
        if isinstance(pool, dict):
            pool = pool["runs"]
        count = args.seeds if args.seeds is not None else len(pool) if pool is not None else 100
        if count < 1:
            p.error("--seeds 需要正整数")
        shadow = {path.stem: read_json(path) for path in args.shadow_pruner}
        if len(shadow) != len(args.shadow_pruner):
            raise ValueError("同次影子验证的模型文件名需要互异")
        excluded = {tuple(pair) for model in shadow.values() for pair in model.get("training_seed_pairs", ())}
        exclusion_reports = []
        for path in args.exclude_report:
            previous = read_json(path)
            used = {(r["battle_random_seed"], r["map_random_seed"]) for r in previous["runs"]}
            excluded.update(used)
            exclusion_reports.append(dict(file=path.name, seeds=len(used), report_sha256=fingerprint(previous)))
        pairs = seed_pool(request, count, args.base_seed, pool, exclude=excluded, double_random=args.double_random)
        output_paths=[p.resolve() for p in (args.checkpoints,args.append_checkpoints,args.output) if p]
        if len(output_paths)!=len(set(output_paths)):
            raise ValueError("批次输出、导出样本与追加样本须使用不同文件")
        settings = Settings(prefix=not args.no_prefix, cutoff=args.prefix_cutoff, checkpoints=bool(args.checkpoints or args.append_checkpoints),
            interval=args.checkpoint_interval, milestones=tuple(args.checkpoint_frame), primary=args.main_operator,
            key_enemies=tuple(args.key_enemy), pruner=read_json(args.pruner) if args.pruner else None,
            threshold=args.prune_threshold, digest=args.replay_digest, shadow_pruners=shadow,
            min_frame=args.prune_min_frame,min_progress=args.prune_min_progress,
            shadow_audit=read_json(args.pruner_audit) if args.pruner_audit else None,
            max_rem_hp=args.prune_max_rem_hp, max_leaks=args.prune_max_leaks, leak_margin=args.prune_leak_margin)
        with ExitStack() as stack:
            appended=[]
            stream=None
            if args.checkpoints:
                args.checkpoints.parent.mkdir(parents=True, exist_ok=True)
                stream = stack.enter_context(args.checkpoints.open("w", encoding="utf-8"))
            def sink(row):
                if stream:
                    stream.write(json.dumps(row, ensure_ascii=False, allow_nan=False)+"\n")
                if args.append_checkpoints:
                    appended.append(row)
            report = evaluate(request, pairs, settings=settings, workers=args.workers, early_stop=args.early_stop,
                target=args.target_pass_rate, near_leaks=args.near_leaks, near_hp=args.near_hp_ratio,
                sample_sink=sink if stream or args.append_checkpoints else None)
            if args.append_checkpoints:
                report["rolling_checkpoints"]=append_settled(args.append_checkpoints,appended,request["stage_id"])
        report["sampling"] = "pool" if pool is not None else "double_random" if args.double_random else "fixed_map"
        if shadow:
            report["shadow_audit"].update(base_seed=args.base_seed if pool is None else None,
                seed_pool_file=args.seed_pool.name if args.seed_pool else None, excluded_reports=exclusion_reports)
        write_json(args.output, report)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
