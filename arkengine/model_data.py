"""Read the simulator's JSON battle parameters with only the Python standard library."""
from functools import lru_cache
from io import BytesIO
import json
import os
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile


MODEL_DIR = Path(__file__).resolve().parents[1] / "mechanics"


class ParameterFile:
    def __init__(self, path):
        self.path = path
        self.archive = ZipFile(BytesIO(path.read_bytes()))
        self.index = self.read("index.json")
        if self.index["format"] != 1:
            raise ValueError(f"未知的仿真参数格式：{path}")

    def read(self, name):
        return json.loads(self.archive.read(name))


@lru_cache(maxsize=12)
def _installed(path, size, modified):
    return ParameterFile(path)


def _parameters(path):
    stat = path.stat()
    return _installed(path, stat.st_size, stat.st_mtime_ns)


class Component:
    """Local component identity used by the existing skill and selector bindings."""
    def __init__(self, owner, row):
        self.assets_file = owner
        self.path_id, kind, properties, script, self.fields = row
        self.type = SimpleNamespace(name=kind)
        self.serialized_type = SimpleNamespace(old_type_hash=bytes.fromhex(properties),
                                               script_id=bytes.fromhex(script))

    def read_typetree(self):
        return self.fields


class ComponentGroup:
    def __init__(self, data):
        self.name = data.get("name", "")
        self.externals = [SimpleNamespace(path=p) for p in data.get("externals", ())]
        self.objects = {row[0]: Component(self, row) for row in data["nodes"]}
        self.root = self.objects.get(data.get("root"))


class ComponentRef:
    def __init__(self, group):
        self.group = group

    def deref(self):
        return self.group().root


class BattleComponents:
    def __init__(self, rows, load):
        self.container = {}
        self._loose = {}
        self.sources = {}
        for pack, record in rows:
            for path, file in record["containers"].items():
                self.container[path] = ComponentRef(lambda p=pack, f=file: load(p, f))
                self.sources[path] = record["source"]
            for file in record.get("loose", ()):
                self._loose[file] = lambda p=pack, f=file: load(p, f)

    @property
    def objects(self):
        return (obj for group in self._loose.values() for obj in group().objects.values())


class ModelData:
    """The stage archive can be replaced independently of operators and combat mechanics."""
    def __init__(self):
        versions = ["V079"] if self.data_version == "V079" else ["V079", self.data_version]
        self._models = [_parameters(MODEL_DIR / f"models-{v}.zip") for v in versions]
        self._stage_paths = [MODEL_DIR / f"stages-{v}.zip" for v in versions]
        extra = os.environ.get("ARKNIGHTS_STAGE_DATA", "")
        self._extra_stages = [Path(p) for p in extra.split(os.pathsep) if p]
        self._stages = None
        self._active_stage = None
        self._cache, self._prefab_data, self._bundles = {}, {}, {}
        self._groups = lru_cache(maxsize=48)(self._load_group)
        classes = {}
        for pack in self._models:
            classes.update(pack.read("scripts.json"))
        self._model_classes = classes
        self._classes = classes
        self.begin_scene()

    def begin_scene(self):
        self.source = dict(self._models[-1].index["source"], files={}, official_prefabs={})
        # Derived prefab values may have emitted nested source records when first decoded.
        # Replay those reads once per scene; the packed files and component groups stay cached.
        self._prefab_data = {}
        self._requested_level = None

    def mount_stage(self, path, stage_id):
        """仅在当前这份表中使用指定地图包，不改变其他预览线程或进程的关卡来源。"""
        path = Path(path).resolve()
        pack = _parameters(path)
        if pack.index.get("kind") != "stage" or stage_id not in pack.index.get("stages", {}):
            raise ValueError(f"所选地图包中没有关卡 {stage_id}")
        if self._stages is not None or self._active_stage is not None:
            raise ValueError("请在开始读取关卡前装载地图包")
        self._extra_stages.append(path)

    def _stage_files(self):
        if self._stages is None:
            paths = [p for p in self._stage_paths if p.is_file()] + self._extra_stages
            stages = [_parameters(path) for path in paths]
            if any(pack.index.get("kind") != "stage" for pack in stages):
                raise ValueError("ARKNIGHTS_STAGE_DATA 需要关卡与敌人参数文件")
            classes = {}
            for pack in stages:
                classes.update(pack.read("scripts.json"))
            self._classes = {**classes, **self._model_classes}
            self._stages = stages
        return self._stages

    def _activate(self, pack):
        if self._active_stage is not pack:
            self._active_stage = pack
            self._requested_level = None
            self._classes = {**pack.read("scripts.json"), **self._model_classes}
            self._prefab_data, self._bundles = {}, {}
        if pack.index["version"] != self.data_version or pack.path.parent != MODEL_DIR:
            self.source["stage_parameters"] = dict(file=pack.path.name, version=pack.index["version"])
        else:
            self.source.pop("stage_parameters", None)

    def select_stage(self, stage_id):
        supplemental = {"crisis_v2_04-01": "arclight", "crisis_v2_05-01": "dimo"}
        if stage_id in supplemental and not any(stage_id in p.index["stages"] for p in
                self._stage_files() if p.path in self._extra_stages):
            archive = MODEL_DIR / f"stages-{supplemental[stage_id]}-V079.zip"
            if archive.is_file():
                pack = _parameters(archive)
                self._activate(pack)
                self._requested_level = pack.index["stages"][stage_id]
                return
        for pack in reversed(self._stage_files()):
            if stage_id in pack.index["stages"]:
                self._activate(pack)
                self._requested_level = pack.index["stages"][stage_id]
                return

    def _select_level(self, file):
        if self._active_stage and self._requested_level == file:
            return self._active_stage
        for pack in reversed(self._stage_files()):
            if file not in pack.index["tables"]:
                continue
            self._activate(pack)
            return pack
        raise ValueError(f"尚未导入关卡 {file}。可从指定版本的资料单独导出这张图。")

    def fixed_timestep(self):
        dt, self.source["time_manager"] = self._models[-1].index["clock"]
        return dt

    def physics_settings(self):
        return self._models[-1].index["physics"]

    def _load_group(self, pack, file):
        data = pack.read(file)
        group = ComponentGroup(data)
        if "flight" in data:
            key, links = data["flight"]
            model = self.flight_model(key)
            for uid, field, param in links:
                group.objects[uid].fields[field] = model[param]
        return group

    def _table_files(self, relative):
        stage = (relative.startswith(("levels/", "bakemuzzledata/enemy/")) or relative in
                 ("excel/stage_table.json", "excel/crisis_v2_table.json", "excel/enemy_handbook_table.json",
                  "excel/story_table.json"))
        packs = self._models
        if stage:
            if relative.startswith("levels/") and not relative.startswith("levels/enemydata/"):
                packs = [self._select_level(relative)]
            elif self._active_stage and relative != "excel/stage_table.json":
                packs = [self._active_stage]
            else:
                packs = self._stage_files()
        matching = [p for p in packs if relative in p.index["tables"]]
        if not matching:
            raise ValueError(f"尚未导入{'关卡或敌人' if stage else '机制'}参数 {relative}")
        return matching

    def file_source(self, relative):
        key = "zh_CN/gamedata/" + relative
        if key not in self.source["files"]:
            self.source["files"][key] = self._table_files(relative)[-1].index["tables"][relative]
        return self.source["files"][key]

    def read(self, relative):
        matching = self._table_files(relative)
        cache_key = (relative, tuple(matching))
        if cache_key not in self._cache:
            value = None
            for pack in matching:
                part = pack.read(relative)
                if value is not None and relative == "excel/stage_table.json":
                    for uid in pack.index["stages"]:
                        if uid in part["stages"]:
                            value["stages"][uid] = part["stages"][uid]
                elif relative in pack.index.get("patches", ()):
                    for path, *replacement in part:
                        parent = value
                        for key in path[:-1]:
                            parent = parent[key]
                        if replacement:
                            parent[path[-1]] = replacement[0]
                        else:
                            del parent[path[-1]]
                else:
                    value = part
            self._cache[cache_key] = value
        origin = matching[-1]
        if relative == "excel/stage_table.json" and self._requested_level and self._active_stage in matching:
            origin = self._active_stage
        self.source["files"]["zh_CN/gamedata/" + relative] = origin.index["tables"][relative]
        return self._cache[cache_key]

    def prefab_root(self, asset):
        packs = self._models
        if asset.startswith("battle/prefabs/enemies/") or "/[uc]tokens/trap_" in asset:
            packs = [self._active_stage] if self._active_stage else self._stage_files()
        for pack in reversed(packs):
            entry = pack.index["roots"].get(asset)
            if entry:
                return entry
        return None

    def device_table(self, name):
        base = self.read(name)
        pack = self._active_stage
        if pack is None or name not in pack.index.get("device_tables", {}):
            return base
        source = pack.index["device_tables"][name]
        if source != self.file_source(name):
            self.source.setdefault("stage_device_files", {})[name] = source
        key = ("devices", pack, name)
        if key not in self._cache:
            self._cache[key] = {**base, **pack.read("devices/" + name)}
        return self._cache[key]

    def battle_bundle(self, member):
        if member not in self._bundles:
            stages = [self._active_stage] if self._active_stage else self._stages or ()
            packs = [*stages, *self._models]
            rows = [(pack, pack.index["bundles"][member]) for pack in packs if member in pack.index["bundles"]]
            if not rows:
                raise ValueError(f"尚未导入计算组件 {member}")
            self._bundles[member] = BattleComponents(rows, self._groups), rows[-1][1]["source"]
        components, source = self._bundles[member]
        return components, source.copy()

    def flight_model(self, key):
        if "flight_models" not in self._cache:
            models = {}
            for pack in self._models:
                models.update(pack.read("projectiles.json"))
            self._cache["flight_models"] = models
        return self._cache["flight_models"][key]

    def skin_data(self, member, skin):
        key = member.split("/")[-1].split(".")[0] + "/" + skin
        for pack in reversed(self._models):
            if key in pack.index["skins"]:
                cache = "skin", key
                if cache not in self._prefab_data:
                    self._prefab_data[cache] = pack.read("skins/" + key + ".json")
                return self._prefab_data[cache]
        raise ValueError(f"尚未收录战斗外观的动作参数 {key}")

    def script_classes(self):
        return self._classes

    @staticmethod
    def spine_events(data):
        return data

    def tile_geometry(self, scene, level):
        packs = [self._active_stage] if self._active_stage else self._stage_files()
        for pack in reversed(packs):
            if level in pack.index["geometry"]:
                rows, source = pack.read("geometry/" + level + ".json")
                return {(r, c): pos for r, c, pos in rows}, source
        raise ValueError(f"尚未导入关卡地块坐标 {level}")
