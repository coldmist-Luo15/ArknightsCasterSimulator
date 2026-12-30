"""同选约、同编队、同双种子只算一次共同开局。快照在本进程内产生与消费。"""

import pickle
from copy import deepcopy
from functools import partial
from itertools import zip_longest

from arkengine.arclight_battle import ArclightBattle
from arkengine.battle_snapshot import snapshot
from arkengine.dimo_battle import DimoBattle
from arkengine.recal_battle import actions_by_frame
from tools.eval_seeds import fingerprint
from tools.seed_simulation import Monitor


def shared_frame(requests):
    """返回第一个需要分开计算的帧。即使只改了同帧的第二手，也从整帧开始重算。"""
    if len(requests) < 2:
        return None
    common = fingerprint(dict(requests[0], actions=[]))
    batches = []
    for q in requests:
        if fingerprint(dict(q, actions=[])) != common:
            return None
        if any("when" in a for a in q["actions"]):
            return None
        batches.append(sorted(q["actions"], key=lambda a: a["frame"]))
    for actions in zip_longest(*batches):
        if any(a != actions[0] for a in actions[1:]):
            return min(a["frame"] for a in actions if a is not None)
    return None


class Opening:
    """一个同组对照只保留一个时刻。改动条件动作时，现场等待状态一律重建。"""

    def __init__(self, frame):
        self.frame = frame
        self.key = self.saved = self.error = None
        self.hits = 0

    @property
    def factory(self):
        return partial(_Fork, opening=self) if self.frame else Monitor


class _Fork(Monitor):
    def __init__(self, *args, opening):
        super().__init__(*args)
        self.opening = opening
        self.capture_opening = False

    def new_battle(self, cls, tables, request, args):
        opened, config = self.opening, self.config
        # 只支持这两张主图的定帧输入。读用户请求时不接收、反序列化任何外部快照。
        if (
            cls not in (ArclightBattle, DimoBattle)
            or args
            or opened.error
            or self.capture
            or self.unclocked_draw
            or config.inputs
            or config.pruner
            or config.shadow_pruners
            or any("when" in a for a in request["actions"])
        ):
            return super().new_battle(cls, tables, request, args)
        earlier = [a for a in request["actions"] if a["frame"] < opened.frame]
        # 以正式执行器收到的请求再核一次，包含实收双种子、模组、指标、编队顺序和跟踪选项。
        key = (
            cls,
            type(tables),
            opened.frame,
            fingerprint(dict(request, actions=earlier)),
            fingerprint(vars(config)),
        )
        if opened.key is None:
            opened.key = key
        if opened.key == key and opened.saved is not None:
            saved, samples, first = opened.saved
            battle = saved.restore(tables)
            if battle._next_frame != opened.frame or battle.timeline is not None:
                raise ValueError("共同开局与分支首帧不一致")
            battle.request = request
            battle.actions = actions_by_frame(request["actions"])
            self.first = first
            self.samples = deepcopy(samples)
            self.used.append(opened.frame - 1)
            opened.hits += 1
            return battle
        self.capture_opening = opened.key == key
        return super().new_battle(cls, tables, request, args)

    def before_frame(self, battle, frame):
        super().before_frame(battle, frame)
        if self.capture_opening and frame == self.opening.frame:
            try:
                self.opening.saved = snapshot(battle), deepcopy(self.samples), self.first
            except (pickle.PicklingError, AttributeError, TypeError) as exc:
                # 仍用正在推进的原局。未能保存则本组其余分支从 F0 独立执行。
                self.opening.error = str(exc)
                self.snapshot_failures[self.key] = f"{type(battle).__name__}: {exc}"
