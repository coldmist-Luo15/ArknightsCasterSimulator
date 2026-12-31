"""从地图或已有操作开始，分模型版本做有界整局搜索。"""

import argparse
from collections import defaultdict
from concurrent.futures import CancelledError
from itertools import chain
from pathlib import Path

from arkengine.replay_scope import SCENARIO_INPUTS
from tools.axis_batch import map_fingerprint, prepare_request, sample_pairs
from tools.axis_compare import (
    clean,
    environment,
    pair,
    read_report,
    settled,
)
from tools.axis_document import load_document
from tools.axis_experiment import (
    BASE,
    DevelopmentPool,
    confirm_inputs,
    excluded_pairs,
    run_study,
)
from tools.axis_milestones import validate
from tools.axis_native import combat_version
from tools.axis_plan import plan
from tools.axis_revision import solver_revision
from tools.axis_search import (
    acceptance,
    better,
    cost,
    frontier,
    repair_targets,
    score,
    simplify,
    unique_options,
    verified,
)
from tools.axis_search_log import after_study, brief, lineup, preflight
from tools.eval_seeds import fingerprint, read_json, stream_key, write_json
from tools.rolling_checkpoints import engine_revision


def audit_options(request, *, pack=None):
    if not isinstance(request, dict) or request.get("end_frame") is not None:
        raise ValueError("需提供不含 end_frame 的完整请求")
    q = prepare_request(request)
    supplied = [k for k in SCENARIO_INPUTS if q.get(k) not in (None, [], {})]
    if supplied:
        raise ValueError("人工状态或伤害注入不用于正式整局搜索，请核对 " + "、".join(supplied))
    board = load_document(q, pack)
    if not board.shared or board.stage == "hard_05-01":
        clock = q.get("clock", {})
        movement = q.get("movement", {})
        invalid = {
            "cost_model": "native_q32",
            "position_rounding": True,
            "cost_input_order": "cost_before_input",
            "spawn_schedule": "native_wave",
        }
        if (
            "first_cost_frame" in clock
            or any(clock.get(k, v) != v for k, v in invalid.items())
            or "first_move_delay_frames" in movement
            or movement.get("first_born_tick_delay_frames", 1) != 1
        ):
            raise ValueError("整局搜索要求使用原生出怪、费用与移动时钟")
        if "fragment_start_frame" in clock:
            from arkengine.opening_scene import ordinary_fragment_anchor

            if clock["fragment_start_frame"] != ordinary_fragment_anchor(board.t, q["stage_id"]):
                raise ValueError("首片段起始帧与原图不符")
    return q


def snapshot(rows):
    return fingerprint(
        [
            {
                k: r.get(k)
                for k in (
                    "battle_random_seed",
                    "map_random_seed",
                    "outcome",
                    "through_frame",
                    "remaining_life",
                    "killed_at",
                    "born_at",
                    "absorbed_at",
                    "replay_sha256",
                    "leaks",
                    "rejected",
                    "axis_decisions",
                    "scope_status",
                    "model_version",
                    "applied_rules",
                    "unconfirmed",
                    "support_only",
                    "combat_unresolved",
                )
            }
            for r in rows
        ]
    )


def describe_batch(batch):
    return dict(
        hash=batch["request_sha256"],
        members=cost(batch)[0],
        actions=cost(batch)[1],
        evaluated=len(batch["runs"]),
        passed=sum(r.get("outcome") == "win" and settled(r) for r in batch["runs"]),
        clean=sum(clean(r) for r in batch["runs"]),
        verified=verified(batch),
        distinct=batch["diversity"]["distinct"],
        score=score(batch) if verified(batch) else None,
        example=brief(next((r for r in batch["runs"] if not clean(r)), batch["runs"][0])),
    )


def locked_ok(q, pool):
    if not pool:
        return True
    from tools.axis_draft import LOADOUT, version
    from tools.placement_prior import load_profile, load_tables

    allowed = []
    for p in pool:
        card = load_profile(load_tables(version(p)), p)
        allowed.append(
            ({k: card[k] for k in LOADOUT}, {k: p[k] for k in ("row", "col", "direction") if k in p})
        )
    for member in q["squad"]:
        # A saved panel may omit default levels. Compare the actual loadout, including
        # explicit level/skill/module restrictions, before enforcing each deployment.
        if set(member) - set(LOADOUT) or "operator_id" not in member:
            return False
        try:
            actual = load_profile(load_tables(version(member)), member)
        except (ValueError, KeyError, TypeError):
            return False
        profile = {k: actual[k] for k in LOADOUT}
        deploys = [
            a
            for a in q["actions"]
            if a.get("kind", "deploy") == "deploy" and a["operator_id"] == member["operator_id"]
        ]
        if not deploys or any(
            not any(
                config == profile and all(a.get(k) == v for k, v in lock.items()) for config, lock in allowed
            )
            for a in deploys
        ):
            return False
    return True


class Search:
    """One map, one set of mechanics and an immutable development pool."""

    def __init__(
        self,
        folder,
        pairs,
        *,
        pack,
        workers,
        budget,
        rounds,
        config,
        groups,
        log,
        generated,
        cancel,
        progress,
        trim=False,
        reserve=(),
        context=None,
    ):
        self.folder = folder
        self.pairs = pairs
        self.pack = pack
        self.workers = workers
        self.budget = budget
        self.rounds = rounds
        self.config = config
        self.groups = groups
        self.log = log
        self.generated = generated
        self.trim = trim
        self.reserve = reserve
        self.context = context
        self.cancel = cancel
        self.progress = progress
        self.seen = {}
        self.visited = set()
        self.best = None
        self.initial = None
        self.engine = engine_revision()
        self.solver = solver_revision()
        self.map_sha = map_fingerprint(pack)
        self.history = []
        self.origins = {}
        self.processes = None

    def checkpoint(self):
        if self.cancel is not None and self.cancel.is_set():
            raise CancelledError()
        if solver_revision() != self.solver:
            raise ValueError("运行期间求解器或先验发生变化，已保留已完成的对照，请另开实验")
        if engine_revision() != self.engine or map_fingerprint(self.pack) != self.map_sha:
            raise ValueError("运行期间引擎或地图发生变化，已保留此前的整局证据，请另开实验")

    def stage(self, question, base, options, *, gates=None, evidence=None, final=False):
        self.checkpoint()
        index = len(self.history)
        folder = self.folder / f"step-{index:02d}"
        folder.mkdir(parents=True, exist_ok=False)
        requests = {BASE: base, **{name: q for name, q, _ in options}}
        if len(requests) != len(options) + 1:
            raise ValueError("方案名称重复")
        candidates = [
            dict(name=name, request=name + ".json", family=name.split("_")[0], hypothesis=why)
            for name, q, why in options
        ]
        spec = dict(
            question=question,
            baseline="baseline.json",
            candidates=candidates,
            pairs=self.pairs,
            milestones=gates or [],
        )
        if self.map_sha:
            spec["map_sha256"] = self.map_sha
        for name, q in requests.items():
            if environment(q) != environment(base) or combat_version(q) != combat_version(base):
                raise ValueError("候选改变了战斗环境或模型版本")
            board = load_document(q, self.pack)
            validate(spec["milestones"], board)
            write_json(folder / (name + ".json"), q)
        write_json(folder / "study.json", spec)
        if evidence:
            write_json(folder / "evidence.json", evidence)
        self.log(
            f"\n### {self.folder.name} 第 {index} 轮 · {question}\n\n"
            + f"原轴 {fingerprint(base)[:12]}，{len(self.pairs)} 对开发种子，预先登记 {len(options)} 个候选。\n\n"
            + "\n".join(f"- {x['name']} {x['hypothesis']}" for x in candidates)
            + "\n"
        )

        def notify(i, n):
            if self.progress:
                self.progress(self.folder.name, index, i, n)

        study = run_study(
            spec,
            requests,
            self.pairs,
            pack=self.pack,
            workers=self.workers,
            development_pool=self.processes,
            digest=True,
            cancel=self.cancel,
            progress=notify,
        )
        self.checkpoint()
        write_json(folder / "result.json", study)
        self.log(after_study(study, self.groups))
        results = {}
        for name, b in study["batches"].items():
            h = b["request_sha256"]
            if h in self.seen and snapshot(self.seen[h]["runs"]) != snapshot(b["runs"]):
                raise ValueError("同一请求的完整战况未重现，已暂停自动采纳")
            if h not in self.seen:
                self.seen[h] = b
                self.origins[h] = dict(
                    step=index, name=name, parent=fingerprint(base) if name != BASE else None
                )
            if not final and better(self.best, b):
                self.best = b
            results[name] = describe_batch(b)
        self.history.append(
            dict(
                step=index,
                question=question,
                results=results,
                retained=self.best["request_sha256"] if self.best else None,
                evaluations=study["evaluations"],
            )
        )
        return study

    def proposals(self, current):
        q = current["request"]
        key = sorted(fingerprint(p) for p in q["squad"])
        others = [
            (
                f"coverage_{i}",
                p["request"],
                f"{lineup(p)}。同一组干员按低覆盖目标更少的格位和顺序试排，不按手动技，复核接手和漏怪。",
            )
            for i, p in enumerate(self.reserve)
            if sorted(fingerprint(m) for m in p["request"]["squad"]) == key
        ]
        if all(map(clean, current["runs"])):
            minimum = self.config.get("min_operators", 1) if self.generated else len(q["squad"])
            options = simplify(q, minimum, self.config.get("required", []), current["runs"])
            return (
                ("已全守，试精简编队或技能" if self.generated else "保留编队，试精简技能"),
                chain(others, options),
                [],
                None,
            )
        probe = dict(current, milestones=[])
        # Plan from actual input receipts, not from scheduled frames. Do not carry
        # the previous bottleneck's scoring gates into the next experiment.
        probe["runs"] = [dict(r, gates={}) for r in current["runs"]]
        priority = repair_targets(self.best, current)
        meta, variants = plan(probe, pack=self.pack, tactical=True, priority_pairs=priority, history=self.seen.values())
        why = {x["name"]: x["hypothesis"] for x in meta["candidates"]}
        options = [(name, q, why[name]) for name, q in variants.items()]
        from .axis_branch import branch_options
        from .axis_jammer import propose as jammer_options
        from .axis_finisher import finishing_options
        from .axis_regroup import regroup
        from .axis_reinforce import reinforce
        from .axis_returns import return_options
        from .axis_survival import survival_options
        from .axis_tactics import retry_windows, stun_options, tour_options

        finishing = finishing_options(current, self.context, meta) if self.generated else []
        if finishing:
            meta["finishing"] = [dict(name=n, hypothesis=h) for n, _, h in finishing]
        retries = list(retry_windows(current)) if meta.get("focus", {}).get("target") else []
        if priority and meta.get("focus", {}).get("target"):
            specific = dict(current, runs=[r for r in current["runs"] if pair(r) in priority])
            fixes = list(retry_windows(specific))
            seen = {name for name, _, _ in fixes}
            retries = fixes + [item for item in retries if item[0] not in seen]
        stuns = list(stun_options(current))
        if stuns:
            meta["stun_retries"] = [dict(name=n, hypothesis=h) for n, _, h in stuns]
        branches = branch_options(current)
        if branches:
            meta["handoffs"] = [dict(name=n, hypothesis=h) for n, _, h in branches]
        tours = list(tour_options(current))
        if tours:
            meta["redeploy_buttons"] = [dict(name=n, hypothesis=h) for n, _, h in tours]
        if retries:
            meta["timing_retries"] = [dict(name=n, hypothesis=h) for n, _, h in retries]
        help_options = (
            reinforce(current, self.context) if self.generated and meta.get("focus", {}).get("target") else []
        )
        safer = (
            survival_options(current, self.context)
            if self.generated and meta.get("focus", {}).get("target")
            else []
        )
        returns = (
            return_options(current, self.context)
            if self.generated and meta.get("focus", {}).get("target")
            else []
        )
        if self.generated and meta.get("focus", {}).get("target") and not returns:
            returns = regroup(current, self.context)
        if returns:
            meta["returns"] = [dict(name=n, hypothesis=h) for n, _, h in returns]
        if safer:
            meta["safer_sites"] = [dict(name=n, hypothesis=h) for n, _, h in safer]
        jammers = jammer_options(current, self.context) if self.generated else []
        if jammers:
            meta["devices"] = [dict(name=n, hypothesis=h) for n, _, h in jammers]
        if help_options:
            meta["reinforcements"] = [dict(name=n, hypothesis=h) for n, _, h in help_options]
        # 多人同时换位和单人转向分别验证。将有接触增量的双人换岗留在同轮，
        # 让末轮预算能用于验证这套分工在后半场需要的接替。
        swaps = [v for v in options if v[0] == "swap"]
        unscheduled = [v for v in options if v[0].startswith("restore_skill_")]
        locks = [v for v in options if v[0].startswith(("heal_on_attack_", "lock_skill_"))]
        redirect = [v for v in options if v[0].startswith("retarget_")]
        remote = [v for v in options if v[0].startswith("global_contact_")]
        storage = [v for v in options if v[0].startswith("storage_")]
        cycles = [v for v in options if v[0].startswith(("cycle_", "rotation_"))]
        later = [v for v in options if v[0].startswith("followup_")]
        options = [
            v
            for v in options
            if v[0] != "swap" and not v[0].startswith(("restore_skill_", "lock_skill_", "heal_on_attack_", "cycle_", "rotation_", "storage_", "global_contact_", "retarget_", "followup_"))
        ]
        normal = []
        if self.generated and storage:
            from .axis_storage import normal_controls

            normal = list(normal_controls(q, meta["trace"], options, storage))
            meta["normal_controls"] = [dict(name=n, hypothesis=h) for n, _, h in normal]
        if cycles:
            meta["idle_cycles"] = [dict(name=n, hypothesis=h) for n, _, h in cycles]
        if locks:
            meta["lock_signals"] = [dict(name=n, hypothesis=h) for n, _, h in locks]
        if swaps:
            meta["exchange_positions"] = True
        suggested = chain(
            stuns[:1],
            finishing[:1],
            storage[:1],
            normal[:1],
            redirect[:1],
            remote[:1],
            returns[:2],
            normal[1:2],
            unscheduled[:1],
            branches[:1],
            tours[:1],
            locks[:1],
            finishing[1:3],
            cycles[:1],
            later[:1],
            retries[:1],
            safer[:1],
            help_options[:1],
            jammers[:1],
            options[:1],
            swaps,
            tours[1:],
            branches[1:],
            locks[1:2],
            remote[1:],
            redirect[1:],
            unscheduled[1:],
            cycles[1:],
            storage[1:],
            normal[2:],
            later[1:],
            finishing[3:],
            safer[1:2],
            help_options[1:2],
            others,
            options[1:2],
            returns[3:],
            returns[2:3],
            stuns[1:],
            retries[1:],
            help_options[2:],
            jammers[1:],
            options[2:],
            safer[2:],
            locks[2:],
        )
        return meta.get("question", meta["reason"]), suggested, meta.get("milestones", []), meta

    def develop(self, starts):
        base = starts[0][1]
        options = unique_options(starts[1:], {fingerprint(base)}, self.budget - 1)
        first = self.stage("比较首版整局分工" if self.generated else "复现给定操作的整局结果", base, options)
        self.initial = first["batches"][BASE]
        reason = "达到修正轮数上限"
        for attempt in range(self.rounds):
            if len(self.seen) >= self.budget:
                reason = "达到独立方案上限"
                break
            self.checkpoint()
            # A real deployment with no observed contribution is a diagnostic lead only.
            # Never compare its kills to verified scores. New requests start again at F0.
            if attempt == 0 and not (self.best and self.best["clean_count"]):
                from .axis_repair import repairs

                available = self.budget - len(self.seen)
                options = unique_options(
                    (
                        item
                        for item in repairs(
                            self.seen,
                            self.context if self.generated else None,
                            self.config,
                            require_window=verified(self.initial),
                        )
                        if locked_ok(item[1], self.config.get("pool"))
                    ),
                    self.seen,
                    min(available, 3 if self.best is None else 2),
                )
                if options:
                    anchor = self.best or self.initial
                    self.stage(
                        "诊断已部署但未确认出手的成员，改队或改时点后从头复算", anchor["request"], options
                    )
                    continue
            if self.generated and self.context and self.context.get("shared"):
                from .axis_ammo import next_attempt

                ammo = next_attempt(self.seen, self.context)
                if ammo:
                    origin, variants = ammo
                    options = unique_options(
                        (x for x in variants if locked_ok(x[1], self.config.get("pool"))),
                        self.seen,
                        self.budget - len(self.seen),
                    )
                    if options:
                        self.stage("按实收弹药和收器记录重排少人分支", origin, options)
                        continue
            pool = self.seen
            if self.trim and self.best and self.best["clean_count"] == len(self.pairs):
                pool = {h: b for h, b in self.seen.items() if b["clean_count"] == len(self.pairs)}
            current = frontier(pool, self.visited, generated=self.generated or self.trim)
            if not current:
                reason = "无可继续验证的已知分支" if self.best else "全部方案待核，未采纳"
                break
            self.visited.add(current["request_sha256"])
            question, proposed, gates, meta = self.proposals(current)
            allowed = (item for item in proposed if locked_ok(item[1], self.config.get("pool")))
            capacity = self.budget - len(self.seen)
            if (
                (
                    self.generated
                    or self.trim
                    or (meta and (meta.get("lock_signals") or meta.get("redeploy_buttons")))
                )
                and capacity > 3
                and (
                    current["clean_count"] == len(self.pairs)
                    or meta
                    and (
                        meta.get("reinforcements")
                        or meta.get("finishing")
                        or meta.get("devices")
                        or meta.get("safer_sites")
                        or meta.get("returns")
                        or meta.get("exchange_positions")
                        or meta.get("lock_signals")
                        or meta.get("redeploy_buttons")
                    )
                )
            ):
                # Leave room for a different branch if we have multiple rounds.
                capacity = min(capacity, max(3, (capacity + 1) // 2)) if attempt + 1 < self.rounds else capacity
            new = unique_options(allowed, self.seen, capacity)
            if not new:
                if meta:
                    write_json(self.folder / f"review-{len(self.visited):02d}.json", meta)
                self.log(f"\n- {question} 没有新的合法改动。保留原证据，切换其他分支。\n")
                continue
            self.stage(question, current["request"], new, gates=gates, evidence=meta)
        return reason

    def finish(self, reason, challenge=()):
        self.checkpoint()
        result = dict(
            status="pending",
            reason=reason,
            unique=len(self.seen),
            steps=self.history,
            origins=self.origins,
            engine_revision=self.engine,
            map_sha256=self.map_sha,
        )
        if not self.best:
            result["replays"] = sum(s["evaluations"] for s in self.history)
            self.log(f"\n开发中有 {len(self.seen)} 个方案，所有方案均有待核项，未冻结策略。\n")
            return result
        if challenge and all(map(clean, self.best["runs"])):
            from .axis_challenge import run as challenge_finalists

            result["challenge"] = challenge_finalists(self, challenge, describe_batch)
        retained = self.best["request"]
        write_json(self.folder / "retained.json", retained)
        result.update(
            status="clean" if self.best["clean_count"] == len(self.pairs) else "partial",
            retained=describe_batch(self.best),
        )
        if "challenge" in result:
            result["status"] = result["challenge"]["status"]
        # Compare the original directly to the final strategy. Intermediate wins
        # are never summed and there is no per-seed choice of the best policy.
        if verified(self.initial) and self.initial["request_sha256"] != self.best["request_sha256"]:
            outcome = self.stage(
                "冻结后直接比较首版和保留轴",
                self.initial["request"],
                [("retained", retained, "核对全部后续关口和原本已通过的局。")],
                final=True,
            )
            result["direct"] = outcome["comparisons"]["retained"]["clean"]
            result["direct_stage"] = outcome["comparisons"]["retained"]["stage"]
            result["paired_step"] = len(self.history) - 1
        result["replays"] = sum(s["evaluations"] for s in self.history) + result.get("challenge", {}).get(
            "evaluations", 0
        )
        self.log(
            f"\n保留 {self.best['request_sha256'][:12]}，开发全守 {self.best['clean_count']}/{len(self.pairs)}，"
            f"完整战况摘要 {self.best['diversity']['distinct']} 种。{reason}。\n"
        )
        return result

    def confirm(self, result, trials, base, exclude):
        self.checkpoint()
        if not self.best:
            return
        paired = result.get("paired_step")
        if paired is not None:
            dev = read_report(self.folder / f"step-{paired:02d}" / "result.json")
            spec, requests, pairs = confirm_inputs(
                dev, "retained", trials, base, exclude=exclude, pack=self.pack
            )
            purpose = "confirmation"
            chosen = "retained"
        else:
            spec = dict(question="单轴冻结后独立复验", candidates=[], milestones=[])
            requests = {BASE: self.best["request"]}
            pairs = sample_pairs(requests[BASE], "random", trials, base)
            purpose = "validation"
            chosen = BASE
        if fingerprint(requests[chosen]) != result["retained"]["hash"]:
            raise ValueError("保留轴在验收前发生改动")
        blocked = {stream_key(p) for p in self.pairs}
        for prior in exclude:
            blocked.update(excluded_pairs(prior))
        if blocked.intersection(map(stream_key, pairs)):
            raise ValueError("新局与开发或已使用的随机流重叠")
        self.log(
            f"\n### {self.folder.name} 冻结验收\n\n另取 {trials} 对全新双随机，按已冻结的完整策略从 F0 推进。"
            "不复用、裁剪或回写开发排名。\n"
        )
        frozen = dict(
            selected=chosen,
            sha256={k: fingerprint(v) for k, v in requests.items()},
            pairs=pairs,
            base=base,
            excluded=[fingerprint(v) for v in exclude],
        )
        write_json(self.folder / "frozen.json", frozen)

        def notify(i, n):
            if self.progress:
                self.progress(self.folder.name, "复验", i, n)

        study = run_study(
            spec,
            requests,
            pairs,
            workers=self.workers,
            purpose=purpose,
            pack=self.pack,
            digest=True,
            cancel=self.cancel,
            progress=notify,
        )
        self.checkpoint()
        write_json(self.folder / "confirmation.json", study)
        self.log(after_study(study, self.groups))
        result["confirmation"] = describe_batch(study["batches"][chosen])
        result["confirmation_pairs"] = pairs
        if paired is not None:
            result["new_pairs"] = study["comparisons"][chosen]["clean"]
            result["new_stage"] = study["comparisons"][chosen]["stage"]
        verdict = acceptance(study, chosen, development_clean=result["status"] == "clean")
        result["acceptance"] = verdict
        write_json(self.folder / "acceptance.json", verdict)
        self.log("\n" + verdict["message"] + "\n")
        if verdict["status"] == "clean":
            write_json(self.folder / "accepted.json", requests[chosen])


def solve(
    folder,
    *,
    stage=None,
    request=None,
    config=None,
    reference=None,
    counterexamples=(),
    case_limit=8,
    workers=1,
    trials=2,
    base=None,
    rounds=4,
    budget=16,
    trim=False,
    delays=None,
    mixed_delays=None,
    isolate_mixed=0,
    challenge=0,
    confirm=0,
    confirm_base=None,
    exclude=(),
    pack=None,
    cancel=None,
    progress=None,
):
    """Run all development branches before any held-out evaluation."""
    if bool(stage) == (request is not None):
        raise ValueError("请选择从关卡或从一条完整请求开始")
    if (
        any(type(n) is not int or n < 1 for n in (workers, trials, budget))
        or workers > 32
        or any(type(n) is not int or n < 0 for n in (rounds, challenge, confirm))
    ):
        raise ValueError("开发样本与候选数须为正，进程数 1–32，修正轮数、补测和验收数非负")
    if confirm_base is not None and (not confirm or confirm_base == base):
        raise ValueError("复验需指定新局数，复验抽样基数须不同于开发基数")
    if type(isolate_mixed) is not int or isolate_mixed < 0 or (isolate_mixed and not mixed_delays):
        raise ValueError("交错晚按排查须同时指定 --mixed-delays，子集预算为非负整数")
    if delays is not None or mixed_delays is not None:
        from .axis_tolerance import offsets

        if delays is not None:
            delays = offsets(delays)
        if mixed_delays is not None:
            mixed_delays = offsets(mixed_delays)
    if reference is not None and not stage:
        raise ValueError("从地图重新选人时可用 --reference，已有操作直接使用 --request")
    if trim and stage:
        raise ValueError("从地图起步已自动精简，--trim 仅用于已有请求")
    if not stage and config is not None:
        raise ValueError("自选池只用于空轴起步，已有请求保留原编队")
    if stage and pack:
        raise ValueError("从地图包求解请提供该包的完整请求。空轴组队使用引擎内置地图")
    folder = Path(folder)
    if folder.exists():
        raise ValueError("请使用新的输出目录，保留原有实验")
    if config is not None and (
        not isinstance(config, dict)
        or set(config)
        - {
            "pool",
            "required",
            "excluded",
            "min_operators",
            "max_operators",
            "slots",
            "limit",
            "beam",
            "recal_rune_ids",
        }
    ):
        raise ValueError("请核对选人约束的字段")
    config = config or {}
    if cancel is not None and cancel.is_set():
        raise CancelledError()
    revision = solver_revision()
    starts = defaultdict(list)
    context = {}
    groups = []
    if stage:
        from .axis_draft import draft

        prepared = draft(stage, context=context, **config)
        groups = prepared["groups"]
        names = []
        for p in prepared["plans"]:
            q = audit_options(p["request"])
            version = combat_version(q)
            label = f"lineup_{len(starts[version]) + 1}"
            names.append(version + " " + (label if starts[version] else BASE))
            starts[version].append((label, q, lineup(p)))
        if reference is not None:
            from .axis_history import with_reference

            reference = audit_options(reference)
            starts = with_reference(
                reference,
                starts,
                context,
                required=config.get("required", ()),
                minimum=config.get("min_operators", 1),
            )
            names = [name.replace(" baseline", " lineup_1") for name in names]
        opening = preflight(prepared, names)
        if reference is not None:
            opening += (
                f"\n本次用 {combat_version(reference)} 旧轴 {fingerprint(reference)[:12]} 作首版。"
                f"按正式入口解析练度和默认时钟后请求为 {fingerprint(next(iter(starts.values()))[0][1])[:12]}。"
                "上述方案为预排，只在同一版本和剩余预算内发起挑战。\n"
            )
    else:
        q = audit_options(request, pack=pack)
        starts[combat_version(q)].append((BASE, q, "复现输入轴"))
        from .axis_brief import request_brief

        opening, prepared = request_brief(q, load_document(q, pack))
        groups = prepared["groups"]
    first = next(iter(starts.values()))[0][1]
    drawn = sample_pairs(first, "random", trials + challenge, base)
    pairs, extra = drawn[:trials], drawn[trials:]
    from .axis_history import cases

    history = cases(counterexamples, starts, map_fingerprint(pack), pairs, case_limit, exclude=exclude)
    pairs.extend(tuple(item["pair"]) for item in history["selected"])
    exclude = [*exclude, *counterexamples]
    if len({stream_key(pair) for pair in pairs}) != len(pairs):
        raise ValueError("开发池随机流重复，请更换抽样基数")
    if cancel is not None and cancel.is_set():
        raise CancelledError()
    if extra:
        blocked = {stream_key(p) for p in pairs}
        for report in exclude:
            blocked.update(excluded_pairs(report))
        if blocked.intersection(map(stream_key, extra)) or len(set(map(stream_key, extra))) != len(extra):
            raise ValueError("补测与开发或历史记录重叠，请另选抽样基数")
        # 预留池不参与第一遍搜索，任何版本都不能再次把它当作独立新局。
        exclude.append(extra)
    if confirm and confirm_base is not None:
        planned = sample_pairs(first, "random", confirm, confirm_base)
        previous = set(map(stream_key, pairs))
        for report in exclude:
            previous.update(excluded_pairs(report))
        if previous.intersection(map(stream_key, planned)):
            raise ValueError("验收抽样与开发池或历史记录重叠，请更换抽样基数")
    folder.mkdir(parents=True, exist_ok=False)

    def log(s):
        with (folder / "search_log.md").open("a", encoding="utf8") as out:
            out.write(s)

    log("# 整局搜索\n\n" + opening)
    if history["sources"] or history["excluded"]:
        log(
            f"\n### 历史反例\n\n另加入 {len(history['selected'])} 对开发样本。"
            f"历史的 {len(history['retired'])} 对均从本次复验排除。旧结论不计入本次分数。\n"
        )
        for item in history["selected"]:
            log(
                f"- 来源 {item['source']} · {item['batch']} 第 {item['index']} 局，"
                f"{item['pair']}，{item['outcome']}，原先问题 {item['issue']}。"
                + ("曾丢失原有战果。" if item["regression"] else "")
                + ("该局只作诊断。" if item["diagnostic"] else "")
                + "\n"
            )
    write_json(folder / ("draft.json" if stage else "brief.json"), prepared)
    result = dict(
        format="arkskill.solve.v1",
        stage_id=first["stage_id"],
        engine_revision=engine_revision(),
        solver_revision=revision,
        map_sha256=map_fingerprint(pack),
        base=base,
        pairs=pairs,
        challenge_pairs=extra,
        config=config,
        history=history,
        reference_sha256=fingerprint(reference) if reference is not None else None,
        replay_reference_sha256=fingerprint(first) if reference is not None else None,
        trim=trim,
        delays=delays,
        mixed_delays=mixed_delays,
        isolate_mixed=isolate_mixed,
        budget_per_version=budget,
        rounds=rounds,
        versions={},
    )
    write_json(folder / "search.json", result)
    from .axis_decisions import decision_log

    def save_results():
        write_json(folder / "search.json", result)
        (folder / "decision.md").write_text(decision_log(folder, result), encoding="utf8")

    searches = {}
    for version, initial in starts.items():
        search = Search(
            folder / version,
            pairs,
            pack=pack,
            workers=workers,
            budget=budget,
            rounds=rounds,
            config=config,
            groups=groups,
            log=log,
            generated=bool(stage),
            trim=trim,
            reserve=prepared.get("reserve", ()),
            context=context,
            cancel=cancel,
            progress=progress,
        )
        if search.solver != revision:
            raise ValueError("生成候选后求解器或先验发生变化，请另开实验")
        searches[version] = search
        with DevelopmentPool(min(workers, max(len(pairs) * budget, len(extra) * 3)), cancel) as processes:
            search.processes = processes
            result["versions"][version] = search.finish(search.develop(initial), extra)
        search.processes = None
        save_results()
    if delays or mixed_delays:
        from .axis_tolerance import run as check_delays

        for version, search in searches.items():
            search.checkpoint()
            if not search.best or result["versions"][version]["status"] != "clean":
                log(f"\n{version} 未全守，暂不测晚按余量。\n")
                continue

            def notify(i, n, label=version):
                if progress:
                    progress(label, "晚按", i, n)

            for mode, amounts in (("tolerance", delays), ("mixed", mixed_delays)):
                if not amounts:
                    continue
                mixed = mode == "mixed"
                kind = "按手序交错增加零至各档延迟" if mixed else "逐手及全队增加延迟"
                log(f"\n{version} 按开发组全守轴，{kind} {amounts} 帧，核对实收与整局得失，不参与排名。\n")
                data = check_delays(
                    search.folder / mode,
                    search.best,
                    amounts,
                    workers=workers,
                    pack=pack,
                    cancel=cancel,
                    progress=notify,
                    mixed=mixed,
                    isolate=isolate_mixed if mixed else 0,
                )
                search.checkpoint()
                if data:
                    result["versions"][version][mode] = data
                    save_results()
                elif mixed:
                    log("当前只有一手，跳过交错晚按检查。\n")
    if confirm:
        for version, search in searches.items():
            search.confirm(result["versions"][version], confirm, confirm_base, exclude)
            save_results()
    return result


def summary(result):
    lines = [f"关卡 {result['stage_id']} · 按版本分别统计"]
    for name, r in result["versions"].items():
        lines.append(f"{name} 共试 {r['unique']} 条不同的轴，{r['reason']}。")
        for tag, label in (("retained", "开发保留"), ("confirmation", "冻结复验")):
            if b := r.get(tag):
                lines.append(
                    f"{label} {b['members']} 人 {b['actions']} 手，全守 {b['clean']}/{b['evaluated']}，"
                    f"通关 {b['passed']}/{b['evaluated']}，可核战况 {b['distinct']} 种。"
                    + ("" if b["verified"] else "有样本待核。")
                )
        if trial := r.get("challenge"):
            lines.append(trial["message"])
        if verdict := r.get("acceptance"):
            lines.append(verdict["message"])
        if mix := r.get("mixed"):
            lines.append(
                f"交错晚按共 {len(mix['cases'])} 组，整组全守 {mix['complete']} 组，见 {name}/mixed/mixed.md。"
            )
            if d := mix.get("diagnosis"):
                from .axis_isolate import describe

                lines.extend(describe(d))
        if checks := r.get("tolerance"):
            lines.append(f"晚按检查另跑 {checks['evaluations']} 局，见 {name}/tolerance/delay.md。")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--stage", help="内置普通图或全息 H5-1 的 stage_id")
    source.add_argument("--request", type=Path, help="已有整局操作请求")
    parser.add_argument("--trim", action="store_true", help="已有整局请求全守后，保留队伍另试删减技能输入")
    parser.add_argument("--config", type=Path, help="空轴选人池、人数、锁格等约束")
    parser.add_argument("--reference", type=Path, help="配合 --stage 使用，以指定旧轴为基准重选同版本队伍")
    parser.add_argument(
        "--counterexamples",
        type=Path,
        action="append",
        default=[],
        help="把历史整局反例加入开发，整份报告从复验排除，可重复",
    )
    parser.add_argument("--case-limit", type=int, default=8, help="额外历史反例总数上限，默认 8")
    parser.add_argument("--map", type=Path, help="已有请求的原地图包")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--budget", type=int, default=16, help="每个版本最多试多少种不同的轴")
    parser.add_argument("--rounds", type=int, default=4, help="初始组之后最多修正多少轮")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--trials", type=int, default=2)
    parser.add_argument("--base", type=int)
    parser.add_argument(
        "--mixed-delays", type=int, nargs="+", help="为多手轴交错分配零及指定延迟，逐手轮换，不参与选轴"
    )
    parser.add_argument(
        "--isolate-mixed",
        type=int,
        default=0,
        help="首个交错失守另从 F0 核对原局与失败局，指定延迟子集数上限。提前阵亡时另试相邻换序，若仅单手组退步可再试一次",
    )
    parser.add_argument(
        "--delays", type=int, nargs="+", help="开发全守后逐手与全队晚按检查，例如 1 2 3 6，不参与排名"
    )
    parser.add_argument(
        "--challenge",
        type=int,
        default=0,
        help="仅给至多三条开发全守轴追加同一组开发局，参与选轴，另排除于独立验收",
    )
    parser.add_argument("--confirm", type=int, default=0, help="冻结后的独立复验样本数")
    parser.add_argument("--confirm-base", type=int)
    parser.add_argument("--exclude-report", type=Path, action="append", default=[])
    a = parser.parse_args(argv)
    try:
        result = solve(
            a.output_dir,
            stage=a.stage,
            request=read_report(a.request) if a.request else None,
            config=read_json(a.config) if a.config else None,
            reference=read_report(a.reference) if a.reference else None,
            counterexamples=[read_report(p) for p in a.counterexamples],
            case_limit=a.case_limit,
            pack=a.map,
            workers=a.workers,
            trials=a.trials,
            base=a.base,
            budget=a.budget,
            trim=a.trim,
            delays=a.delays,
            mixed_delays=a.mixed_delays,
            isolate_mixed=a.isolate_mixed,
            rounds=a.rounds,
            confirm=a.confirm,
            challenge=a.challenge,
            confirm_base=a.confirm_base,
            exclude=[read_report(p) for p in a.exclude_report],
        )
        print(summary(result))
        return int(
            any(
                r["status"] == "pending"
                or r.get("acceptance", {}).get("status") in ("unverified", "regression")
                for r in result["versions"].values()
            )
        )
    except (ValueError, TypeError, OSError, KeyError, EOFError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
