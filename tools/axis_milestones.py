"""逐局记录承诺过的战术结果，正式结算依然由关卡执行器给出。"""

from arkengine.damage import HP_EPSILON
from arkengine.ranged_operator_battle import RangedOperatorBattle
from tools.axis_batch import Runner
from tools.axis_native import SHARED


def _frame(n):
    return type(n) is int and n >= 0


def validate(gates, board):
    names = set()
    for gate in gates:
        if not isinstance(gate, dict):
            raise ValueError("每个观察点应为单独的对象")
        name = gate.get("name")
        if not isinstance(name, str) or not name.strip() or name in names:
            raise ValueError("各批观察点须有不同的名称")
        names.add(name)
        if "targets" in gate:
            ids = gate["targets"]
            fields = {"targets", "count", "by"}
            if (not isinstance(ids, list) or not ids or not all(isinstance(k, str) and k for k in ids)
                    or len(set(ids)) != len(ids)):
                raise ValueError(f"{name} 须列出不重复的目标实例")
            for key in ids:
                if key not in board.enemy_choices and not board.dynamic_target(key):
                    raise ValueError(f"{name} 未知敌人实例 {key}")
            count = gate.get("count", len(ids))
            if type(count) is not int or not 1 <= count <= len(ids):
                raise ValueError(f"{name} 击杀阈值超出实例数")
        elif "input" in gate or "event" in gate:
            kind = "input" if "input" in gate else "event"
            fields = {kind, "from", "by"}
            action = gate[kind]
            if (not isinstance(action, dict) or not isinstance(action.get("kind"), str)
                    or not action["kind"].strip()):
                raise ValueError(f"{name} 至少应写清事件或动作种类")
            if kind == "input" and (not action.get("operator_id") or
                                    set(action) - {"operator_id", "kind", "row", "col", "direction", "relay", "servant"}):
                raise ValueError(f"{name} 须写清执行者和动作种类")
            if "blocked_cell" in action:
                cell = action["blocked_cell"]
                if (action["kind"] != "print_effect" or not isinstance(cell, list) or len(cell) != 2
                        or not all(map(_frame, cell)) or tuple(cell) not in board.grid):
                    raise ValueError("blocked_cell 需要拓印生效事件和图内行列")
            if (not _frame(gate.get("from", 0)) or not _frame(gate.get("by", 0))
                    or gate.get("by", gate.get("from", 0)) < gate.get("from", 0)):
                raise ValueError(f"{name} 操作窗口不合法")
        elif "at" in gate and _frame(gate["at"]):
            fields = {"at"}
        else:
            raise ValueError(f"{name} 需要目标组 targets、存活帧 at、事件 event 或输入 input")
        if set(gate) - fields - {"name", "protect"} or not _frame(gate.get("by", 0)):
            raise ValueError(f"{name} 存在未知字段或截止帧错误")
        if type(gate.get("protect", False)) is not bool:
            raise ValueError(f"{name} 的 protect 只能为 true 或 false")


def _match(event, test):
    for k, v in test.items():
        if k == "blocked_cell":
            if not any(list(cell) == v for cell in event.get("blocked", ())):
                return False
        elif k not in event or event[k] != v and not (isinstance(v, list) and tuple(v) == event[k]):
            return False
    return True


def escape_path(world, leak):
    """Compress observed target cells in half-open intervals, keeping tunnel gaps."""
    from arkengine.action_timeline import _cell

    key = leak["instance"]
    birth = world.births.get(key)
    if not birth:
        return []
    spans = []
    for f in range(birth["frame"], leak["frame"]):
        if key not in world.active.get(f, ()):
            continue
        pos = world.positions.get(f, {}).get(key)
        if pos is None:
            continue
        cell = list(_cell(*pos))
        if spans and spans[-1][0] == cell and spans[-1][2] == f:
            spans[-1][2] += 1
        else:
            spans.append([cell, f, f+1])
    return spans


def ordinary_history(report, battle, row):
    """核对普通图受击器和波次结算，单有血量归零或波次放行不能证明是本次击杀。"""
    live = isinstance(battle, RangedOperatorBattle)
    through = row["through_frame"]
    spawns = battle.world.births if live else report.get("spawns")
    born = {k: v["frame"] for k, v in spawns.items() if v["frame"] <= through} if isinstance(spawns, dict) else {}
    exits = {r["instance"]: r["frame"] for r in row["leaks"]}
    released = report.get("scheduler_release_frames")
    hp = next((report[k] for k in ("remaining_hp_q32", "enemy_hp_q32", "hp_q32")
               if isinstance(report.get(k), dict)), {})
    defeated = report.get("defeated")
    recorded = set(defeated) if isinstance(defeated, list) and all(isinstance(k, str) for k in defeated) else None
    deaths = battle.world.receiver.deaths if live else None
    known = isinstance(released, dict) and isinstance(spawns, dict)
    dead, unknown = {}, set()
    for k, birth in born.items():
        if k in exits:
            continue
        f = released.get(k) if known else None
        if deaths is not None:
            killed = k in deaths
        elif recorded is not None:
            killed = k in recorded
        else:
            killed = hp[k] <= HP_EPSILON if k in hp else None
        if killed and _frame(f) and birth <= f <= through and (deaths is None or deaths[k] == f):
            dead[k] = f
        elif killed is not False or f is not None:
            unknown.add(k)
    return dict(born=born, dead=dead, escaped=exits, unknown=unknown, complete=known, live=live)


def observe(gates, row, events, indexed, receipts, *, ordinary=None):
    born, dead, absorbed, escaped = {}, {}, {}, {}
    if ordinary is not None:
        born.update(ordinary["born"])
        dead.update(ordinary["dead"])
        escaped.update(ordinary["escaped"])
    for e in events:
        kind = e.get("kind")
        key = e.get("target", e.get("instance_id"))
        if kind == "spawn":
            born[key] = e["frame"]
        elif kind == "enemy_killed":
            dead[key] = e["frame"]
        elif kind == "soldier_absorbed":
            absorbed[e["source"]] = (e["frame"], key)
        elif kind == "enemy_escaped":
            escaped[key] = e["frame"]
    out = {}
    for g in gates:
        deadline = g.get("by", row["through_frame"])
        if "at" in g:
            f = g["at"]
            # 失守恰好在 F 当帧不算已守完 F。提前完整获胜则视为已守住。
            reached = (row["through_frame"] >= f or row["outcome"] == "win")
            safe = reached and not any(x["frame"] <= f for x in row["leaks"])
            if row["outcome"] == "loss" and row["through_frame"] <= f:
                safe = False
            out[g["name"]] = dict(met=safe, through=f)
        elif "event" in g:
            # 只作回放验收，不把选靶或结算的内部字段开放给玩家输入。
            found = [e["frame"] for e in events if e.get("kind") == g["event"]["kind"]
                     and g.get("from", 0) <= e["frame"] <= deadline and _match(e, g["event"])]
            out[g["name"]] = dict(met=bool(found), frames=found)
        elif "targets" in g:
            status = {}
            for k in g["targets"]:
                if k in absorbed and absorbed[k][0] <= deadline:
                    status[k] = dict(state="absorbed", frame=absorbed[k][0], by=absorbed[k][1])
                elif k in dead and dead[k] <= deadline:
                    status[k] = dict(state="killed", frame=dead[k])
                elif k in escaped and escaped[k] <= deadline:
                    status[k] = dict(state="escaped", frame=escaped[k])
                elif ordinary is not None and (k not in born or born[k] <= deadline) and (
                        k in ordinary["unknown"] or not ordinary["complete"]):
                    status[k] = dict(state="unknown")
                elif k in born and born[k] <= deadline:
                    status[k] = dict(state="alive", birth=born[k])
                else:
                    status[k] = dict(state="not_seen")
            n = sum(x["state"] == "killed" for x in status.values())
            pending = sum(x["state"] == "unknown" for x in status.values())
            needed = g.get("count", len(status))
            met = None if n < needed <= n + pending else n >= needed
            out[g["name"]] = dict(met=met, killed=n, targets=status)
        else:
            results = []
            for i, action in indexed:
                if (g.get("from", 0) <= action["frame"] <= deadline and
                        all(action.get(k, "deploy" if k == "kind" else None) == v for k, v in g["input"].items())):
                    results.append(dict(frame=action["frame"], index=i, receipt=receipts.get(i)))
            met = any(x["receipt"] == "已执行" for x in results)
            if not met and any(x["receipt"] in (None, "未确认") for x in results):
                met = None
            out[g["name"]] = dict(met=met, inputs=results)
    return out


class StudyRunner(Runner):
    def __init__(self, request, milestones, *, digest=False, pack=None):
        super().__init__(request, pack)
        self.milestones = milestones
        self.settings.digest = digest

    def details(self, row, report, battle, scope):
        details = super().details(row, report, battle, scope)
        if row["outcome"] == "error" or details is None:
            return
        events = report["events"]
        indexed, receipts = details
        ordinary = None
        if self.request["stage_id"] not in SHARED:
            ordinary = ordinary_history(report, battle, row)
            row["instance_history"] = dict(source="receiver" if ordinary["live"] else "scheduler",
                                           complete=ordinary["complete"] and not ordinary["unknown"],
                                           unknown=sorted(ordinary["unknown"]))
        if self.settings.digest:
            from .axis_decisions import field_evidence
            row["field"]=field_evidence(events,indexed,receipts,scope)
            if ordinary and ordinary["live"] and row.get("first_leak"):
                path = escape_path(battle.world, row["first_leak"])
                if path:
                    row["field"]["escape_path"] = dict(target=row["first_leak"]["instance"], spans=path)
                    from arkengine.action_timeline import _cell
                    for cycle in row["field"].get("magazines", ()):
                        for shot in cycle["shots"]:
                            points = battle.world.positions.get(shot["frame"], {})
                            shot["cells"] = {k: list(_cell(*points[k])) for k in shot["targets"] if k in points}
            # 仅给完整取证报告补充已进场名单。估计到门时间不参与结算。
            row["born_at"] = (ordinary["born"] if ordinary is not None else
                              {e["target"]:e["frame"] for e in events if e["kind"]=="spawn" and e.get("target")})
            row["absorbed_at"] = {e["source"]:e["frame"] for e in events
                                  if e["kind"]=="soldier_absorbed" and e.get("source")}
        row["gates"] = observe(self.milestones, row, events, indexed, receipts, ordinary=ordinary)
        # 只用本局已记录的实例击杀帧回看某个画面，不把预计到格或未来的血量给条件策略。
        absorbed = {e["source"] for e in events if e.get("kind") == "soldier_absorbed"}
        row["killed_at"] = {e["target"]: e["frame"] for e in events if e.get("kind") == "enemy_killed"
                            and e.get("target") and e["target"] not in absorbed
                            and getattr(getattr(battle, "enemies", {}).get(e["target"]), "objective", True)}
        if ordinary is not None:
            row["killed_at"].update(ordinary["dead"])
        row["last_dp"] = report.get("dp")
