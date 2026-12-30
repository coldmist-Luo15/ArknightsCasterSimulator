"""对开发全守的几个代表方案追加同一批局。仍属开发，不消耗独立验收局。"""

from tools.axis_compare import clean, environment
from tools.axis_experiment import BASE, run_study
from tools.axis_search import better, cost, verified
from tools.eval_seeds import fingerprint, stream_key, write_json


def finalists(seen, provisional):
    """先保全守及精简链，剩余席位复验同成本的异格方案。总计至多三条。"""
    trail = []
    for item in seen.values():
        if not verified(item) or not all(map(clean, item["runs"])):
            continue
        if not trail or better(trail[-1], item):
            trail.append(item)
    if not trail or trail[-1]["request_sha256"] != provisional["request_sha256"]:
        raise ValueError("开发保留路径与补测名单不一致")
    options = {BASE: trail[0]}
    if len(trail) > 2:
        options["previous"] = trail[-2]
    if len(trail) > 1:
        options["provisional"] = trail[-1]

    # 首张图的一局不能决定同人同手的站位优劣。保留原全守对照，不因手数下限跳过补测。
    def positions(b):
        return tuple(
            (a.get("operator_id"), a["row"], a["col"], a.get("direction"))
            for a in b["request"]["actions"]
            if a.get("kind", "deploy") == "deploy" and "row" in a and "col" in a
        )

    if len(options) < 3:
        used = {positions(b) for b in options.values()}
        for item in seen.values():
            if (
                verified(item)
                and all(map(clean, item["runs"]))
                and cost(item) == cost(provisional)
                and item["request"]["squad"] == provisional["request"]["squad"]
                and positions(item) not in used
            ):
                options[f"alternate_{len(options)}"] = item
                used.add(positions(item))
                if len(options) == 3:
                    break
    return options


def combine(first, extra):
    """仅为比较而拼接每条轴的完整局，绝不跨不同策略挑选胜局。"""
    if (
        first["request"] != extra["request"]
        or first["request_sha256"] != extra["request_sha256"]
        or any(first.get(k) != extra.get(k) for k in ("engine_revision", "map_sha256", "stage_id"))
        or not verified(first)
    ):
        raise ValueError("补测请求、关卡或计算版本不一致")
    if not verified(extra):
        return None
    rows = first["runs"] + extra["runs"]
    pairs = [list(p) for p in [*first["pairs"], *extra["pairs"]]]
    if len({stream_key(p) for p in pairs}) != len(rows):
        raise ValueError("补测与开发重复使用了同一随机流")
    return dict(
        request=first["request"],
        stage_id=first["stage_id"],
        map_sha256=first.get("map_sha256"),
        engine_revision=first.get("engine_revision"),
        pairs=pairs,
        runs=rows,
    )


def choose(options, extras):
    if set(options) != set(extras):
        raise ValueError("补测没有完成全部入围轴")
    if len({fingerprint(environment(v["request"])) for v in options.values()}) != 1:
        raise ValueError("补测需使用同一地图与约束")
    best = winner = None
    for name, first in options.items():
        whole = combine(first, extras[name])
        if whole is None:
            continue
        if best and any(clean(x) and not clean(y) for x, y in zip(best["runs"], whole["runs"], strict=True)):
            continue
        if better(best, whole):
            best, winner = whole, name
    return winner


def run(search, pairs, describe):
    options = finalists(search.seen, search.best)
    target = search.folder / "challenge"
    target.mkdir()
    questions = {"previous": "最末一次改进之前的整局轴", "provisional": "开发中暂时保留的完整轴"}
    candidates = [
        dict(
            name=k,
            request=k + ".json",
            family="challenge",
            hypothesis=questions.get(k, "保持候选的人数和手数，只复核另一处全守站位"),
        )
        for k in options
        if k != BASE
    ]
    spec = dict(
        question="加入额外开发局后，精简是否会丢掉原先已守住的局？",
        baseline="baseline.json",
        pairs=pairs,
        milestones=[],
        candidates=candidates,
    )
    requests = {k: v["request"] for k, v in options.items()}
    for name, q in requests.items():
        write_json(target / (name + ".json"), q)
    write_json(target / "study.json", spec)
    entries = "、".join(
        f"{k} {cost(b)[0]} 人 {cost(b)[1]} 手 {b['request_sha256'][:10]}" for k, b in options.items()
    )
    search.log(
        f"\n### {search.folder.name} 开发补测\n\n每条入围轴再跑相同的 {len(pairs)} 局。{entries}。"
        "仅比较预先登记的完整策略，已有全守和通关都要保住。这批局不进入新局验收。\n"
    )

    def notify(i, n):
        if search.progress:
            search.progress(search.folder.name, "补测", i, n)

    study = run_study(
        spec,
        requests,
        pairs,
        workers=search.workers,
        pack=search.pack,
        development_pool=search.processes,
        digest=True,
        cancel=search.cancel,
        progress=notify,
    )
    search.checkpoint()
    write_json(target / "result.json", study)
    verified_name = choose(options, study["batches"])
    previous = search.best["request_sha256"]
    if verified_name:
        search.best = options[verified_name]
    winner = verified_name or next(k for k, v in options.items() if v["request_sha256"] == previous)
    retained = study["batches"][winner]
    ok = bool(verified_name) and all(map(clean, retained["runs"]))
    status = ("clean" if ok else "partial") if verified_name else "pending"
    summaries = {k: describe(v) for k, v in study["batches"].items()}
    message = "、".join(
        f"{k} 全守 {b['clean']}/{b['evaluated']}" + ("" if b["verified"] else "（有待核局）")
        for k, b in summaries.items()
    )
    text = f"补测 {message}。" + (
        f"保留 {winner}。" if verified_name else "所有补测均待核，仅保留原案供复盘。"
    )
    search.log("\n" + text + "\n")
    return dict(
        status=status,
        before=previous,
        selected=winner,
        changed=previous != search.best["request_sha256"],
        results=summaries,
        evaluations=study["evaluations"],
        message=text,
    )
