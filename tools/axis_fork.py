"""开发组同一局的多个后续操作。内存快照只活在当前双种子这一轮，绝不跨局换种子。"""
import pickle
from functools import partial

from arkengine.action_timeline import ActionTimeline
from arkengine.battle_snapshot import snapshot
from arkengine.recal_battle import RecalBattle, actions_by_frame
from tools.axis_native import SHARED
from tools.seed_simulation import Monitor


def _start(action):
    return action.get("when", {}).get("start", action["frame"])


def boundary(base, other):
    """返回最早可能分歧帧，在本帧自然回费、出怪和索敌前停。0 表示从头跑。"""
    if base["stage_id"] not in SHARED:
        return 0
    return input_boundary(base, other)


def input_boundary(base, other):
    """同一执行路径的最早输入差异，只用于核对历史，不给普通图启用快照。"""
    if any("end_frame" in q for q in (base, other)):
        return 0
    fixed = [{k: v for k, v in q.items() if k not in ("actions", "battle_random_seed", "map_random_seed")}
             for q in (base, other)]
    if fixed[0] != fixed[1]:
        return 0
    x, y = base["actions"], other["actions"]
    if base["stage_id"] not in SHARED:
        # 普通执行器可能根据部署列表、选技者等预先选路。仅准许相同动作的按技时间发生变化。
        if len(x) != len(y):
            return 0
        for a, b in zip(x, y):
            if a != b and (a.get("kind") != "skill" or
                           {k:v for k,v in a.items() if k not in ("frame", "when")} !=
                           {k:v for k,v in b.items() if k not in ("frame", "when")}):
                return 0
    n = next((i for i, (a, b) in enumerate(zip(x, y)) if a != b), min(len(x), len(y)))
    if n == len(x) == len(y):
        return 0
    limits = [_start(a) for a in x[n:] + y[n:]]
    # 不移植已入队的条件、观察计数、同帧优先级。玛露西尔会在首次吟唱时预排下一按。
    for a in x + y:
        if ("when" in a or a.get("operator_id") == "char_4141_marcil"
                and a.get("kind") in ("skill", "chant_stop")):
            limits.append(_start(a))
    return min(limits)


class Prefix:
    def __init__(self, frame):
        self.frame = frame
        self.terminal = False
        self.saved = self.first = self.issue = None


class ForkMonitor(Monitor):
    def __init__(self, *args, prefix, restore):
        super().__init__(*args)
        self.prefix, self.restore = prefix, restore

    def before_frame(self, battle, frame):
        super().before_frame(battle, frame)
        p = self.prefix
        if not self.restore and frame == p.frame and isinstance(battle, RecalBattle):
            self._capture(battle)

    def _capture(self, battle):
        try:
            self.prefix.saved, self.prefix.first = snapshot(battle), self.first
        except (pickle.PicklingError, AttributeError, TypeError, ValueError) as exc:
            self.prefix.issue = f"快照不可用，{exc}"

    def run_battle(self, cls, tables, request, args):
        result = super().run_battle(cls, tables, request, args)
        p, b = self.prefix, self.battle
        # 共同前段已自然结束时保留终态。候选仍走正式入口，重建各自未到达的条件回执、
        # 机制范围和观察点，不复制原轴输赢，不按预计首漏提前停止。
        if (not self.restore and not p.saved and not p.issue and isinstance(b, RecalBattle)
                and b._terminal is not None and b._next_frame <= p.frame):
            p.frame, p.terminal = b._next_frame, True
            self._capture(b)
        return result

    def new_battle(self, cls, tables, request, args):
        if not self.restore:
            return super().new_battle(cls, tables, request, args)
        p = self.prefix
        b = p.saved.restore(tables)
        if (type(b) is not cls or args or b._next_frame != p.frame or
                any(b.request.get(k) != request.get(k) for k in ("battle_random_seed", "map_random_seed"))):
            raise ValueError("该快照与当前关卡、时点或种子不匹配")
        if b.request != request and boundary(b.request, request) < p.frame:
            raise ValueError("该改动会影响快照以前的战斗")
        b.request = request
        b.actions = actions_by_frame(request["actions"])
        b.timeline = ActionTimeline.attach(request["actions"], b.actions)
        if b.timeline:
            b.timeline.resume_before_observation(b)
        self.first = p.first
        self.used.append(p.frame - 1)
        return b


def _same(a, b):
    return (bool(a.get("replay_sha256")) and a.get("replay_sha256") == b.get("replay_sha256")
            and all(a.get(k) == b.get(k) for k in ("outcome", "first_leak", "axis_decisions", "gates",
                                                    "rejected", "first_rng_frame", "scope_status")))


def run_group(runners, index, pair, *, reuse=False, verify=False):
    """先验原轴续跑，失败退回 F0。verify 还会逐候选和独立 F0 对照整份回放。"""
    first, *others = runners
    limits = [boundary(first.request, r.request) if reuse or verify else 0 for r in others]
    frame = min((f for f in limits if f > 0), default=0)
    if not frame:
        return [r.run(index, pair) for r in runners]
    if not all(r.settings.digest for r in runners):
        raise ValueError("复用前须开启完整回放摘要")
    prefix = Prefix(frame)
    capture = partial(ForkMonitor, prefix=prefix, restore=False)
    resume = partial(ForkMonitor, prefix=prefix, restore=True)
    base = first.run(index, pair, monitor_factory=capture)
    result = [base]
    if prefix.saved is not None and base["outcome"] != "error":
        control = first.run(index, pair, monitor_factory=resume)
        if _same(control, base):
            base["prefix_checked_before"] = prefix.frame
        else:
            prefix.issue = "原轴续跑不一致，所有候选从 F0 重算"
    if prefix.issue:
        base["prefix_issue"] = prefix.issue
    for runner, limit in zip(others, limits):
        if not limit or "prefix_checked_before" not in base:
            result.append(runner.run(index, pair))
            continue
        row = runner.run(index, pair, monitor_factory=resume)
        if prefix.terminal:
            row["settled_before_branch"] = True
        if verify or row["outcome"] == "error" or not row.get("snapshot_frames"):
            full = runner.run(index, pair)
            if not _same(full, row) or not row.get("snapshot_frames"):
                full["prefix_issue"] = row.get("reason", "候选续跑不一致，已从 F0 重算")
                row = full
            else:
                row["verified_from_f0"] = True
        result.append(row)
    return result
