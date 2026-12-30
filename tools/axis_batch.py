"""调轴面板的整局执行、条件回执和首漏统计。固定轴与条件轴走同一整局评估入口。"""
from collections import Counter, defaultdict
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from copy import deepcopy
import csv
from hashlib import sha256
import json
from multiprocessing import get_context
from pathlib import Path
import secrets
from statistics import fmean
from time import perf_counter
from zipfile import ZipFile

from arkengine import __version__
from arkengine.action_timeline import as_fixed, resolved_actions
from arkengine.battle_features import enemy_health
from arkengine.caster_prefabs import _json_values
from arkengine.fixed import ONE
from tools.axis_compare import review_counts
from tools.axis_document import FORMAT, frame_time, load_document, write_json
from tools.axis_map import MANIFEST, read_document
from tools.axis_native import SHARED, NativeMap, native_tables
from tools.eval_seeds import failure_summary, fingerprint, seed_pool
from tools.run_caster_seeds import trial_seeds
from tools.seed_simulation import Monitor, Settings, run_seed
from tools.rolling_checkpoints import engine_revision

MODES = {"conditional": "条件轴", "fixed": "帧数轴"}
SAMPLING = {"random": "每局双随机", "original": "复现原种子", "pool": "复现种子表", "fixed_map": "只随机战斗"}
OUTCOMES = {"win": "通过", "loss": "失败", "unsettled": "待核", "error": "出错"}


def prepare_request(data, mode="conditional", *, full=True):
    if data.get("format") == FORMAT:
        raise ValueError("练习场没有敌人和结算规则，请打开正式地图包或关卡请求")
    if not data.get("squad") and full:
        raise ValueError("请先在编队中加入干员")
    if mode not in MODES:
        raise ValueError("未知轴类型")
    request = deepcopy(data)
    if mode == "fixed":
        request["actions"] = [as_fixed(a) for a in request["actions"]]
    if full:
        request.pop("end_frame", None)
        request.setdefault("scene_model", "caster_combat")
    return request


def sample_pairs(request, method="random", count=1, base=None, pool=None):
    if method not in SAMPLING:
        raise ValueError("未知种子模式")
    if method == "original":
        battle = request.get("battle_random_seed", request.get("eyja_deployment_seed", 0))
        return seed_pool(request, 1, pool=[(battle, request.get("map_random_seed", 0))])
    if method == "pool":
        if isinstance(pool, dict):
            pool = pool.get("pairs", pool.get("runs"))
        if not isinstance(pool, list) or not pool:
            raise ValueError("需要非空种子列表，例如 [[17,51],[18,52]]，或已有批跑报告")
        try:
            return seed_pool(request, len(pool), pool=pool)
        except (TypeError, KeyError) as exc:
            raise ValueError("种子表每行须是战斗与地图种子对，或含 battle_random_seed 的对象") from exc
    if type(count) is not int or count < 1:
        raise ValueError("局数须为正整数")
    if base is None:
        # 每次按下开跑才抽取。逐帧预览与重看结果使用保留的种子，不消耗这次抽样。
        drawn = {}
        while len(drawn) < count:
            battle = secrets.randbits(31)
            map_seed = secrets.randbits(31) if method == "random" else request.get("map_random_seed", 0)
            drawn[battle, map_seed] = None
        return list(drawn)
    if method == "fixed_map":
        return seed_pool(request, count, base)
    pairs = list(dict.fromkeys(trial_seeds(count, base)))
    if len(pairs) != count:
        raise ValueError("抽到了重复的种子对，请更换抽样种子")
    return pairs


def actual_request(request, row):
    if row["outcome"] == "error" or row.get("through_frame") is None:
        raise ValueError("这局没有可复现的输入记录")
    result = dict(with_legacy_seed(request, row["battle_random_seed"]),
                  battle_random_seed=row["battle_random_seed"], map_random_seed=row["map_random_seed"],
                  actions=[a for _, a in resolved_actions(request["actions"], row["axis_decisions"], row["through_frame"])])
    if (request.get("scene_model") == "caster_combat" and request.get("stage_id") not in SHARED
            and any(isinstance(a.get("when"), dict) for a in request["actions"])):
        result["ordinary_team"] = True
    return result


def with_legacy_seed(request, battle):
    # 老式艾雅法拉请求同时约束部署与技能使用同一随机流，保留该字段和原有待核标记。
    return dict(request, eyja_deployment_seed=battle) if "eyja_deployment_seed" in request else request


class Runner:
    def __init__(self, request, pack=None):
        self.request = request
        board = load_document(request, pack)
        self.tables = native_tables(request, pack)
        self.names = board.enemy_names
        self.catalog = board.enemy_choices
        self.scene = board.scene
        self.settings = Settings(prefix=False, manual_receipts=not board.shared)

    def details(self, row, report, battle, scope):
        if "error" in report:
            row.update(outcome="error", reason=report["error"])
        row["score"] = report.get("score")
        row["kills"] = report.get("kills")
        row["hud_count"] = report.get("hud_count")
        row["model_version"] = scope.get("model_version")
        row["scenario_inputs"] = scope.get("scenario_inputs")
        if scope.get("status") != "observed":
            row["scope_clock"] = {k:scope.get(k) for k in
                                  ("fragment_start_frame", "native_fragment_start_frame", "spawn_schedule")}
        row["unconfirmed"] = [a["name"] for a in scope["operators"] if a["participation"] == "unconfirmed"]
        fallback = "base_receiver_and_route_without_special_enemy_actions"
        if fallback in row.get("applied_rules", ()):
            # 特殊敌人按基础受击与路线推进时，保留真实触发帧和实例，避免把整图笼统标为未核。
            details = {}
            for events in (report.get("applied_rules", ()), report.get("events", ())):
                for e in events:
                    if isinstance(e, dict) and e.get("rule") == fallback:
                        key = (e.get("frame"), e.get("target"), e.get("enemy"))
                        details[key] = dict(frame=key[0], target=key[1], enemy=key[2],
                                            name=self.names.get(key[2], key[2]))
            if details:
                row["fallback_enemies"] = sorted(details.values(), key=lambda e:e.get("frame") or 0)
        decisions = row["axis_decisions"] = report.get("axis_decisions", [])
        events, through = report.get("events", []), report.get("through_frame")
        if through is None:
            return
        if any("when" in a for a in self.request["actions"]) and not decisions:
            raise ValueError("执行器没有提供条件轴回执，已停止统计该局")
        indexed = resolved_actions(self.request["actions"], decisions, through)
        receipts = NativeMap._receipts(indexed, events, through)
        for rec in decisions:
            rec["receipt"] = receipts.get(rec["index"])
        row["receipt_counts"] = dict(Counter(receipts.values()))
        row["rejected"] = [dict(index=i, frame=a["frame"], operator_id=a.get("operator_id"),
                                kind=a.get("kind", "deploy"), reason=receipts[i])
                           for i, a in indexed if receipts.get(i, "").startswith("拒绝")]
        # 取漏怪当帧记录。普通图保存的是离场时停止变化的 Q32 血量。
        escapes = {e.get("target", e.get("instance_id")): e for e in events if e.get("kind") == "enemy_escaped"}
        health = {k: (uid, hp, maximum) for k, uid, _, hp, maximum in enemy_health(battle)} if battle else {}
        routes = {e.get("target"): e.get("route") for e in events if e.get("kind") == "spawn"}
        for leak in row["leaks"]:
            key = leak["instance"]
            info = self.catalog.get(key, {})
            event = escapes.get(key, {})
            stats = report.get("enemy_stats", {}).get(key, {})
            uid, hp, maximum = health.get(key, (info.get("enemy"), stats.get("hp"), stats.get("max_hp")))
            uid = event.get("enemy") or uid or leak.get("enemy") or key
            hp = event.get("hp", hp)
            if hp is None:
                hps = report.get("remaining_hp_q32") or report.get("hp_q32")
                if isinstance(hps, dict) and isinstance(hps.get(key), (int, float)):
                    hp = max(0, hps[key]) / ONE
            if not maximum and uid in self.scene.enemies:
                maximum = self.scene.enemies[uid]["attributes"]["maxHp"]["m_value"]
            leak.update(enemy=uid, name=self.names.get(uid, uid),
                        route=routes.get(key, stats.get("route",info.get("route"))),
                        hp=hp, max_hp=maximum, time=frame_time(leak["frame"]))
            if hp is not None and maximum:
                leak["hp_ratio"] = hp / maximum
        row["leaks"].sort(key=lambda e: e["frame"])
        row["first_leak"] = next(iter(row["leaks"]), None)
        return indexed, receipts

    def run(self, index, pair, *, monitor_factory=Monitor):
        try:
            row, _ = run_seed(with_legacy_seed(self.request, pair[0]), pair, self.settings, {},
                              tables=self.tables, inspect_result=self.details, monitor_factory=monitor_factory)
            row.setdefault("first_leak", None)
            return _json_values(dict(row, index=index))
        except Exception as exc:
            # 不让一个坏种子或未实现的分支中断其他独立局，也不把异常算作败局。
            return dict(index=index, battle_random_seed=pair[0], map_random_seed=pair[1], outcome="error",
                        reason=f"{type(exc).__name__} · {exc}", leaks=[], first_leak=None)


def average(values):
    known = [n for n in values if isinstance(n, (int, float))]
    return fmean(known) if known else None


def first_leaks(rows, *, by="instance"):
    groups = defaultdict(list)
    for row in rows:
        e = row.get("first_leak")
        if e is not None:
            groups[e.get("enemy"), e[by]].append((row, e))
    result = []
    for group in groups.values():
        first, leak = min(group, key=lambda item: (item[1]["frame"], item[0]["index"]))
        frames = [e["frame"] for r, e in group]
        result.append(dict(enemy=leak["enemy"], name=leak["name"], instance=leak["instance"] if by=="instance" else None,
                           routes=sorted({e["route"] for _, e in group if e.get("route") is not None}),
                           count=len(group), first_frame=min(frames), last_frame=max(frames),
                           mean_hp=average(e.get("hp") for _, e in group),
                           mean_hp_ratio=average(e.get("hp_ratio") for _, e in group),
                           outcomes=dict(Counter(r["outcome"] for r, _ in group)), example=first["index"]))
    return sorted(result, key=lambda d: (-d["count"], d["first_frame"], d["name"], d["instance"] or ""))


def summarize(rows, total, elapsed=0):
    rows = sorted(rows, key=lambda row: row["index"])
    counts = Counter(row["outcome"] for row in rows)
    rng = [r["first_rng_frame"] for r in rows if r.get("first_rng_frame") is not None]
    return dict(evidence=review_counts(rows), pass_count=counts["win"], loss_count=counts["loss"], unsettled_count=counts["unsettled"],
                error_count=counts["error"], evaluated_seeds=len(rows), total_target_seeds=total,
                pass_rate=counts["win"] / len(rows) if rows else None, early_stopped=len(rows)<total,
                pruned_count=0, first_rng_frame=min(rng, default=None), elapsed_sec=round(elapsed, 3),
                combat_unresolved_detected=any(r.get("combat_unresolved") for r in rows),
                support_only_operators=sorted({k for r in rows for k in r.get("support_only", [])}),
                applied_rules=sorted({k for r in rows for k in r.get("applied_rules", [])}),
                failure_summary=failure_summary(rows),
                first_leak_count=sum(bool(r.get("first_leak")) for r in rows),
                no_leak_count=sum(not r.get("first_leak") and r["outcome"] != "error" for r in rows),
                first_leaks=first_leaks(rows), first_leaks_by_enemy=first_leaks(rows, by="enemy"), runs=rows)


def _start_worker(request, pack):
    global _runner
    _runner = Runner(request, pack)


def _simulate(index, pair):
    return _runner.run(index, pair)


def map_fingerprint(pack):
    if not pack:
        return None
    # .arkmap 保存轴时只改 panel.json。对照关卡数据，不把轴内容或 ZIP 时间戳计入地图差别。
    with ZipFile(pack) as archive:
        return fingerprint({name: sha256(archive.read(name)).hexdigest()
                            for name in archive.namelist() if name != MANIFEST})


def run_batch(request, pack, pairs, workers=1, *, progress=None, cancel=None, mode="conditional"):
    """限制在途局数。停止时只关闭本次建立的进程池，保留已经收到的完整结果。"""
    if not pairs or type(workers) is not int or not 1 <= workers <= 32:
        raise ValueError("需要非空种子列表和 1 到 32 个工作进程")
    start = perf_counter()
    revision = engine_revision()
    map_sha = map_fingerprint(pack)
    scene = prepare_request(request, mode)
    rows = []
    count = min(len(pairs), workers)
    jobs = iter(enumerate(pairs, 1))
    pool = ProcessPoolExecutor(count, mp_context=get_context("spawn"), initializer=_start_worker, initargs=(scene, pack))
    pending = {}
    try:
        while len(rows) < len(pairs):
            if cancel is not None and cancel.is_set():
                break
            while len(pending) < count:
                item = next(jobs, None)
                if item is None:
                    break
                pending[pool.submit(_simulate, *item)] = item[0]
            done, _ = wait(pending, timeout=.10, return_when=FIRST_COMPLETED)
            for task in sorted(done, key=pending.get):
                pending.pop(task)
                row = task.result()
                rows.append(row)
                if progress is not None:
                    progress(row)
    finally:
        if pending and hasattr(pool, "terminate_workers"):
            pool.terminate_workers()
        else:
            pool.shutdown(wait=True, cancel_futures=True)
    return dict(format="arkskill.batch.v1", simulator=__version__, engine_revision=revision,
                stage_id=scene["stage_id"], mode=mode,
                map_sha256=map_sha,
                request=scene, request_sha256=fingerprint(scene), pairs=pairs, workers=count,
                **summarize(rows, len(pairs), perf_counter() - start))


def export_report(path, report):
    path = Path(path)
    if path.suffix.lower() == ".json":
        return write_json(path, report)
    if path.suffix.lower() != ".csv":
        raise ValueError("请使用 .json 或 .csv 文件名保存报告")
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("局号", "轴", "战斗种子", "地图种子", "结果", "终止帧", "剩余生命", "漏敌数",
                         "首漏帧", "时间", "敌人", "敌人 ID", "实例", "路线", "余血", "余血比例",
                         "触发次数", "兜底次数", "跳过次数", "拒绝次数", "备注"))
        for row in report["runs"]:
            leak = row.get("first_leak") or {}
            counts = Counter(d["status"] for d in row.get("axis_decisions", ()))
            values = (row["index"], MODES[report["mode"]], row["battle_random_seed"], row["map_random_seed"],
                      OUTCOMES[row["outcome"]], row.get("through_frame"), row.get("remaining_life"),
                      len(row["leaks"]), leak.get("frame"), leak.get("time"), leak.get("name"),
                      leak.get("enemy"), leak.get("instance"), leak.get("route"), leak.get("hp"), leak.get("hp_ratio"),
                      counts["triggered"], counts["fallback"], counts["skipped"], len(row.get("rejected", ())), row.get("reason"))
            writer.writerow(["'" + v if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@")) else v
                             for v in values])


def batch_main(args):
    """方便地图生成工具在无窗口模式验证一局，复用面板的同一条运行路径。"""
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--simulate", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mode", choices=MODES, default="conditional")
    parser.add_argument("--trials", type=int, default=1)
    parser.add_argument("--base", type=int)
    methods=parser.add_mutually_exclusive_group()
    methods.add_argument("--original", action="store_true")
    methods.add_argument("--fixed-map", action="store_true")
    methods.add_argument("--pool", type=Path)
    parser.add_argument("--workers", type=int, default=1)
    parsed = parser.parse_args(args)
    if (parsed.output.resolve() == parsed.simulate.resolve() or parsed.output.suffix.lower() != ".json"
            or parsed.pool and parsed.output.resolve() == parsed.pool.resolve()):
        parser.error("验证报告请另选一个 .json 路径")
    parsed.output.parent.mkdir(parents=True, exist_ok=True)
    try:
        if not 1 <= parsed.trials <= 100000:
            raise ValueError("请输入 1 到 100000 局")
        if (parsed.original or parsed.pool) and (parsed.base is not None or parsed.trials != 1):
            raise ValueError("复现原种子或种子表时，请勿额外指定抽样基数和局数")
        pack = parsed.simulate if parsed.simulate.suffix.lower() == ".arkmap" else None
        data = read_document(parsed.simulate)
        data = load_document(data, pack).data
        method = "pool" if parsed.pool else "original" if parsed.original else "fixed_map" if parsed.fixed_map else "random"
        pairs = sample_pairs(data, method, parsed.trials, parsed.base, json.loads(parsed.pool.read_bytes()) if parsed.pool else None)
        report = run_batch(data, pack, pairs, parsed.workers, mode=parsed.mode)
        report.update(sampling=method, base=parsed.base)
        write_json(parsed.output, report)
        return int(bool(report["error_count"]))
    except Exception as exc:
        write_json(parsed.output, dict(error=f"{type(exc).__name__} · {exc}"))
        return 2


if __name__ == "__main__":
    import sys
    raise SystemExit(batch_main(sys.argv[1:]))
