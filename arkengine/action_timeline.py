"""按本局已经发生的事件排一次输入。无随机抽样，不读后续回放。"""
from collections import Counter, defaultdict
from copy import copy
from math import floor

from .damage import HP_EPSILON
from .fixed import ONE


MYSTIC_OPERATORS = frozenset(("char_338_iris", "char_4046_ebnhlz", "char_4226_veen"))


def stored_energy(battle, uid):
    """Observe already stored units at the input boundary, excluding unfinished charge animations."""
    actor = getattr(battle, "actors", {}).get(uid)
    if actor is None or actor.generation is None:
        return None
    holder = getattr(actor, "actor", None)
    handler = holder.handler if holder is not None else actor
    return getattr(handler, "stored_energy", None)


# 参数与界面共用一张表。target 是一个实例，enemy 是敌人种类，actor 是干员 ID。
SIGNALS = {
    "enemy_killed": ("指定敌人被击杀", "target"),
    "kills": ("累计击杀数 ≥", "value"),
    "enemy_kills": ("指定种类击杀数 ≥", "enemy value"),
    "group_kills": ("指定实例组击杀数 ≥", "targets value"),
    "group_kills_below": ("指定实例组击杀数 <", "targets value"),
    "hud_count": ("原图已处理数 ≥（含漏）", "value"),
    "dead": ("指定敌人已被击杀", "target"),
    "operator_hp": ("干员生命 ≤ %", "actor value"),
    "withdrawn": ("干员主动撤退", "actor"),
    "defeated": ("干员阵亡", "actor"),
    "deployed": ("干员在场", "actor"),
    "deployed_frames": ("本次部署已过帧数 ≥", "actor value"),
    "deployed_once": ("干员本局已成功部署过", "actor"),
    "deployments": ("干员本局成功部署次数 ≥", "actor value"),
    "deployment_is": ("干员本局成功部署次数 =", "actor value"),
    "absent": ("干员不在场", "actor"),
    "dp": ("部署费用 ≥", "value"),
    "deployable": ("该格已可部署", "actor cell"),
    "deploy_reserve": ("此刻可部署且扣费后余费 ≥", "actor cell value"),
    "deploy_rejected": ("本帧部署被拒", "actor"),
    "sp_ready": ("技力达到开技值", "actor"),
    "sp_full": ("技力蓄满全部充能", "actor"),
    "stored_energy": ("秘术师已储存能量总数 ≥", "actor value"),
    "additional_chant": ("玛露西尔可停止追加吟唱", "actor"),
    "familiar_upgrade_ready": ("玛露西尔首个使魔在场且余魔足够升级", "actor"),
    "not_stunned": ("在场且未眩晕", "actor"),
    "summon_at": ("该格有指定召唤物", "actor cell"),
    "enemy_spawn": ("指定敌人出现", "target"),
    "carp_exposed": ("指定敌人出水完成", "target"),
    "enemy_at": ("指定敌人在格内", "target cell"),
    "enemy_in_base_range": ("指定敌人在开技者基础射程内", "target"),
    "enemies_in_base_range": ("开技者基础射程内可选敌人数 ≥", "value"),
    "enemy_hp": ("指定敌人生命 ≤ %", "target value"),
    "enemy_hp_above": ("指定敌人生命 > %", "target value"),
    "blocked": ("指定敌人被阻挡", "target"),
    "targeted": ("敌人抬手锁定干员", "actor"),
    "released": ("敌人向干员发射法弹", "actor"),
    "life": ("关卡剩余生命 ≤", "value"),
}
ALLOWED_ACTIONS = {"deploy", "withdraw", "skill", "servant_withdraw", "relay_deploy",
                   "relay_withdraw", "chant_stop"}


def _integer(n, low=0):
    return type(n) is int and n >= low


# 复盘与现场观察共用锁定事件。法弹离手仍单独判定。
LOCKS = frozenset(("enemy_attack_start", "enemy_spell_start", "cocktail_start", "crossbow_start",
                   "egun_start", "bombardier_start", "cliff_start", "cliff_skill_start"))
DEPLOY_SIGNALS = {"deployable", "deploy_reserve", "deploy_rejected"}
HP_SIGNALS = {"enemy_hp", "enemy_hp_above", "operator_hp"}


def validate_when(action, *, actors=None, devices=(), grid=None, ordinary=False):
    """frame 保留原定帧。观察区间两端均包含，超时回退须仍来得及排入原帧。"""
    rule = action["when"]
    if not isinstance(rule, dict) or set(rule) - {"start", "end", "delay", "fallback", "all", "any", "stable_frames"}:
        raise ValueError("when 须为包含 all 或 any 的条件对象，请检查多余字段")
    frame = action.get("frame")
    start, end, delay = rule.get("start", frame), rule.get("end"), rule.get("delay", 1)
    if not _integer(frame) or not _integer(start) or not _integer(delay):
        raise ValueError("原定帧、开始帧和延迟须为非负整数")
    if not _integer(rule.get("stable_frames", 1), 1):
        raise ValueError("连续满足帧数须为正整数")
    if end is not None and not _integer(end, start):
        raise ValueError("截止帧须为不早于开始帧的整数")
    if rule.get("fallback", "skip") not in ("skip", "frame"):
        raise ValueError("超时处理只能选跳过或按原定帧")
    if rule.get("fallback") == "frame" and (end is None or end >= frame):
        raise ValueError("按原帧兜底时，观察截止帧须早于原定帧")
    kind = action.get("kind", "deploy")
    if kind not in ALLOWED_ACTIONS or action.get("phase", "after_tick") != "after_tick":
        raise ValueError("条件操作仅支持常规玩家输入阶段 after_tick")
    if ordinary and delay == 0 and kind == "deploy":
        raise ValueError("普通图部署在帧初结算，观察后至少延迟 1 帧才能部署")
    if kind == "chant_stop" and action.get("operator_id") != "char_4141_marcil":
        raise ValueError("停止吟唱只适用于玛露西尔")
    if ("all" in rule) == ("any" in rule):
        raise ValueError("每条操作须选一种组合方式（全部或任一）")
    tests = rule.get("all", rule.get("any"))
    if not isinstance(tests, list) or not tests:
        raise ValueError("请至少选择一个条件")
    for test in tests:
        if not isinstance(test, dict) or not isinstance(test.get("type"), str) or test["type"] not in SIGNALS:
            raise ValueError(f"无法识别触发条件 {test}")
        signal = test["type"]
        if signal in ("withdrawn", "deploy_rejected") and delay == 0:
            raise ValueError("主动撤退或部署被拒在玩家输入后可见，请至少延迟 1 帧")
        if signal in ("enemy_in_base_range", "enemies_in_base_range") and kind != "skill":
            raise ValueError("以开技者基础射程观察目标仅适用于开技")
        if signal in ("additional_chant", "familiar_upgrade_ready") and (
                not ordinary or test.get("actor") != "char_4141_marcil"):
            raise ValueError("该状态需要普通图中的玛露西尔")
        if signal == "stored_energy" and (not ordinary or test.get("actor") not in MYSTIC_OPERATORS):
            raise ValueError("观察储能需要普通图中的维伊、爱丽丝或黑键")
        if not ordinary and signal == "not_stunned":
            raise ValueError("在场且未眩晕需要普通图的眩晕计时")
        if ordinary and signal in ("deploy_rejected", "carp_exposed"):
            raise ValueError("普通图不提供该同场事件")
        fields = set(SIGNALS[signal][1].split())
        if "cell" in fields:
            fields.remove("cell")
            fields.update(("row", "col"))
            pos = test.get("row"), test.get("col")
            if not all(map(_integer, pos)) or grid is not None and pos not in grid:
                raise ValueError("观察格超出地图")
        if set(test) != fields | {"type"}:
            raise ValueError(f"{SIGNALS[signal][0]} 需要字段 {', '.join(sorted(fields))}")
        for key in fields & {"actor", "enemy", "target"}:
            if not isinstance(test[key], str) or not test[key].strip():
                raise ValueError("请选择观察对象")
        if ("actor" in fields and actors is not None and test["actor"] not in actors
                and not (signal in DEPLOY_SIGNALS and test["actor"] in devices)):
            raise ValueError(f"观察对象不在编队中 {test['actor']}")
        if "value" in fields:
            value = test["value"]
            if not _integer(value, 0 if signal in ("dp", "life", "deploy_reserve") else 1):
                raise ValueError("触发数值须为整数，部署次数、击杀数和生命百分比须大于 0")
            if signal in HP_SIGNALS and value > 100:
                raise ValueError("生命百分比须在 1 到 100 之间")
        if "targets" in fields:
            targets = test["targets"]
            if (not isinstance(targets, list) or not all(isinstance(t, str) and t.strip() for t in targets)
                    or len(set(targets)) != len(targets) or len(targets) < test["value"]):
                raise ValueError("实例组须填写不重复的敌人实例，数量不能少于击杀阈值")


def as_fixed(action, frame=None):
    clean = dict(action)
    clean.pop("when", None)
    if frame is not None:
        clean["frame"] = frame
    return clean


def resolved_actions(actions, decisions, through=None):
    """只返回实际送达输入阶段的操作。按原列表的先后打破同帧平局。"""
    changed = {r["index"]: r.get("frame") for r in decisions}
    indexed = []
    for i, action in enumerate(actions):
        frame = changed.get(i) if "when" in action else action["frame"]
        if frame is not None and (through is None or frame <= through):
            indexed.append((i, as_fixed(action, frame)))
    return sorted(indexed, key=lambda item: item[1]["frame"])


def _cell(row, col):
    return floor(row + .5), floor(col + .5)


class ActionTimeline:
    """每局、每次波次重排和快照分支各有自己的观察进度与按键队列。"""

    @classmethod
    def attach(cls, actions, queue, *, ordinary=False):
        if any("when" in a for a in actions):
            return cls(actions, queue, ordinary)
        return None

    def __init__(self, actions, queue, ordinary):
        self.actions = actions
        self.queue = queue
        self.ordinary = ordinary
        self.decisions = {}
        self.slots = defaultdict(list)
        self.reserved_buttons = {}
        self.base_ranges = {}
        self.waiting = {True: [], False: []}
        self.streak = Counter()
        self.dead = {}
        self.absorbed = set()
        self.counts = Counter()
        self.last_event = 0
        self.current_events = []
        self.last_tick = -1
        queue.clear()
        for i, action in enumerate(actions):
            if "when" not in action:
                self.slots[action["frame"]].append((i, action))
                queue[action["frame"]].append(action)
                continue
            validate_when(action, ordinary=ordinary)
            rule = action["when"]
            self.decisions[i] = dict(index=i, planned=action["frame"], status="waiting")
            self.waiting[rule.get("delay", 1) == 0].append(i)

    def _record_kill(self, b, event):
        key = event["target"]
        if key not in self.dead and getattr(b.enemies.get(key), "objective", True):
            self.dead[key] = event["frame"]
            self.counts[event["enemy"]] += 1

    def resume_before_observation(self, b):
        """在首次观察之前接上同场分支。只恢复过去的累计事实，不重放以前的瞬时信号。"""
        if self.ordinary or any(a["when"].get("start", a["frame"]) < b._next_frame
                                for a in self.actions if "when" in a):
            raise ValueError("分支已越过首次观察，须从更早帧重算")
        for event in b.events:
            if event.get("frame", b._next_frame) >= b._next_frame:
                continue
            if event.get("kind") == "soldier_absorbed":
                self.absorbed.add(event["source"])
            if event.get("kind") == "enemy_killed":
                self._record_kill(b, event)
        self.last_event = len(b.events)

    def _record(self, b, frame):
        if frame != self.last_tick:
            self.current_events = []
            self.last_tick = frame
        for event in b.events[self.last_event:]:
            if event.get("frame") == frame:
                self.current_events.append(event)
                if event.get("kind") == "soldier_absorbed":
                    self.absorbed.add(event["source"])
                if not self.ordinary and event.get("kind") == "enemy_killed":
                    self._record_kill(b, event)
        self.last_event = len(b.events)
        if self.ordinary:
            for key, state in b.states.items():
                if (key not in self.dead and state.hp <= HP_EPSILON and key not in b.world.departed
                        and b.world.births[key]["frame"] <= frame):
                    self.dead[key] = frame
                    self.counts[b.world.stats[key]["enemy_key"]] += 1

    def _in_base_range(self, b, frame, uid, target):
        """Live deployment, map clipping, collision circle and equipment range."""
        from .attack_range import RangeContacts, cached_box_contact

        if self.ordinary:
            w = b.world
            place = b.orders.placed.get(uid)
            if (
                not place
                or target not in w.active.get(frame, ())
                or not b.alive(target)
                or not w.selectable(target, frame)
                or target in getattr(w, "sleeping", ())
            ):
                return False
            card = getattr(getattr(b, "actors", {}).get(uid), "card", None) or w.cards[uid]
            grid = w.scene.level["mapData"]["map"]
            rows, cols = len(grid), len(grid[0])
            pos, radius = w.positions[frame][target], b.radii[target]
        else:
            actor = b.operators.get(uid)
            enemy = b.live.get(target)
            if (
                actor is None
                or not actor.alive
                or enemy is None
                or not enemy.alive
                or not b.targetable(actor, enemy)
            ):
                return False
            place, card = actor.place, actor.card
            rows, cols = b.rows, b.cols
            pos, radius = (enemy.row, enemy.col), enemy.radius
        origin = (uid, place["row"], place["col"], place["direction"])
        if origin not in self.base_ranges:
            projection = RangeContacts()
            projection.deploy(b.tables, card, place, rows, cols)
            self.base_ranges[origin] = frozenset(projection.cells)
        return cached_box_contact(*pos, radius, self.base_ranges[origin])

    def _matches(self, b, frame, test, *, owner=None):
        signal = test["type"]
        val, key, uid = test.get("value"), test.get("target"), test.get("actor")
        pos = test.get("row"), test.get("col")
        if signal == "enemy_in_base_range":
            return self._in_base_range(b, frame, owner, key)
        if signal == "enemies_in_base_range":
            candidates = b.world.active.get(frame, ()) if self.ordinary else b.live
            found = 0
            for candidate in candidates:
                if self._in_base_range(b, frame, owner, candidate):
                    found += 1
                    if found >= val:
                        return True
            return False
        if signal == "enemy_killed":
            return self.dead.get(key) == frame
        if signal == "dead":
            return key in self.dead
        if signal == "kills":
            return len(self.dead) >= val
        if signal == "enemy_kills":
            return self.counts[test["enemy"]] >= val
        if signal in ("group_kills", "group_kills_below"):
            # 拔山吸收操戈也会令后者离场。指定击杀任务不能因此提前完成。
            n = sum(k in self.dead and k not in self.absorbed for k in test["targets"])
            return n >= val if signal == "group_kills" else n < val
        if signal == "hud_count":
            exits = b.world.escaped if self.ordinary else b.exits
            return sum("/" not in k for k in self.dead) + sum("/" not in r["instance"] for r in exits) >= val
        if signal == "dp":
            return (b.orders.field.dp if self.ordinary else b.dp) >= val
        if signal == "life":
            return (b.world.life if self.ordinary else b.life) <= val
        if signal == "carp_exposed":
            return (key in b.live and not b.live[key].cursor.hidden
                    and any(e["kind"] == signal and e.get("target") == key for e in self.current_events))
        if signal == "deploy_rejected":
            return any(e["kind"] == signal and e.get("operator_id") == uid for e in self.current_events)
        if signal == "blocked":
            if self.ordinary:
                return any(key in holder.manager.blocked for holder in b.blockers.values())
            if hasattr(b, "block_assignments"):
                return key in b.block_assignments
            return key in b.live and b.blocker(b.live[key]) is not None
        if signal in ("enemy_at", "enemy_hp", "enemy_hp_above", "enemy_spawn"):
            if self.ordinary:
                birth = b.world.births.get(key)
                if not birth or birth["frame"] > frame:
                    return False
                if signal == "enemy_spawn":
                    return birth["frame"] == frame
                if not b.alive(key) or key not in b.world.active.get(frame, ()):
                    return False
                if signal == "enemy_at":
                    return _cell(*b.world.positions[frame][key]) == pos
                hp, full = b.states[key].hp, b.world.stats[key]["hp"]
            else:
                if signal == "enemy_spawn":
                    return any(e["kind"] == "spawn" and e.get("target") == key for e in self.current_events)
                unit = b.live.get(key)
                if unit is None or unit.cursor.hidden:
                    return False
                if signal == "enemy_at":
                    return _cell(unit.row, unit.col) == pos
                hp, full = unit.hp, unit.attr("maxHp")
            if hp <= HP_EPSILON or full <= 0:
                return False
            # 两个分支使用同一条当前血线。未出现、已离场或隐藏的敌人不触发任一分支。
            above = hp * 100 > val * full * ONE
            return above if signal == "enemy_hp_above" else not above
        if signal in ("withdrawn", "defeated"):
            kind = "withdraw" if signal == "withdrawn" else "operator_defeated"
            return any(e["kind"] == kind and e.get("operator_id") == uid for e in self.current_events)
        if signal in ("targeted", "released"):
            kinds = LOCKS if signal == "targeted" else ("enemy_spell_release",)
            return any(e["kind"] in kinds and (e.get("target") == uid or e.get("holder") == uid
                       or uid in (e.get("targets") or ()))
                       for e in self.current_events)
        if signal in ("deployed_once", "deployments", "deployment_is"):
            # 成功扣费后才递增。撤回与阵亡不清零，拒绝和排队中的操作均不计。
            counts = b.orders.field.deploy_counts if self.ordinary else b.paid_count
            if signal == "deployment_is":
                return counts.get(uid, 0) == val
            return counts.get(uid, 0) >= (1 if signal == "deployed_once" else val)
        present = uid in (b.orders.placed if self.ordinary else b.operators)
        if signal == "stored_energy":
            count = stored_energy(b, uid) if present else None
            return count is not None and count >= val
        if signal == "not_stunned":
            # 与 reject_stunned 共用当帧判定。技力只表示数值，保持旧轴的触发含义。
            return present and not b.stunned(uid, frame)
        if signal in ("deployable", "deploy_reserve"):
            if present:
                return False
            probe = dict(operator_id=uid, row=pos[0], col=pos[1], frame=frame)
            if self.ordinary:
                overlap = getattr(b, "overlap_at", lambda _: None)(probe)
                field = b.orders.field
                if field.placement_rejection(probe, frame, allow_overlap=overlap is not None) is not None:
                    return False
                return signal == "deployable" or field.dp - field.deployment_cost(uid) >= val
            _, _, cost, _, reason = b.deployment_terms(probe)
            if reason or signal == "deployable":
                return reason is None
            # 和实际部署一样，先付卡费，再扣不超过当前余额的词条费。仅观察，不预支返费或未来收入。
            return max(0, b.dp - cost - getattr(b.scene.recal, "extra_cost", 0)) >= val
        if signal == "absent":
            return not present
        if not present:
            return False
        if signal == "deployed":
            return True
        if signal == "deployed_frames":
            start = b.orders.placed[uid]["frame"] if self.ordinary else b.operators[uid].deployed_frame
            return frame - start >= val
        if signal == "operator_hp":
            if self.ordinary:
                unit = b.units.get(uid)
                return bool(unit and 0 < unit["hp"] * 100 <= val * unit["maximum"])
            a = b.operators[uid]
            return 0 < a.hp * 100 <= val * a.card["panel_attributes"]["maxHp"] * ONE
        if signal == "summon_at":
            if self.ordinary:
                board = getattr(b, "shared_board", None)
                ally = board and board.allies.get(uid)
                host = (ally and ally.handler) or (b if b.uid == uid else None)
            else:
                host = b.operators[uid].handler
            for attr in ("kaltons", "servants"):
                group = getattr(host, attr, None)
                if not group:
                    continue
                if pos in getattr(group, "at", {}):
                    return True
                for token in group.live.values():
                    tile = token.get("placement", {})
                    if (tile.get("row"), tile.get("col")) == pos:
                        return True
            return False
        if signal in ("additional_chant", "familiar_upgrade_ready"):
            board = getattr(b, "shared_board", None)
            ally = board and board.allies.get(uid)
            handler = ally and ally.handler
            return bool(handler and not b.stunned(uid, frame) and getattr(handler, signal, False))
        if signal in ("sp_ready", "sp_full"):
            threshold = "maximum" if signal == "sp_full" else "cost"
            if self.ordinary:
                state = b.external_sp_gauge(frame, uid)
                gauge = state[0] if state else None
            else:
                h = b.operators[uid].handler
                if uid == "char_4141_marcil" and hasattr(h, "mana"):
                    return h.mana >= getattr(h.recovery, threshold)
                gauge = getattr(getattr(h, "gauge", None), "state", None) or getattr(h, "sp", None)
            value = getattr(gauge, threshold, None)
            return value is not None and getattr(gauge, "points", -1) >= value
        raise ValueError(f"未实现的条件 {signal}")

    def _has_room_for_placement(self, b, frame, action, rule):
        """Do not promise the same DP, slot or tile to two simultaneous conditional placements."""
        uid = action["operator_id"]
        tests = rule.get("all", ())
        reserves = [t.get("value", 0) for t in tests if t["type"] in ("deployable","deploy_reserve")
                    and t["actor"] == uid and (t["row"], t["col"]) == (action["row"], action["col"])]
        due = frame + rule.get("delay", 1)
        if not reserves or not self.slots.get(due):
            return True
        # Reuse the actual placement checks without changing the input clock, income or real hand.
        field = copy(b.orders.field)
        field.occupied = field.occupied.copy()
        field.deploy_counts = field.deploy_counts.copy()
        claimed = set(b.orders.placed)
        overlap = getattr(b, "overlap_at", lambda _: None)
        for _, earlier in sorted(self.slots[due], key=lambda p:p[0]):
            actor = earlier.get("operator_id")
            if earlier.get("kind", "deploy") != "deploy" or actor in claimed or actor not in field.initial["cards"]:
                continue
            if field.place_operator(earlier,allow_overlap=overlap(earlier) is not None) is None:
                claimed.add(actor)
        if uid in claimed:
            return False
        probe = dict(action, frame=due)
        return (field.place_operator(probe,allow_overlap=overlap(probe) is not None) is None
                and field.dp >= max(reserves))

    def _can_request_skill(self, b, frame, uid, delay):
        """Do not spend the same ready state twice before a pending cast consumes SP."""
        due = frame + delay
        if self.reserved_buttons.get(uid, -1) >= frame:
            return False
        if any(a.get("kind") == "skill" and a.get("operator_id") == uid
               for _, a in self.slots.get(due, ())):
            return False
        if self.ordinary:
            gauge = b.external_sp_gauge(frame, uid)
            if gauge and gauge[1]:
                return False
            board = getattr(b, "shared_board", None)
            ally = board and board.allies.get(uid)
            ready = getattr(ally.handler if ally else b, "can_request_skill", None)
            if ready and not ready(frame):
                return False
        return True

    def observe(self, b, frame, *, before_input):
        # 零延迟读本帧输入前状态。其余条件等本帧全部按键结束后再看，最早排在下一帧。
        pending = self.waiting[before_input]
        if not pending:
            if not before_input and self.waiting[True]:
                # 玩家输入阶段发生的击杀仍计入下一帧的累计状态。
                self._record(b, frame)
            return False
        self._record(b, frame)
        inserted = False
        for i in pending[:]:
            action = self.actions[i]
            rule = action["when"]
            if frame < rule.get("start", action["frame"]):
                continue
            tests = rule.get("all", rule.get("any"))
            hit = [j for j, t in enumerate(tests) if self._matches(b, frame, t, owner=action.get("operator_id"))]
            rec = self.decisions[i]
            matched = len(hit) == len(tests) or (bool(hit) and "any" in rule)
            if matched and self.ordinary and action.get("kind", "deploy") == "deploy":
                matched = self._has_room_for_placement(b, frame, action, rule)
            uid = action.get("operator_id")
            ready_button = (action.get("kind") == "skill" and any(
                t["type"] in ("sp_ready", "sp_full") and t["actor"] == uid for t in rule.get("all", ())))
            if matched and ready_button:
                matched = self._can_request_skill(b, frame, uid, rule.get("delay", 1))
            stable = rule.get("stable_frames", 1)
            if stable > 1:
                self.streak[i] = self.streak[i] + 1 if matched else 0
                matched = self.streak[i] >= stable
            if matched:
                when = frame + rule.get("delay", 1)
                if ready_button:
                    self.reserved_buttons[uid] = when
                rec.update(status="triggered", observed=frame, matched=hit, frame=when)
                if stable > 1:
                    rec["stable_since"] = frame - stable + 1
            elif frame == rule.get("end"):
                when = action["frame"] if rule.get("fallback") == "frame" else None
                rec.update(status="fallback" if when is not None else "skipped", observed=frame, frame=when)
            else:
                continue
            pending.remove(i)
            if when is not None:
                self.slots[when].append((i, as_fixed(action, when)))
                self.queue[when] = [a for _, a in sorted(self.slots[when], key=lambda pair: pair[0])]
                inserted |= when == frame
        return inserted

    def report(self):
        return [dict(r) for r in self.decisions.values()]
