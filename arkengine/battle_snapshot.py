"""Portable in-memory snapshots at the start of a logic frame."""
from copy import copy
from dataclasses import dataclass
from importlib import import_module
from io import BytesIO
import pickle
from types import ModuleType

from .battle_random import battle_observer
from .model_data import ModelData


class _Writer(pickle.Pickler):
    def persistent_id(self, obj):
        if isinstance(obj, ModelData):
            return "tables"
        if isinstance(obj, dict):
            return self.static_data.get(id(obj))
        return None

    def reducer_override(self, obj):
        if isinstance(obj, ModuleType):
            return import_module, (obj.__name__,)
        return NotImplemented


class _Reader(pickle.Unpickler):
    def persistent_load(self, key):
        if key == "tables":
            return self.tables
        if isinstance(key, tuple) and key[0] == "model_file":
            return self.tables.read(key[1])
        raise pickle.UnpicklingError(key)


@dataclass(frozen=True)
class BattleSnapshot:
    next_frame: int
    stage_id: str
    edition: type
    state: bytes

    def restore(self, tables=None, *, battle_seed=None):
        # Only internal snapshots are transported to workers. Models/archives are reopened locally.
        tables = copy(tables) if tables is not None else self.edition()
        if type(tables) is not self.edition:
            raise ValueError("快照的数据版本与运行入口不符")
        tables.begin_scene()
        tables.select_stage(self.stage_id)
        reader = _Reader(BytesIO(self.state))
        reader.tables = tables
        battle, source, table_state = reader.load()
        tables.source = source
        tables.__dict__.update(table_state)
        old_seed = battle.request.get("battle_random_seed", 0)
        if battle_seed is not None and battle_seed != old_seed:
            group_stream = tables._after_spawn_groups
            if battle.rng.dependent_draws or group_stream is not None and group_stream.dependent_draws:
                raise ValueError("战斗已使用随机值，此快照只能继续原种子")
            # Keep references held by previously deployed handlers and damage receivers.
            battle.rng.rebranch(battle_seed)
            if group_stream is not None and group_stream is not battle.rng:
                group_stream.rebranch(battle_seed)
            tables.battle_seed = battle.request["battle_random_seed"] = battle_seed
            if hasattr(battle, "seed"):
                battle.seed = battle_seed
            if hasattr(battle, "world") and "battle_random_seed" in battle.world.schedule:
                battle.world.schedule["battle_random_seed"] = battle_seed
        return battle


def snapshot(battle):
    tables = battle.tables
    fields = ("battle_seed", "_group_level", "_admitted_actions", "_after_spawn_groups")
    state = {k: getattr(tables, k) for k in fields if hasattr(tables, k)}
    buf = BytesIO()
    writer = _Writer(buf, protocol=pickle.HIGHEST_PROTOCOL)
    files = {"battle/buff_template_data.json", "buff_table.json", "excel/battle_equip_table.json",
             "excel/character_table.json", "excel/skill_table.json"}
    writer.static_data = {id(value): ("model_file", key[0]) for key, value in tables._cache.items()
                          if isinstance(key, tuple) and key[0] in files}
    writer.dump((battle, tables.source, state))
    return BattleSnapshot(battle._next_frame, battle.request["stage_id"], type(tables), buf.getvalue())


def restore(saved, tables=None, *, battle_seed=None):
    """Resume at the first unexecuted tick, optionally branching before the first draw."""
    return saved.restore(tables, battle_seed=battle_seed)


class SnapshotFrames:
    def snapshot(self):
        return snapshot(self)

    restore = staticmethod(restore)


def run_frame_battle(cls, tables, request, *args):
    observer = battle_observer.get()
    if observer is None:
        return cls(tables, request, *args).run()
    return observer.run_battle(cls, tables, request, args)
