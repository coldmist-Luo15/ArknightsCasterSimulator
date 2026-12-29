"""调轴用的编队草稿。原生请求沿用执行器的干员和装备表。"""
from copy import deepcopy
from functools import cache

from arkengine.caster_catalog import caster_loadout_options, resolve_caster_loadout
from arkengine.deployment import redeploy_frames
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables
from arkengine.v080_tables import V080Tables
from arkengine.volley_damage import _raw_f32
from tools.axis_document import FORMAT, MORPH, number


@cache
def roster_catalog():
    options = caster_loadout_options(PinnedTables())
    options[MORPH] = caster_loadout_options(V080Tables())[MORPH]
    return options


PROGRESS = ("elite", "level", "potential", "skill_level", "module_level")
EXTERNAL_NUMBERS = ("cost", "refund", "redeploy_frames", "skill_cooldown_frames")


def external_defaults(uid):
    tables = V080Tables() if uid == MORPH else PinnedTables()
    first_skill = next(iter(roster_catalog()[uid]["skills"]), None)
    card = resolve_caster_loadout(tables, uid, skill=first_skill)
    stats = card["panel_attributes"]
    cost = int(stats["cost"])
    return dict(cost=cost, refund=cost//2, redeploy_frames=redeploy_frames(
        _raw_f32(stats["respawnTime"]), int(tables.fixed_timestep()*ONE)))


class Roster:
    def __init__(self, data, board):
        self.data = deepcopy(data)
        self.board = board
        self.external = data.get("format") == FORMAT
        self.ids = ([uid for uid, u in data["units"].items() if u["kind"] == "operator"]
                    if self.external else list(board.squad_ids))

    def record(self, uid):
        return self.data["units"][uid] if self.external else self.data["squad"][self.ids.index(uid)]

    def name(self, uid):
        return self.record(uid)["name"] if self.external else self.board.names.get(uid, roster_catalog().get(uid, {}).get("name", uid))

    def loadout(self, uid, values):
        tables = V080Tables() if uid == MORPH and self.board.t.data_version != "V080" else self.board.t
        keys = ("skill", "module", *PROGRESS)
        return resolve_caster_loadout(tables, uid, **{k: values[k] for k in keys if k in values})

    def put(self, uid, values, *, new=False):
        if not uid or not uid.strip():
            raise ValueError("需要单位 ID")
        if new and (uid in self.ids or self.external and uid in self.data["units"]):
            raise ValueError("这名干员或单位 ID 已存在")
        if not new and uid not in self.ids:
            raise ValueError("该干员不在编队中")
        if self.external:
            unit = {} if new else dict(self.record(uid))
            name = values.get("name", "").strip()
            if not name or any(self.name(k) == name for k in self.ids if k != uid):
                raise ValueError("请填写唯一的干员名")
            terrain = values.get("terrain", ["high"])
            if not terrain or any(t not in ("high", "ground", "all") for t in terrain):
                raise ValueError("请选择可部署地形")
            unit.update(kind="operator", name=name, terrain=terrain)
            for k in EXTERNAL_NUMBERS:
                if values.get(k) is None:
                    unit.pop(k, None)
                else:
                    unit[k] = number(values[k], k)
            self.data["units"][uid] = unit
        else:
            limit = getattr(getattr(self.board.scene, "recal", None), "squad_limit", None)
            if new and limit is not None and len(self.ids) >= limit:
                raise ValueError(f"本关编队上限为 {limit} 人，请先移出一人")
            card = self.loadout(uid, values)
            unit = {} if new else dict(self.record(uid))
            if "operator" not in unit:
                unit["operator_id"] = uid
            unit.update({k: card[k] for k in ("skill", "module", *PROGRESS)})
            if new:
                self.data["squad"].append(unit)
            else:
                self.data["squad"][self.ids.index(uid)] = unit
        if new:
            self.ids.append(uid)

    def remove(self, uid):
        index = self.ids.index(uid)
        keys = {uid}
        if self.external:
            units = self.data["units"]
            keys.update(k for k, row in units.items() if row.get("owner") == uid)
            for k in keys:
                del units[k]
            # Instance IDs may be reused after a removal. Follow each spawn in event order.
            removed_instances = set(keys)
            for event in sorted(self.data.get("frames", []), key=lambda e: e["frame"]):
                if "remove" in event:
                    event["remove"] = [k for k in event["remove"] if k not in removed_instances]
                if "spawn" in event:
                    for spawn in event["spawn"]:
                        key = spawn.get("id", spawn["unit"])
                        if spawn["unit"] in keys:
                            removed_instances.add(key)
                        else:
                            removed_instances.discard(key)
                    event["spawn"] = [s for s in event["spawn"] if s["unit"] not in keys]
                for field in ("ready", "not_ready"):
                    if field in event:
                        event[field] = [k for k in event[field] if k not in keys]
                if "redeploy_ready_at" in event:
                    event["redeploy_ready_at"] = {k:v for k,v in event["redeploy_ready_at"].items() if k not in keys}
        else:
            self.data["squad"].pop(index)
        self.ids.pop(index)
        def uses_removed(action):
            rule = action.get("when", {})
            return action.get("operator_id") in keys or any(
                s.get("actor") in keys for s in rule.get("all", rule.get("any", ())))
        self.data["actions"] = [a for a in self.data["actions"] if not uses_removed(a)]
