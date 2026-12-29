"""把一个战术问题、保护目标和多个候选放到同一批双随机局上验证。"""
import argparse
import json
from concurrent.futures import (
    FIRST_COMPLETED,
    CancelledError,
    ProcessPoolExecutor,
    wait,
)
from copy import deepcopy
from functools import partial
from multiprocessing import get_context
from pathlib import Path
from time import perf_counter

from arkengine import __version__
from tools.axis_batch import map_fingerprint, prepare_request, sample_pairs, summarize
from tools.axis_compare import (
    review_counts,
    clean,
    compare,
    environment,
    pending_reason,
    read_report,
    render,
    settled,
)
from tools.axis_document import load_document
from tools.axis_fork import run_group
from tools.axis_milestones import StudyRunner, validate
from tools.axis_native import combat_version
from tools.eval_seeds import fingerprint, stream_key, write_json
from tools.rolling_checkpoints import engine_revision
from tools.run_caster_seeds import wilson_95

FORMAT = "arkskill.study.v1"
BASE = "baseline"


def timing_variants(request, option):
    """一次只改变一手的一个量，分开检查固定按键偏移和条件判断延迟。"""
    vary = option["vary"]
    if not isinstance(vary, dict) or set(vary) != {"index", "field", "offsets"}:
        raise ValueError("vary 需要动作序号 index、字段 field 和整数偏移表 offsets")
    index, field, offsets = vary["index"], vary["field"], vary["offsets"]
    if type(index) is not int or not 0 <= index < len(request["actions"]):
        raise ValueError("index 是从 0 开始的动作序号")
    if (not isinstance(offsets, list) or not offsets or not all(type(v) is int and v for v in offsets)
            or len(set(offsets)) != len(offsets)):
        raise ValueError("偏移表须为不重复的非零整数，0 对应原轴")
    action = request["actions"][index]
    if "when" in action:
        if field not in ("delay", "stable_frames", "start", "end"):
            raise ValueError("条件动作请选 delay、stable_frames、start 或 end，原定帧不等于实按帧")
        prior = action["when"].get(field, {"delay": 1, "stable_frames": 1, "start": action["frame"]}.get(field))
    elif field == "frame":
        prior = action["frame"]
    else:
        raise ValueError("固定动作只能改变 frame")
    if type(prior) is not int:
        raise ValueError("请先在原轴上指定要调整的帧数")
    for offset in offsets:
        value = prior + offset
        if value < (1 if field == "stable_frames" else 0):
            raise ValueError(f"偏移 {offset:+d} 后的 {field} 超出范围")
        q = deepcopy(request)
        changed = q["actions"][index]
        changed.get("when", changed)[field] = value
        item = dict(name=f"{option['name']}{offset:+d}", family=option.get("family", option["name"]),
                    hypothesis=f"{option['hypothesis']} 第 {index+1} 手 {field} 从 {prior} 到 {value}。",
                    timing=dict(index=index, field=field, prior=prior, value=value, offset=offset))
        yield item, q


def load_study(path, *, pack=None):
    spec = json.loads(path.read_bytes())
    if (not isinstance(spec, dict) or not isinstance(spec.get("question"), str)
            or not spec["question"].strip()):
        raise ValueError("请先写明要判断的战术问题 question")
    if not isinstance(spec.get("candidates"), list) or not spec["candidates"]:
        raise ValueError("请至少给出一个候选")
    if not isinstance(spec.get("milestones", []), list):
        raise ValueError("milestones 应为观察点列表")
    if set(spec) - {"question", "baseline", "candidates", "milestones", "pairs", "map_sha256"}:
        raise ValueError("实验文件含未知字段")
    if spec.get("map_sha256") and spec["map_sha256"] != map_fingerprint(pack):
        raise ValueError("请用 --map 指定生成这个实验的原地图包，地图参数摘要须相同")
    paths = {BASE: path.parent / spec["baseline"]}
    options, expanded = [], []
    for option in spec["candidates"]:
        if (not isinstance(option, dict) or set(option) - {"name", "request", "vary", "hypothesis", "family"}
                or ("request" in option) == ("vary" in option)):
            raise ValueError("每个候选需要名称、请求、假设，可选战术类别")
        name = option["name"]
        if not isinstance(name, str) or not name.strip() or name in paths:
            raise ValueError("候选名应非空、唯一，不能为 baseline")
        if not isinstance(option.get("hypothesis"), str) or not option["hypothesis"].strip():
            raise ValueError(f"{name} 缺少单步假设 hypothesis")
        if not isinstance(option.get("family", name), str) or not option.get("family", name).strip():
            raise ValueError("候选的战术类别 family 应为非空字符串")
        if "request" in option:
            paths[name] = path.parent / option["request"]
        options.append(option)
    requests = {}

    def register(name, q):
        if name in requests:
            raise ValueError(f"候选名重复 {name}")
        if requests and environment(requests[BASE]) != environment(q):
            raise ValueError(f"{name} 的关卡、词条或版本等与原轴不一致")
        board = load_document(q, pack)
        validate(spec.get("milestones", []), board)
        requests[name] = q

    for name, p in paths.items():
        raw = json.loads(p.read_bytes())
        if not isinstance(raw, dict):
            raise ValueError(f"{name} 需要完整的关卡请求")
        if raw.get("end_frame") is not None:
            raise ValueError(f"{name} 仍含 end_frame，请另存整局请求")
        register(name, prepare_request(raw))
    for option in options:
        if "vary" not in option:
            expanded.append(option)
            continue
        for item, variant in timing_variants(requests[BASE], option):
            register(item["name"], variant)
            expanded.append(item)
    spec["candidates"] = expanded
    requests = {k: requests[k] for k in [BASE, *(o["name"] for o in expanded)]}
    return spec, requests, [path, *paths.values()]


def select_pairs(spec, baseline, trials, base):
    if "pairs" in spec:
        if trials is not None or base is not None:
            raise ValueError("已有 pairs，不可再指定抽样参数")
        if not isinstance(spec["pairs"], list) or not all(
                isinstance(p, list) and len(p) == 2 for p in spec["pairs"]):
            raise ValueError("开发种子表应为 [[战斗种子,地图种子], ...]")
        return sample_pairs(baseline, "pool", pool=spec["pairs"])
    if trials is None:
        if base is not None:
            raise ValueError("--base 需要 --trials")
        return sample_pairs(baseline, "original")
    return sample_pairs(baseline, "random", trials, base)


def excluded_pairs(report):
    """同时支持完整的实验、面板批跑、eval_seeds 报告和双种子列表。"""
    if isinstance(report, list):
        rows = report
    elif "pairs" in report:
        rows = report["pairs"]
    else:
        rows = report.get("runs")
    if not isinstance(rows, list) or not rows:
        raise ValueError("排除文件必须包含实际用过的双种子")
    result = set()
    for r in rows:
        p = (r["battle_random_seed"], r["map_random_seed"]) if isinstance(r, dict) else r
        result.add(stream_key(p))
    if isinstance(report,dict) and report.get("format")=="arkskill.solve.v1":
        result.update(stream_key(p) for p in report.get("history",{}).get("retired",()))
        result.update(stream_key(p) for p in report.get("challenge_pairs",()))
        for version in report.get("versions",{}).values():
            result.update(stream_key(p) for p in version.get("confirmation_pairs",()))
    return result


def confirm_inputs(development, name, trials, base, *, exclude=(), pack=None):
    if (development.get("format") != FORMAT or development["purpose"] != "development"
            or development["engine_revision"] != engine_revision()):
        raise ValueError("需提供当前引擎的开发对照，重新核实策略后再验收")
    if name == BASE or name not in development["completed"] or type(trials) is not int or trials < 1:
        raise ValueError("请锁定已补齐开发池的一个候选并指定 --trials")
    requests = {}
    map_sha = map_fingerprint(pack)
    used = excluded_pairs(development)
    for other in exclude:
        used.update(excluded_pairs(other))
    for key in (BASE, name):
        batch = development["batches"][key]
        if batch.get("map_sha256") != map_sha:
            raise ValueError("复验须与开发报告使用相同地图参数，独立地图包请指定 --map")
        request = batch["request"]
        if (batch["engine_revision"] != engine_revision() or fingerprint(request) != batch["request_sha256"]
                or not all(settled(x) and not x.get("prefix_issue") for x in batch["runs"])):
            raise ValueError("原轴或候选有改动、待核或异常，请先完成开发回归")
        if (batch.get("screen_only") or batch["pairs"] != development["pairs"]
                or batch["milestones"] != development["milestones"]):
            raise ValueError("原开发池未补齐")
        requests[key] = request
    checks = compare(development["batches"][BASE], development["batches"][name])
    if checks["clean"]["unverified"] or any(g["unverified"] for g in checks["gates"]):
        raise ValueError("开发池仍有未核的观察点，请先检查输入回执")
    pairs = sample_pairs(requests[BASE], "random", trials, base)
    if any(stream_key(p) in used for p in pairs):
        raise ValueError("抽样与开发池或历史记录重叠，请更换抽样基数")
    spec = dict(question=development["question"], milestones=development["milestones"],
                candidates=[x for x in development["candidates"] if x["name"] == name])
    return spec, requests, pairs


def _make_runners(requests, gates, digest, pack=None):
    # 同一工作进程内逐个运行，run_seed 在每次计算前 begin_scene。
    # 复用同图同版本参数的解码缓存，局内对象、快照和随机流不在此处保存。
    runners, tables = {}, {}
    for name, q in requests.items():
        r = StudyRunner(q, gates, digest=digest, pack=pack)
        r.tables = tables.setdefault((q["stage_id"], type(r.tables)), r.tables)
        runners[name] = r
    return runners


def _start(requests, gates, reuse, verify, pack=None, digest=False):
    global _runners, _reuse, _verify
    _runners = _make_runners(requests, gates, reuse or verify or digest, pack)
    _reuse, _verify = reuse, verify


def _run(job):
    names, index, pair = job
    return names, index, run_group([_runners[name] for name in names], index, pair, reuse=_reuse, verify=_verify)


_worker_round = None


def _round_job(job, *, token, init):
    """复用进程，每轮重新创建运行器。局内状态、随机流与地图对象都不跨轮共享。"""
    global _worker_round
    if _worker_round != token:
        _start(*init)
        _worker_round = token
    return _run(job)


class DevelopmentPool:
    """Windows 连续修轴只启动一次工作进程。复验使用另一组全新运行器。"""

    def __init__(self, workers, cancel=None):
        self.workers = workers
        self.cancel = cancel
        self.pool = None
        self.index = 0

    def __enter__(self):
        if self.workers > 1 or self.cancel is not None:
            self.pool = ProcessPoolExecutor(self.workers,mp_context=get_context("spawn"))
        return self

    def jobs(self, init):
        self.index += 1
        return partial(_round_job,token=self.index,init=init)

    def __exit__(self,kind,exc,trace):
        if self.pool is not None:
            if self.cancel is not None and self.cancel.is_set() and hasattr(self.pool,"terminate_workers"):
                self.pool.terminate_workers()
            else:
                self.pool.shutdown(wait=True,cancel_futures=True)
            self.pool=None


def diversity(rows):
    """记录战况摘要重合，不把种子不同当成击杀、漏怪或操作已经变化。"""
    known = [r for r in rows if settled(r)]
    fields = ("outcome", "through_frame", "killed_at", "leaks", "axis_decisions", "rejected")
    return dict(battle_seeds=len({r["battle_random_seed"] for r in rows}),
                map_seeds=len({r["map_random_seed"] for r in rows}),
                known=len(known), distinct=len({fingerprint([r.get(k) for k in fields]) for r in known}))


def _batch(request, rows, pairs, gates, revision, map_sha=None):
    n = sum(map(clean, rows))
    verified = all(map(settled, rows))
    return dict(format="arkskill.batch.v1", stage_id=request["stage_id"], request=request, mode="conditional",
                simulator=__version__, engine_revision=revision, request_sha256=fingerprint(request), map_sha256=map_sha,
                milestones=gates, pairs=pairs[:len(rows)], clean_count=n, clean_rate=n/len(rows) if verified else None,
                clean_wilson_95=wilson_95(n, len(rows)) if verified else None, diversity=diversity(rows),
                **summarize(rows, len(rows)))


def shortlist(options, gates, comparisons, keep):
    """只用于分配剩余开发预算。先看整局，再看受保护的前置任务和目标，不按最远帧选。"""
    protected = {g["name"] for g in gates if g.get("protect")}
    def rank(name):
        c = comparisons[name]
        targets = c["gates"]
        lost = sum(g["harmed"] for g in targets if g["name"] in protected)
        improvement = sum(g["net"] for g in targets if g["name"] not in protected)
        hp_votes = sum((r["hp_delta"] < 0) - (r["hp_delta"] > 0) for r in c["matched"] if "hp_delta" in r)
        return c["net"], -lost, improvement, hp_votes

    families = {o["name"]: o.get("family", o["name"]) for o in options}
    valid = [k for k, c in comparisons.items() if not c["clean"]["unverified"]
             and not any(g["unverified"] for g in c["gates"])]
    ordered = sorted(valid, key=rank, reverse=True)
    chosen, used = [], set()
    for name in ordered:
        if families[name] not in used:
            chosen.append(name)
            used.add(families[name])
    chosen.extend(k for k in ordered if k not in chosen)
    return chosen[:keep], {name: rank(name) for name in ordered}


def _partitions(keys, width, seeds):
    """仅在独立候选多于可并发种子时拆分。同一条轴、同一对种子始终整局计算。"""
    count = min(len(keys), (width + seeds - 1) // seeds)
    return [keys[i::count] for i in range(count)]


def _interactive_groups(pool, jobs, limit, cancel,run=_run):
    """面板最多提交一轮任务，停止时整组作废，不拿先返回的易局比较。"""
    pending = set()
    while True:
        if cancel.is_set():
            raise CancelledError()
        while len(pending) < limit:
            job = next(jobs, None)
            if job is None:
                break
            pending.add(pool.submit(run, job))
        if not pending:
            return
        done, pending = wait(pending, timeout=.1, return_when=FIRST_COMPLETED)
        for task in done:
            if cancel.is_set():
                raise CancelledError()
            yield task.result()


def run_study(spec, requests, pairs, *, workers=1, reuse=False, verify=False, screen=None, keep=2,
              purpose="development", pack=None, cancel=None, progress=None, digest=False, development_pool=None):
    if not 1 <= workers <= 32 or not pairs or keep < 1:
        raise ValueError("需要非空种子池、1–32 个进程，入围数至少为 1")
    if len({stream_key(p) for p in pairs}) != len(pairs):
        raise ValueError("不能将同一对随机流重复计数")
    if development_pool is not None and purpose!="development":
        raise ValueError("只有开发轮可以共享工作进程")
    if purpose not in ("development", "confirmation", "validation"):
        raise ValueError("未知的实验用途")
    if purpose=="validation" and (reuse or verify or screen is not None or list(requests)!=[BASE]):
        raise ValueError("单轴独立复验只接受一条冻结策略，禁止复用、筛选或剪枝")
    if purpose == "confirmation" and (reuse or verify or screen is not None or len(requests) != 2):
        raise ValueError("验收只能比较两条冻结策略，禁止复用、筛选或剪枝")
    if len({combat_version(q) for q in requests.values()}) != 1:
        raise ValueError("同组模型版本不同，请将 V079 和 V080 请求分开评估")
    if any(environment(q) != environment(requests[BASE]) for q in requests.values()):
        raise ValueError("关卡、词条、禁用名单或时钟不同，请分组评估")
    if screen is not None and not 1 <= screen < len(pairs):
        raise ValueError("--screen 应介于 1 和总局数减 1 之间")
    start = perf_counter()
    revision = engine_revision()
    map_sha = map_fingerprint(pack)
    if spec.get("map_sha256") and spec["map_sha256"] != map_sha:
        raise ValueError("实验要求的地图参数与实际加载不符")
    gates = spec.get("milestones", [])
    names = list(requests)
    rows = {k: [] for k in names}
    # 前缀比对和独立验收保留完整配对。小样本开发可并行计算互不复用的轴。
    split = purpose == "development" and not (reuse or verify)
    width = min(workers, len(pairs) * len(names) if split else len(pairs))
    init = (requests, gates, reuse, verify, pack, digest)
    pool = None
    shared = development_pool is not None and development_pool.pool is not None
    work=_run
    if cancel is not None and cancel.is_set():
        raise CancelledError()
    if shared:
        pool=development_pool.pool
        work=development_pool.jobs(init)
    elif workers == 1 and cancel is None:
        runners = _make_runners(requests, gates, reuse or verify or digest, pack)

        def local_run(job):
            keys, i, pair = job
            return keys, i, run_group([runners[k] for k in keys], i, pair, reuse=reuse, verify=verify)
    else:
        pool = ProcessPoolExecutor(width, mp_context=get_context("spawn"),
                                   initializer=_start, initargs=init)

    def step(keys, lo, hi):
        parts = _partitions(keys, width, hi - lo) if pool and split else [keys]
        jobs = ((part, i+1, pairs[i]) for i in range(lo, hi) for part in parts)
        remaining = [len(parts)] * (hi - lo)
        completed = lo
        if cancel is not None:
            groups = _interactive_groups(pool, jobs, workers, cancel,work)
        else:
            groups = pool.map(work, jobs) if pool else map(local_run, jobs)
        for part, index, group in groups:
            for key, record in zip(part, group, strict=True):
                rows[key].append(record)
            # 进度按整组到齐计数，不能用先返回的候选提前结算。
            remaining[index - lo - 1] -= 1
            if not remaining[index - lo - 1]:
                completed += 1
                if progress is not None:
                    progress(completed, len(pairs))
        if cancel is not None:
            for key in keys:
                rows[key].sort(key=lambda row: row["index"])

    def results(keys):
        batches = {k: _batch(requests[k], rows[k], pairs, gates, revision, map_sha) for k in keys}
        return batches, {k: compare(batches[BASE], batches[k]) for k in keys if k != BASE}

    finalists = names
    screening = None
    try:
        if screen:
            step(names, 0, screen)
            _, initial = results(names)
            chosen, ranks = shortlist(spec["candidates"], gates, initial, keep)
            finalists = [BASE, *chosen]
            screening = dict(count=screen, shortlist=chosen, rank=ranks, comparisons=initial)
        step(finalists, screen or 0, len(pairs))
    finally:
        if not shared and pool and cancel is not None and cancel.is_set() and hasattr(pool, "terminate_workers"):
            pool.terminate_workers()
        elif pool and not shared:
            pool.shutdown(wait=True, cancel_futures=True)
    if cancel is not None and cancel.is_set():
        raise CancelledError()
    if map_sha != map_fingerprint(pack):
        raise ValueError("计算过程中地图参数已改变，请重新运行")
    batches, comparisons = results(finalists)
    for name in (k for k in names if k not in finalists):
        batches[name] = _batch(requests[name], rows[name], pairs, gates, revision, map_sha)
        batches[name]["screen_only"] = True
    return dict(format=FORMAT, purpose=purpose, engine_revision=revision, question=spec["question"],
                candidates=spec["candidates"], pairs=pairs, milestones=gates, completed=finalists,
                workers=workers, reuse=reuse or verify, verify=verify, digest=reuse or verify or digest, screening=screening,
                elapsed_sec=round(perf_counter()-start, 3), evaluations=sum(map(len, rows.values())),
                batches=batches, comparisons=comparisons)


def markdown(study):
    mode = {"confirmation":"独立复验","validation":"单轴独立复验","development":"开发对照"}[study["purpose"]]
    lines = ["# " + study["question"], "", f"{mode} · {len(study['pairs'])} 对种子 · "
             f"{study['evaluations']} 个方案与种子组合 · {study['elapsed_sec']:.2f} 秒",
             "", "净胜要求正式通过、无漏怪、无已拒绝输入且机制范围已确认。待核与异常保留在总分母。"]
    if study["screening"]:
        s = study["screening"]
        lines += ["", f"共用前 {s['count']} 对初筛，补齐 {', '.join(s['shortlist']) or '无'}。未入围的后续局未运行。"]
    options = {o["name"]: o for o in study["candidates"]}
    for name, report in study["batches"].items():
        rows = report["runs"]
        lines.extend(["", "## " + name, ""])
        if name != BASE:
            lines += [options[name]["hypothesis"], ""]
        checks = sum("verified_from_f0" in r for r in rows)
        restored = sum(bool(r.get("snapshot_frames")) for r in rows)
        counts = review_counts(rows)
        lines.append(f"全守 {counts['clean']}/{len(rows)}，可核通关 {counts['passed']}，"
                     f"待核 {counts['pending']}，异常 {counts['errors']}。")
        if len(rows) > 1:
            info = report.get("diversity") or diversity(rows)
            lines.append(f"战斗种子 {info['battle_seeds']} 种、地图种子 {info['map_seeds']} 种。"
                         f"可核的 {info['known']} 局在结算、击杀帧、漏怪、条件和拒绝记录上共 {info['distinct']} 种。")
            if info["known"] > 1 and info["distinct"] == 1:
                lines.append("这批种子没有改变上述结果，不能据此推断不同战况的覆盖程度。")
        if report["first_leaks"]:
            lines.append("首漏（含待核记录）为 " + "、".join(
                f"{x['instance']} × {x['count']}" for x in report["first_leaks"][:5]) + "。")
        pending = [r for r in rows if not settled(r)]
        if pending:
            sample = pending[0]
            lines.append(f"首个待查样本为第 {sample['index']} 局，{pending_reason(sample)}。")
        if report.get("clean_wilson_95") and study["purpose"] == "confirmation":
            lo, hi = report["clean_wilson_95"]
            lines.append(f"新局净胜率的 95% Wilson 区间 {lo:.2%}–{hi:.2%}。")
        if study["reuse"]:
            terminal = sum(bool(r.get("settled_before_branch")) for r in rows)
            lines.append(f"分支续跑 {restored-terminal}，分歧前已自然结算 {terminal}，另从 F0 逐局核对一致 {checks}，"
                         f"回退或校验异常 {sum('prefix_issue' in r for r in rows)}。")
        if report.get("screen_only"):
            lines.append("只完成初筛，未用缺失局填败绩。")
        if name != BASE:
            comp = (study["screening"]["comparisons"] if report.get("screen_only") else study["comparisons"])[name]
            lines += ["", render(comp)]
    return "\n".join(lines) + "\n"


def needs_review(study):
    return any(not settled(r) or r.get("prefix_issue") or
               any(r.get("gates", {}).get(g["name"], {}).get("met") is None for g in study["milestones"])
               for b in study["batches"].values() for r in b["runs"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--study", type=Path)
    source.add_argument("--confirm-from", type=Path, help="冻结开发报告里的原轴和一个候选，重抽双随机池")
    p.add_argument("--candidate")
    p.add_argument("--map", type=Path, help="独立地图包 .arkmap，参数摘要参与同局核对")
    p.add_argument("--exclude-report", type=Path, action="append", default=[],
                   help="独立复验时额外排除此前用过的实验、批跑报告或双种子表，可重复")
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--trials", type=int)
    p.add_argument("--base", type=int)
    p.add_argument("--screen", type=int, help="先比较开发池前 N 对")
    p.add_argument("--keep", type=int, default=2, help="初筛后补齐的挑战者数")
    modes = p.add_mutually_exclusive_group()
    modes.add_argument("--reuse-prefix", action="store_true")
    modes.add_argument("--verify-prefix", action="store_true", help="每个分支额外从 F0 重算并核对整局摘要")
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--markdown", type=Path)
    a = p.parse_args()
    try:
        if a.study:
            if a.candidate or a.exclude_report:
                raise ValueError("--candidate 和 --exclude-report 只用于复验")
            spec, requests, inputs = load_study(a.study, pack=a.map)
            pairs = select_pairs(spec, requests[BASE], a.trials, a.base)
            purpose = "development"
        else:
            inputs = [a.confirm_from, *a.exclude_report]
            dev = read_report(a.confirm_from)
            extra = [read_report(p) for p in a.exclude_report]
            spec, requests, pairs = confirm_inputs(dev, a.candidate, a.trials, a.base, exclude=extra, pack=a.map)
            purpose = "confirmation"
        for path, ext in ((a.output, ".json"), (a.markdown, ".md")):
            if path and (path.suffix.lower() != ext or path.resolve() in {x.resolve() for x in inputs} or path.exists()):
                raise ValueError(f"请另选未使用的 {ext} 输出路径")
        study = run_study(spec, requests, pairs, workers=a.workers, reuse=a.reuse_prefix, verify=a.verify_prefix,
                          screen=a.screen, keep=a.keep, purpose=purpose, pack=a.map)
        study.update(base=a.base, sampling="double_random" if a.trials else "pool" if "pairs" in spec else "original")
        if a.confirm_from:
            study.update(development_sha256=fingerprint(dev), exclusions=[
                dict(file=p.name, sha256=fingerprint(r)) for p, r in zip(a.exclude_report, extra)])
        write_json(a.output, study)
        text = markdown(study)
        if a.markdown:
            a.markdown.parent.mkdir(parents=True, exist_ok=True)
            a.markdown.write_text(text, encoding="utf8")
        print(text)
        return int(needs_review(study))
    except (OSError, EOFError, TypeError, ValueError, KeyError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
