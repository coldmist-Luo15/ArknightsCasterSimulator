"""用当前正式合约树为完整术师轴选邻近指标。先查通路、互斥、编队，再整局复算。"""

import argparse
from copy import deepcopy
from itertools import combinations
from pathlib import Path

from arkengine import arclight_contracts, arclight_scene, dimo_scene
from tools.axis_brief import request_brief
from tools.axis_document import load_document
from tools.axis_revision import solver_revision
from tools.axis_solve import audit_options
from tools.eval_seeds import fingerprint, read_json, seed_pool, write_json
from tools.rolling_checkpoints import engine_revision, source_digest

RULES = {arclight_scene.STAGE: arclight_contracts, dimo_scene.STAGE: dimo_scene}
INDICATORS = ("crisis_rune_ids", "rune_ids", "contract_ids")


def contract_revision():
    """合约搜索共用普通图的逐局审计。另记换约、交接与记分源码。"""
    files = {p.name: source_digest(p) for p in Path(__file__).parent.glob("contract_*.py")}
    return fingerprint(dict(ordinary=solver_revision(), contracts=files))


def rules_for(request):
    if request.get("stage_id") not in RULES:
        raise ValueError("冲分只接收弧光或涤墨主图的完整请求")
    return RULES[request["stage_id"]]


def change_selection(request, ids):
    """沿用输入里的阵眼可用性，不能把互斥项留在另一份字段里。"""
    result = deepcopy(request)
    for field in INDICATORS:
        result.pop(field, None)
    result["crisis_rune_ids"] = list(ids)
    return result


def neighbors(request, *, exchanges=False, sidegrades=False, combine=()):
    """默认加一个节点。指定候选组时联合加入两至三项，整组再算通路、互斥及奖励。"""
    rules = rules_for(request)
    chosen, before = rules.selection(request)
    nodes = [n for n in rules.tree()["nodes"] if n["type"] == "NORMAL"]
    current = {n["rune"] for n in chosen}
    pool = [n for n in nodes if n["rune"] not in current]
    if combine:
        if isinstance(combine, str) or len(set(combine)) != len(combine) or len(combine) < 2:
            raise ValueError("联合选约需要至少两个不同的未选指标")
        unknown = set(combine) - {n["rune"] for n in pool}
        if unknown:
            raise ValueError(f"联合选约只接受本图尚未选中的指标 {sorted(unknown)}")
        pool = [n for n in pool if n["rune"] in combine]
    proposals = []
    sizes = (2, 3) if combine else (1,)
    for group in (g for size in sizes for g in combinations(pool, size)):
        mutex = [n["mutex"] for n in group if "mutex" in n]
        if len(set(mutex)) != len(mutex):
            continue
        forced = {r["rune"] for r in chosen if r.get("mutex") in mutex}
        added = [n["rune"] for n in group]
        for k in range((2 if combine else 1) + 1 if exchanges else 1):
            for omit in combinations(sorted(current - forced), k):
                drop = forced | set(omit)
                trial = current - drop | set(added)
                ids = [r["rune"] for r in nodes if r["rune"] in trial]
                q = change_selection(request, ids)
                try:
                    _, after = rules.selection(q)
                except ValueError:
                    # 有些撤点会切断到起点的通路。合法性与奖励一律使用原图校验器。
                    continue
                gain = after["score"] - before["score"]
                if gain < 0 or (not gain and not sidegrades):
                    continue
                proposals.append(
                    dict(
                        added="+".join(added),
                        name="、".join(n["name"] for n in group),
                        description="。".join(n["description"] for n in group),
                        **({"additions": added} if combine else {}),
                        removed=sorted(drop),
                        forced=sorted(forced),
                        score=after["score"],
                        gain=gain,
                        bonus_delta=after["bonus"] - before["bonus"],
                        node_delta=after["node_points"] - before["node_points"],
                        ids=ids,
                    )
                )
    return sorted(
        proposals,
        key=lambda p: (
            not p["gain"],
            len(p["removed"]) - len(p["forced"]),
            -p["gain"],
            p["added"],
            p["removed"],
        ),
    )


def prepare(request, *, budget=12, exchanges=False, sidegrades=False, combine=()):
    if type(budget) is not int or budget < 1:
        raise ValueError("候选预算须为正整数")
    rules = rules_for(request)
    _, before = rules.selection(request)
    original = audit_options(request)
    board = load_document(original)
    base = board.scene.recal
    if base.score != before["score"]:
        raise ValueError("起点指标树与实战场景计分不一致")
    candidates = neighbors(original, exchanges=exchanges, sidegrades=sidegrades, combine=combine)
    requests = {"baseline": original}
    for i, item in enumerate(candidates, 1):
        if len(requests) > budget:
            item["status"] = "over_budget"
            continue
        trial = change_selection(original, item["ids"])
        try:
            q = audit_options(trial)
            scene = load_document(q).scene
            if len(q["squad"]) > scene.recal.squad_limit:
                raise ValueError(f"限编 {scene.recal.squad_limit} 人，原阵容有 {len(q['squad'])} 人")
        except ValueError as error:
            item.update(status="blocked", reason=str(error))
            continue
        if scene.recal.score != item["score"]:
            raise ValueError("候选的指标树与实战场景计分不一致")
        if q["squad"] != original["squad"] or q["actions"] != original["actions"]:
            raise ValueError("换约期间不得改写编队或操作")
        key = f"trial_{i:03d}"
        requests[key] = q
        item.update(status="ready", key=key)
    return dict(stage_id=board.stage, score=base.score, candidates=candidates, budget=budget), requests


def prepare_handoff(request, history, *, budget):
    from .contract_handoff import openings

    if type(budget) is not int or budget < 1:
        raise ValueError("候选预算须为正整数")
    score = rules_for(request).selection(request)[1]["score"]
    requests = {"baseline": audit_options(request)}
    trials = []
    for i, item in enumerate(openings(requests["baseline"], history), 1):
        q = item.pop("request")
        if len(requests) <= budget:
            key = f"opening_{i:03d}"
            try:
                requests[key] = audit_options(q)
            except ValueError as error:
                item.update(status="blocked", reason=str(error))
            else:
                item.update(status="ready", key=key)
        else:
            item.update(status="over_budget")
        trials.append(dict(item, score=score))
    meta = dict(
        stage_id=request["stage_id"],
        score=score,
        candidates=trials,
        budget=budget,
        opening_sha256=fingerprint(history),
    )
    return meta, requests


def _preflight(plan, requests, pairs):
    q = requests["baseline"]
    brief, _ = request_brief(q, load_document(q))
    lines = [
        "# 合约整局同组对照",
        "",
        f"当前选约 {plan['score']} 分，编队 {len(q['squad'])} 人。各轴用相同的 {len(pairs)} 对开发种子。",
        "所有分值均为候选。只给按本图规则核实、零漏且无拒绝的自然胜局记分，失败与待核分开记录。",
        "本组另要求干员无人阵亡。" if plan["no_deaths"] else "干员阵亡另记，不作为该组失格条件。",
        "先追踪最早变化、第一发致命攻击和首漏，再检查后续层数、交班、费用、重部署与队友接手。",
        "",
        "## 换约实验",
        "",
    ]
    if "assist" in plan:
        proof = plan["assist"]
        lines.append("按第一对开发种子完整复现原局。接力时保持编队、指标和实战执行器不变。")
        if proof.get("target"):
            win = proof["window"]
            lines.append(
                f"F{win['pressed']} 真言开技，首漏 {proof['target']} 得到 {proof['hit_count']} 次授层，"
                f"本轮已用 {len(win['grants'])}/{proof['limit']} 次。先比较接手时机，再核人员撤换造成的后段损失。"
            )
        else:
            lines.append("首漏没有对应的授层空缺，只复核原局。")
    for item in plan["candidates"]:
        why = item.get("reason") or item.get("key", "预算外")
        if "assist" in plan:
            lines.append(f"- {why}，{item['hypothesis']}")
            continue
        if "rescue_sha256" in plan:
            lines.append(f"- {why}，{item['actor']} 在 F{item['lost_at']} 阵亡。{item['hypothesis']}")
            continue
        if "opening_sha256" in plan:
            moves = "、".join(item["changed_tiles"]) or "无"
            lines.append(
                f"- {why} 复用前 {item['count']} 手，到 F{item['frame']} 对齐主轴 F{item['target_frame']}，"
                f"从 F{item['resume']} 接回。留场位置变化的干员有 {moves}。"
            )
            if item["guarded"]:
                buttons = "、".join(str(i + 1) for i in item["guarded"])
                lines.append(f"  第 {buttons} 手另等本局技力或指定召唤物到格，下一轮前超时跳过。")
            continue
        removed = "、".join(item["removed"]) or "无"
        lines.append(
            f"- {why}，试 {item['score']} 分，增加 {item['added']}，撤去 {removed}。"
            f"{item['description']}。指标集奖励变化 {item['bonus_delta']:+d}。"
        )
    lines.extend(["", brief])
    return "\n".join(lines)


def search(
    request,
    output,
    *,
    workers=1,
    pairs=None,
    budget=12,
    exchanges=False,
    sidegrades=False,
    combine=(),
    opening=None,
    rescue=None,
    assist=False,
    plan_only=False,
    append_checkpoints=None,
    no_deaths=False,
):
    from .contract_replay import compare
    from .eval_seeds import stream_key

    if type(workers) is not int or not 1 <= workers <= 32:
        raise ValueError("进程数须在 1 到 32 之间")
    if type(no_deaths) is not bool:
        raise ValueError("请显式指定是否要求无人阵亡")
    if pairs is None:
        pairs = [(request.get("battle_random_seed", 0), request.get("map_random_seed", 0))]
    pairs = list(pairs)
    if not pairs or any(len(p) != 2 or any(type(n) is not int for n in p) for p in pairs):
        raise ValueError("需要至少一对战斗和地图整数种子")
    if len({stream_key(p) for p in pairs}) != len(pairs):
        raise ValueError("双随机样本中存在重复随机流")
    output = Path(output)
    if assist:
        from .contract_support import prepare_assist

        if opening is not None or rescue is not None or sidegrades or exchanges or combine or plan_only:
            raise ValueError("接力诊断需单独进行一局观测，不能与只排计划、调约或其他修复模式合用")
        if type(budget) is not int or budget < 1:
            raise ValueError("候选预算须为正整数")
        q = audit_options(request)
        rules = rules_for(q)
        score = rules.selection(q)[1]["score"]
        before = (engine_revision(), contract_revision())
        start = dict(score=score, no_deaths=no_deaths, candidates=[])
        folder = {"baseline": q}
        log = _preflight(start, folder, pairs[:1])
        output.mkdir(parents=True, exist_ok=False)
        (output / "search_log.md").write_text(
            log + "\n先看第一对开发局的首漏、真言命中和授层空缺，再比较同组整局接手。\n", encoding="utf8"
        )
        plan, requests = prepare_assist(q, pairs[0], budget)
        if before != (engine_revision(), contract_revision()):
            raise ValueError("诊断期间引擎或合约工具版本变化")
    elif rescue is not None:
        from .contract_rescue import prepare_rescue

        if exchanges or sidegrades or combine or opening is not None:
            raise ValueError("修复阵亡时不能同时换约或拼接开局")
        plan, requests = prepare_rescue(request, rescue, budget=budget)
    elif opening is not None:
        if exchanges or sidegrades or combine:
            raise ValueError("衔接开局时须保持目标指标不变")
        plan, requests = prepare_handoff(request, opening, budget=budget)
    else:
        plan, requests = prepare(
            request, budget=budget, exchanges=exchanges, sidegrades=sidegrades, combine=combine
        )
    plan.update(
        engine_revision=engine_revision(),
        pairs=pairs,
        format="arkskill.contract.v1",
        contract_revision=contract_revision(),
        no_deaths=no_deaths,
        hashes={k: fingerprint(v) for k, v in requests.items()},
    )
    log = _preflight(plan, requests, pairs)
    if not assist:
        output.mkdir(parents=True, exist_ok=False)
    (output / "search_log.md").write_text(log, encoding="utf8")
    write_json(output / "plan.json", plan)
    for k, q in requests.items():
        write_json(output / f"{k}.json", q)
    if plan_only:
        return plan
    result = compare(
        plan, requests, workers=workers, checkpoints=append_checkpoints or output / "checkpoints.jsonl"
    )
    write_json(output / "result.json", result)
    with (output / "search_log.md").open("a", encoding="utf8") as fp:
        fp.write("\n## 结算结果\n\n" + result["summary"] + "\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path)
    parser.add_argument("output", type=Path, help="写进新目录，不覆盖已有结果")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--budget", type=int, default=12, help="除起点外，最多试多少组可用指标")
    parser.add_argument("--exchanges", action="store_true", help="允许额外撤掉一个已选指标，联合选约可撤两个")
    parser.add_argument("--combine", nargs="+", default=(), help="在给定的未选指标中同时加入两项或三项")
    parser.add_argument("--opening", type=Path, help="复用同一合约的旧开局，在逐人操作进度一致处接回本轴")
    parser.add_argument(
        "--rescue", type=Path, help="读取该轴上轮合约 result.json，按首位阵亡试错开锁敌和换位"
    )
    parser.add_argument(
        "--assist", action="store_true", help="从第一对开发局首漏和真言实收授层，比较同编队接手"
    )
    parser.add_argument("--sidegrades", action="store_true", help="允许同分转约")
    parser.add_argument("--plan-only", action="store_true", help="只列换约候选，不记战果")
    parser.add_argument("--no-deaths", action="store_true", help="另要求干员无阵亡")
    parser.add_argument("--trials", type=int, help="生成新的双随机开发样本，默认用原请求的一对种子")
    parser.add_argument("--base", type=int, default=0)
    parser.add_argument(
        "--append-checkpoints", type=Path, help="同图追加完整终局的训练样本，默认写入本轮目录"
    )
    args = parser.parse_args()
    request = read_json(args.request)
    if args.trials is not None and args.trials < 1:
        parser.error("开发局数须为正整数")
    pairs = seed_pool(request, args.trials, base=args.base, double_random=True) if args.trials else None
    result = search(
        request,
        args.output,
        workers=args.workers,
        pairs=pairs,
        budget=args.budget,
        exchanges=args.exchanges,
        combine=args.combine,
        sidegrades=args.sidegrades,
        opening=read_json(args.opening) if args.opening else None,
        rescue=read_json(args.rescue) if args.rescue else None,
        assist=args.assist,
        plan_only=args.plan_only,
        append_checkpoints=args.append_checkpoints,
        no_deaths=args.no_deaths,
    )
    print(result["summary"] if "summary" in result else f"列出 {len(result['candidates'])} 项，未运行战斗")


if __name__ == "__main__":
    main()
