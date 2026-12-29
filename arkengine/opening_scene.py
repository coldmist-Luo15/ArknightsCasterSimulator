"""Stage state and component bindings shared by the simulator and offline importer."""

from dataclasses import dataclass
from copy import copy
from typing import TYPE_CHECKING
from .model_data import ModelData

if TYPE_CHECKING:
    from .recal_scene import RecalRules


INDEX_SHA256 = "120a1e5d17aa2f3654247581b317429ff0da55027f3bf624460e4db6881b3e74"
COMMIT = "7e560050b03c34661db1d322d008733072352b2a"
VERSION = "[CN UPDATE] Client:2.7.91 Data:26-11-13-06-37-23-89286612"
PREFAB_ROOTS_SHA256 = "c68415e7e2e458da598985b4382935acb3d89c794119c56d5b9b86ccce640a26"
CATALOG_SHA256 = "fbcc848ed5900ee3e486d68e12d2ee788f37eb02f4e4af23a800afc71e163868"
TIME_SETTINGS_SHA256 = "bd2717e42be5e9c7e0a83c8337ee551778c58737a0ca03a24f10bffdbf8bc3f9"


class SceneTables:
    """Battle state and component queries shared by replay and source import."""

    battle_seed = 0
    data_version = "V079"
    script_asset_sha256 = "3a9143ed23de6c0101d81c34540076bec1001b79fb944d8186f4122a18f68f91"
    _group_level = None
    _after_spawn_groups = None

    def for_combat(self, seed):
        # A replay may rebuild its wave queue. Isolate its initial random state
        # from other requests while sharing the immutable tables and bundle caches.
        scene = copy(self)
        scene.battle_seed = seed
        scene._group_level = scene._after_spawn_groups = None
        return scene

    def admit_combat_actions(self, level):
        from .battle_random import BattleRandom
        from .opening_spawns import select_combat_actions
        if self._group_level is level:
            return self._admitted_actions, self._after_spawn_groups.draws
        stream = BattleRandom(self.battle_seed)
        self._admitted_actions = select_combat_actions(level, stream)
        self._group_level = level
        self._after_spawn_groups = stream
        return self._admitted_actions, stream.draws

    def combat_random(self, seed):
        from .battle_random import BattleRandom
        if self._after_spawn_groups is None or seed != self.battle_seed:
            return BattleRandom(seed)
        stream = copy(self._after_spawn_groups)
        stream.values = stream.values.copy()
        return stream

    def placement(self, key):
        """Read slot count and placement conditions on the official hot-update prefab."""
        category = "characters" if key.startswith("char_") else "[uc]tokens"
        fields = ("_occupiedRemainingCharacterCnt", "_buildCondition", "_rewriteTileOptions",
                  "_rewriteTileHeightTypeOnMode", "_rewriteTileHeightTypeOnModeBySelf", "_hideTileOptions")
        return self._component_fields(category, key, fields)

    def device_table(self, name):
        return self.read(name)

    def enemy_steering(self, prefab_key):
        """Read the enemy's own steering component from the matching release bundle."""
        fields = ("_steeringFactor", "_maxSteeringForce", "_halfBodyWidth")
        return self._component_fields("enemies", prefab_key, fields)

    def enemy_birth(self, prefab_key):
        fields = ("_delayToBorn", "_onlyDelayToBornOnTileStart", "_idleWhenBorn")
        return self._component_fields("enemies", prefab_key, fields, "enemy_birth_prefabs")

    def enemy_circle(self, prefab_key):
        fields = ("m_Radius", "m_Offset", "m_Enabled", "m_IsTrigger")
        shape = self._component_fields("enemies", prefab_key, fields, "enemy_circle_prefabs",
                                       component_type="CircleCollider2D")
        if (not shape["m_Enabled"] or not shape["m_IsTrigger"] or any(shape["m_Offset"].values())
                or shape["m_Radius"] <= 0):
            raise ValueError(f"{prefab_key} 的根碰撞体不是受支持的居中触发圆")
        return shape["m_Radius"]

    def mystic_attack(self, key):
        return self._component_fields("characters", key, ("_chargeAnimKey", "_timeMode", "_resetCdStrategy",
                                      "_waitForAttackEvent", "_projectileKey", "_mountPointType",
                                      "_useMountGroup", "_projectileDestination"), "mystic_attack_prefabs",
                                      children=("Modes", "Default", "Body", "Attack"))

    def character_birth(self, key):
        return self._component_fields("characters", key, ("_useRealBornTimeFromAnim", "m_overrideBornTime"),
                                      "character_birth_prefabs")

    def mystic_storage(self, key):
        attack = self._component_fields("characters", key, ("_chargeAbility", "_useChargeableGroup"),
                                        "mystic_storage_binding", children=("Modes", "Default", "Body", "Attack"))
        storage = self._component_fields("characters", key, ("_maxChargeTimes", "_maxExChargeTimes",
                                         "_forceExCharge", "_projectileKey", "_exProjectileKey",
                                         "_mountPointForProjectiles", "_exMounts"),
                                         "mystic_storage_prefabs",
                                         children=("Trait", "ChargeAttackGroup", "ExChargeAttackDefault"))
        target = self.source["mystic_storage_prefabs"][key]["component_path_id"]
        if attack["_useChargeableGroup"] or attack["_chargeAbility"] != dict(m_FileID=0, m_PathID=target):
            raise ValueError("默认普攻未绑定当前储能组件")
        return storage

    def _component_fields(self, category, key, fields, ledger="official_prefabs", component_type="MonoBehaviour",
                          children=()):
        cache_key = (category, key, fields, component_type, children)
        if cache_key in self._prefab_data:
            data, evidence = self._prefab_data[cache_key]
            self.source.setdefault(ledger, {})[key] = evidence
            return data
        entry = self.prefab_root(f"battle/prefabs/{category}/{key}")
        if entry is None:
            raise ValueError(f"官方对象索引未收录 {category}/{key}")
        assets, evidence = self.battle_bundle(entry["bundle"])
        if hasattr(assets, "sources"):
            evidence = assets.sources[entry["container_path"]].copy()
        if entry["source_archive"] != evidence["archive"]:
            raise ValueError("对象索引与官方目录指向不同资源包")
        data, component = _read_fields(assets, entry, fields, component_type, children)
        evidence.update(container=entry["container_path"], root_path_id=entry["root_path_id"],
                        component_path_id=component)
        self._prefab_data[cache_key] = (data, evidence)
        self.source.setdefault(ledger, {})[key] = evidence
        return data


class PinnedTables(ModelData, SceneTables):
    """Standalone V079 rules. An explicit source snapshot requests the legacy reader."""

    def __new__(cls, snapshot=None):
        if snapshot is not None:
            from tools.package_inputs import PackageTables
            return PackageTables(snapshot)
        return super().__new__(cls)

    def __init__(self, snapshot=None):
        super().__init__()


def _read_fields(env, entry, keys, component_type="MonoBehaviour", children=()):
    roots = [ref for path, ref in env.container.items()
             if path.casefold() == entry["container_path"].casefold()]
    if len(roots) != 1:
        raise ValueError(f"部署对象容器内的路径不唯一 {entry['container_path']}")
    root = roots[0].deref()
    if root.path_id != entry["root_path_id"] or root.type.name != "GameObject":
        raise ValueError("部署对象根 ID 或类型不符")
    for name in children:
        objects = root.assets_file.objects
        components = [objects[ref["component"]["m_PathID"]] for ref in root.read_typetree()["m_Component"]]
        transform, = [obj.read_typetree() for obj in components if obj.type.name == "Transform"]
        matches = []
        for ref in transform["m_Children"]:
            child_transform = objects[ref["m_PathID"]].read_typetree()
            child = objects[child_transform["m_GameObject"]["m_PathID"]]
            if child.read_typetree()["m_Name"] == name:
                matches.append(child)
        if len(matches) != 1:
            raise ValueError(f"官方对象中 {name} 子节点缺失或不唯一")
        root = matches[0]
    if component_type == "GameObject":
        data = root.read_typetree()
        return {k: data[k] for k in keys}, root.path_id
    found = []
    for ref in root.read_typetree()["m_Component"]:
        pointer = ref["component"]
        if pointer["m_FileID"] != 0:
            continue
        target = root.assets_file.objects[pointer["m_PathID"]]
        if target.type.name == "Transform" and component_type == "CircleCollider2D":
            scale = target.read_typetree()["m_LocalScale"]
            if scale["x"] != 1 or scale["y"] != 1:
                raise ValueError("根碰撞体有额外缩放")
        if target.type.name != component_type:
            continue
        fields = target.read_typetree()
        if keys[0] in fields:
            found.append(({k: fields[k] for k in keys if k in fields}, target.path_id))
    if len(found) != 1:
        raise ValueError(f"对象 {entry['container_path']} 的 {keys[0]} 组件缺失或不唯一")
    return found[0]


def ordinary_fragment_anchor(tables, stage_id):
    from .opening_spawns import first_fragment_action_frame

    stage = tables.read("excel/stage_table.json")["stages"].get(stage_id)
    if stage is None:
        return None
    if hasattr(tables, "select_stage"):
        tables.select_stage(stage_id)
    level = tables.read("levels/" + stage["levelId"].lower() + ".json")
    return first_fragment_action_frame(level, tables.fixed_timestep())


@dataclass
class OpeningScene:
    stage: dict
    level: dict
    enemies: dict
    predefines: list
    device_skills: dict
    predefine_slot_costs: dict
    source: dict
    recal: "RecalRules | None" = None

    def enemy_level(self, enemy):
        """DB rows overlay a newly allocated EnemyData whose levelType starts at NORMAL."""
        field = self.enemies[enemy]["levelType"]
        return field["m_value"] if field["m_defined"] else "NORMAL"

    def tile(self, row, col):
        """Game row 0 is the bottom row. map[0] is the top row."""
        data = self.level["mapData"]
        grid = data["map"]
        if (type(row) is not int or type(col) is not int or not 0 <= row < len(grid)
                or not 0 <= col < len(grid[0])):
            raise ValueError(f"地图坐标越界或不是整数 ({row}, {col})")
        return data["tiles"][grid[len(grid) - 1 - row][col]]


def _enemy_level_row(database, key, level):
    """Overlay defined fields in order, keeping explicit zero/false values and the pinned base intact."""
    entries = database.get(key, ())
    if type(level) is not int or not 0 <= level < len(entries):
        raise ValueError(f"敌人等级行缺失 {key} Lv{level}")
    def overlay(base, patch):
        if patch is None:
            return base
        if isinstance(patch, dict):
            if "m_defined" in patch:
                return patch if patch["m_defined"] else base
            result = dict(base or {})
            for field, value in patch.items():
                result[field] = overlay(result.get(field), value)
            return result
        return patch
    data = None
    for index in range(level+1):
        matches = [r for r in entries if r["level"] == index]
        if len(matches) != 1:
            raise ValueError(f"敌人等级行不唯一或缺失 {key} Lv{index}")
        patch = matches[0]["enemyData"]
        data = patch if index == 0 else overlay(data, patch)
    return data


def _enemy_rows(level, tables, *, allow_talent_override=False):
    if level["enemies"]:
        raise ValueError("尚未实现关卡内联敌人数据")
    refs = level["enemyDbRefs"] or []
    if not refs:
        return {}
    database = {entry["Key"]: entry["Value"] for entry in
                tables.read("levels/enemydata/enemy_database.json")["enemies"]}
    enemies = {}
    for ref in refs:
        key = ref["id"]
        overrides = ref["overwrittenData"]
        if (ref["useDb"] is not True or (overrides is not None and not allow_talent_override)
                or key in enemies):
            raise ValueError(f"尚未支持敌人行的覆盖或重复引用 {key}")
        data = _enemy_level_row(database, key, ref["level"])
        if overrides is not None:
            def defined(value):
                if isinstance(value, dict):
                    return value.get("m_defined") if "m_defined" in value else any(defined(v) for v in value.values())
                return value is not None
            if any(defined(v) for k,v in overrides.items() if k != "talentBlackboard"):
                raise ValueError(f"此关敌人的附加覆盖尚未接入 {key}")
            merged = {row["key"]: row for row in data.get("talentBlackboard") or ()}
            merged.update((row["key"], row) for row in overrides.get("talentBlackboard") or ())
            data = dict(data, talentBlackboard=list(merged.values()))
        enemies[key] = data
    return enemies


def _opening_predefines(scene, tables):
    group = scene.level["predefines"] or {}
    if group.get("characterCards") or group.get("tokenCards"):
        from .recal_scene import ORIGINAL_H5, attach_original_h5_cards
        if scene.stage.get("stageId") == ORIGINAL_H5:
            return attach_original_h5_cards(scene,tables)
        raise ValueError("尚未实现关卡预置手牌")
    for category in ("characterInsts", "tokenInsts"):
        for i, unit in enumerate(group.get(category) or []):
            if unit["hidden"]:
                continue
            if any(unit.get(k) for k in ("overrideSkillBlackboard", "overrideTalents", "tmplId", "uniEquipIds")):
                raise ValueError("尚未实现预置单位的技能覆盖、天赋覆盖、模板或模组")
            scene.tile(**unit["position"])
            scene.predefines.append(unit)
            key = unit["inst"]["characterKey"]
            identity = unit["alias"] or f"{category}[{i}]"
            if identity in scene.predefine_slot_costs:
                raise ValueError(f"预置单位标识冲突 {identity}")
            scene.predefine_slot_costs[identity] = tables.placement(key)["_occupiedRemainingCharacterCnt"]
            skills = tables.device_table("excel/character_table.json")[key]["skills"]
            if not skills:
                continue
            index, rank = unit["skillIndex"], unit["mainSkillLvl"]
            if not 0 <= index < len(skills):
                raise ValueError(f"预置单位技能序号未支持 {key} {index}")
            skill_id = skills[index]["skillId"]
            levels = tables.device_table("excel/skill_table.json")[skill_id]["levels"]
            if not 1 <= rank <= len(levels):
                raise ValueError(f"预置单位技能等级无效 {key} {rank}")
            scene.device_skills[identity] = levels[rank - 1]


def load_opening_scene(snapshot=None, *, stage_id, tables=None, recal_rune_ids=None):
    tables = tables if tables is not None else PinnedTables(snapshot)
    if recal_rune_ids is not None:
        from .recal_scene import load_recal_scene
        return load_recal_scene(tables, stage_id, recal_rune_ids)
    tables.begin_scene()
    if hasattr(tables, "select_stage"):
        tables.select_stage(stage_id)
    stage = tables.read("excel/stage_table.json")["stages"].get(stage_id)
    if stage is None or stage["difficulty"] != "NORMAL":
        raise ValueError(f"需要已收录的普通难度关卡 ID，收到 {stage_id}")
    level = tables.read("levels/" + stage["levelId"].lower() + ".json")
    if (any(r["difficultyMask"] != "FOUR_STAR" for r in level["runes"] or [])
            or level["optionalRunes"] or level["globalBuffs"]):
        raise ValueError("尚未解析影响普通关开局的符文、可选词条或全局状态")
    grid, tiles = level["mapData"]["map"], level["mapData"]["tiles"]
    if (not grid or not grid[0] or any(len(row) != len(grid[0]) for row in grid)
            or any(type(i) is not int or not 0 <= i < len(tiles) for row in grid for i in row)):
        raise ValueError("地图格网或地块索引无效")
    scene = OpeningScene(stage, level, _enemy_rows(level, tables), [], {}, {}, tables.source)
    _opening_predefines(scene, tables)
    for wave in level["waves"]:
        for fragment in wave["fragments"]:
            for action in fragment["actions"]:
                if action["actionType"] == "SPAWN":
                    route = action["routeIndex"]
                    if type(route) is not int or not 0 <= route < len(level["routes"]):
                        raise ValueError(f"出兵行引用无效路线 {route}")
                    if action["key"] not in scene.enemies:
                        raise ValueError(f"出兵行引用未知敌人 {action['key']}")
    return scene


def __getattr__(name):
    # Historical package-audit scripts import these names from opening_scene.
    if name in ("DEFAULT_SNAPSHOT", "load_unity_data", "bundle_environment", "PackageTables"):
        from tools import package_inputs
        return getattr(package_inputs, name)
    raise AttributeError(name)
