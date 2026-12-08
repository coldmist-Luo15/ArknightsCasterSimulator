"""Read verified player files for offline model export and native-reference checks."""
from collections import defaultdict
from functools import lru_cache
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys
import zipfile

from arkengine.opening_scene import (CATALOG_SHA256, COMMIT, INDEX_SHA256, PREFAB_ROOTS_SHA256,
                                     TIME_SETTINGS_SHA256, VERSION, SceneTables)
from arkengine.runtime_data import DATA_ROOT


if sys.platform=="win32" and sys.version_info[:2]==(3,14):
    # Select both Python fallbacks before UnityPy imports its native type-tree node class.
    sys.modules.setdefault("UnityPy.UnityPyBoost",None)


DEFAULT_SNAPSHOT = DATA_ROOT / "runs/2026-11-18-cn2791-gamedata"


class PackageTables(SceneTables):
    """Verified V079 authoring inputs, for importing or auditing archived game data."""
    @property
    def player_archive(self):
        path = self.root.parent / "2026-11-18-core-cn2791/client.apk"
        return path if path.is_file() else path.with_name("runtime-members.zip")

    def __init__(self, snapshot=DEFAULT_SNAPSHOT):
        self.root = Path(snapshot)
        try:
            manifest = json.loads((self.root / "manifest.json").read_bytes())
        except FileNotFoundError as exc:
            raise FileNotFoundError("请先运行 python -m tools.prepare_data --source-cache 准备 V079 取证数据") from exc
        self.public_assets = manifest.get("asset_delivery") == "official_single"
        index = (self.root / "files.jsonl").read_bytes()
        if (manifest["commit"] != COMMIT or manifest["version_label_in_commit"] != VERSION
                or manifest["index"]["sha256"] != INDEX_SHA256
                or hashlib.sha256(index).hexdigest() != INDEX_SHA256):
            raise ValueError("配置提交、资源版本或逐文件哈希索引与锁定版本不符")
        self._entries = {entry["path"]: entry for entry in map(json.loads, index.splitlines())}
        self._cache = {}
        self._prefab_data = {}
        self._prefab_roots = {}
        self._source_name = manifest["source"]
        self.begin_scene()

    def begin_scene(self):
        """Start a fresh read ledger while reusing verified immutable input bytes."""
        self.source = dict(server="zh_CN", source=self._source_name, commit=COMMIT,
                           version_label=VERSION, index_sha256=INDEX_SHA256, files={}, official_prefabs={})

    def read(self, relative):
        path = "zh_CN/gamedata/" + relative
        entry = self._entries.get(path)
        if entry is None:
            raise ValueError(f"锁定版本未收录文件 {path}")
        if relative not in self._cache:
            data = (self.root / path).read_bytes()
            if len(data) != entry["bytes"] or hashlib.sha256(data).hexdigest() != entry["sha256"]:
                raise ValueError(f"文件大小或 SHA-256 不匹配 {path}")
            self._cache[relative] = json.loads(data)
        self.source["files"][path] = dict(sha256=entry["sha256"], bytes=entry["bytes"])
        return self._cache[relative]

    def file_source(self, relative):
        path = "zh_CN/gamedata/" + relative
        entry = self._entries[path]
        return self.source["files"].setdefault(path, dict(sha256=entry["sha256"], bytes=entry["bytes"]))

    def fixed_timestep(self):
        member = "assets/bin/Data/globalgamemanagers"
        if member not in self._cache:
            path = self.root.parent / "2026-11-18-cn2791-base-index/extracted" / member
            raw = path.read_bytes()
            if hashlib.sha256(raw).hexdigest() != TIME_SETTINGS_SHA256:
                raise ValueError("基础包时间设置 SHA-256 不符")
            manager, = [obj for obj in load_unity_data(raw).objects if obj.type.name == "TimeManager"]
            self._cache[member] = manager.path_id, manager.read_typetree()["Fixed Timestep"]
        path_id, seconds = self._cache[member]
        self.source["time_manager"] = dict(member=member, path_id=path_id, sha256=TIME_SETTINGS_SHA256)
        return seconds

    def verified_bundle(self, member):
        release = self.root.parent / "2026-11-18-core-cn2791"
        if not hasattr(self, "_catalog"):
            catalog = (release / "hot_update_list.json").read_bytes()
            if hashlib.sha256(catalog).hexdigest() != CATALOG_SHA256:
                raise ValueError("官方热更目录 SHA-256 不符")
            self._catalog = {row["name"]: row for row in json.loads(catalog)["abInfos"]}
        entry = self._catalog[member]
        single = str(PurePosixPath(member).with_suffix("")).replace("/", "_").replace("#", "__")
        archive_name = (entry.get("pid") or single) + ".dat"
        if self.public_assets:
            from arkengine.public_assets import fetch_bundle
            archive_name = single + ".dat"
            dest = release / "hot-update" / archive_name
            if not dest.is_file():
                if not getattr(self, "allow_download", True):
                    raise FileNotFoundError(f"指定的本地资料缺少 {member}")
                try:
                    fetch_bundle(member, entry, dest)
                except PermissionError:
                    # On Windows a worker can publish and open the file while
                    # another worker is still trying to replace it.
                    if not dest.is_file():
                        raise
        with zipfile.ZipFile(release / "hot-update" / archive_name) as archive:
            raw = archive.read(member)
        if len(raw) != entry["abSize"] or hashlib.md5(raw).hexdigest() != entry["md5"]:
            raise ValueError(f"官方模板包长度或 MD5 不符 {member}")
        return raw, dict(archive=archive_name, member=member, sha256=hashlib.sha256(raw).hexdigest(),
                         official_md5=entry["md5"], catalog_sha256=CATALOG_SHA256)

    def prefab_root(self, asset):
        if self.public_assets:
            if not self._prefab_roots:
                raw = (self.root / "zh_CN/resource_manifest_idx.json").read_bytes()
                if hashlib.sha256(raw).hexdigest() != self._entries["zh_CN/resource_manifest_idx.json"]["sha256"]:
                    raise ValueError(f"资源定位表与 {self.data_version} 索引不符")
                resource = json.loads(raw)
                bundles = resource["bundles"]
                self._prefab_roots.update((r["assetName"], (bundles[r["bundleIndex"]]["name"], r["path"]))
                                          for r in resource["assetToBundleList"]
                                          if r["assetName"].startswith("battle/prefabs/"))
            if asset not in self._prefab_roots:
                return None
            key = ("public_prefab_root", asset)
            if key not in self._prefab_data:
                member, path = self._prefab_roots[asset]
                raw, source = self.verified_bundle(member)
                obj = bundle_environment(raw).container[path].deref()
                self._prefab_data[key] = dict(bundle=member, container_path=path, root_path_id=obj.path_id,
                                              source_archive=source["archive"])
            return self._prefab_data[key]
        if not self._prefab_roots:
            data = (self.root / "official-prefab-roots.jsonl").read_bytes()
            if hashlib.sha256(data).hexdigest() != PREFAB_ROOTS_SHA256:
                raise ValueError("官方资源定位索引 SHA-256 不符")
            entries = map(json.loads, data.splitlines())
            self._prefab_roots.update((e["asset"], e) for e in entries)
        return self._prefab_roots.get(asset)

    def battle_bundle(self, member):
        raw, source = self.verified_bundle(member)
        return bundle_environment(raw), source

    def physics_settings(self):
        return package_physics(self)

    def flight_model(self, key):
        from tools.package_flight import compile_flight
        cache = ("flight", key)
        if cache not in self._prefab_data:
            self._prefab_data[cache] = compile_flight(self, key)
        return self._prefab_data[cache]

    def script_classes(self):
        return _script_classes(self)

    def skin_data(self, member, skin):
        from tools.package_animation import decode_skin
        return decode_skin(self, member, skin)

    def spine_events(self, data):
        from tools.package_animation import read_spine_events
        return read_spine_events(data)

    def tile_geometry(self, scene, level):
        return _tile_geometry(self, scene, level)


def load_unity_data(raw, **options):
    import UnityPy
    from UnityPy.helpers import TypeTreeHelper

    # The native type-tree reader can corrupt references during GC on CPython 3.14 for Windows.
    if sys.platform=="win32" and sys.version_info[:2]==(3,14):
        TypeTreeHelper.read_typetree_boost=None
    return UnityPy.load(raw, **options)


@lru_cache(maxsize=6)
def bundle_environment(raw):
    """Share read-only parsed Unity bundles across lookups of identical verified bytes."""
    from fsspec.implementations.memory import MemoryFileSystem
    from UnityPy.enums import CompressionFlags
    from UnityPy.helpers import CompressionHelper
    from tools.vendor.lz4ak import decompress_lz4ak

    CompressionHelper.DECOMPRESSION_MAP[CompressionFlags.LZHAM] = decompress_lz4ak
    # Every external dependency is loaded explicitly by its verified catalog entry.
    # UnityPy's local-file fallback would search the entire workspace for each preload.
    return load_unity_data(raw, fs=MemoryFileSystem(), path="")


def _script_classes(tables):
    key = "player_script_classes"
    if key in tables._cache:
        return tables._cache[key]
    prefix = "assets/bin/Data/globalgamemanagers.assets.split"
    with zipfile.ZipFile(tables.player_archive) as apk:
        raw = b"".join(apk.read(prefix + str(i)) for i in range(9))
    if hashlib.sha256(raw).hexdigest() != tables.script_asset_sha256:
        raise ValueError(f"{tables.data_version} MonoScript 资源哈希不符")
    classes = defaultdict(list)
    for obj in load_unity_data(raw).objects:
        if obj.type.name == "MonoScript":
            row = obj.read_typetree()
            digest = bytes(row["m_PropertiesHash"][f"bytes[{i}]"] for i in range(16)).hex()
            classes[digest].append(dict(assembly=row["m_AssemblyName"], namespace=row["m_Namespace"],
                                        name=row["m_ClassName"], path_id=obj.path_id))
    tables._cache[key] = classes
    return classes


def package_physics(tables):
    from hashlib import sha256
    from arkengine.forced_motion import _length

    settings_key = ("unbalance_physics_settings",)
    if settings_key not in tables._prefab_data:
        member = "assets/bin/Data/globalgamemanagers"
        digest = TIME_SETTINGS_SHA256
        if tables.data_version == "V080":
            from zipfile import ZipFile
            from arkengine.v080_tables import TIME_MANAGER
            with ZipFile(tables.player_archive) as archive:
                raw = archive.read(member)
            digest = TIME_MANAGER
        else:
            raw = (tables.root.parent / "2026-11-18-cn2791-base-index/extracted" / member).read_bytes()
        if sha256(raw).hexdigest() != digest:
            raise ValueError("国服物理设置的包体哈希不符")
        data, = (o.read_typetree() for o in load_unity_data(raw).objects if o.type.name == "Physics2DSettings")
        tables._prefab_data[settings_key] = (_length(tuple(data["m_Gravity"].values())), data["m_DefaultContactOffset"],
                                             data["m_LayerCollisionMatrix"])
    return tables._prefab_data[settings_key]


def _tile_geometry(tables, scene, level):
    basename = level.rsplit("/", 1)[-1]
    member = f"scenes/{level}/{basename}.ab"
    env, source = tables.battle_bundle(member)
    maps = []
    for obj in env.objects:
        if obj.type.name != "MonoBehaviour":
            continue
        node = obj.read_typetree()
        if "_anchorTransform" in node and "_tiles" in node:
            maps.append((obj, node))
    if len(maps) != 1:
        raise ValueError("关卡场景未唯一定位地图与地块数组")
    owner, node = maps[0]
    objects = owner.assets_file.objects
    positions = {}
    for ref in node["_tiles"]["_tiles"]:
        if ref["m_FileID"] or not ref["m_PathID"]:
            raise ValueError("场景地块引用未解析")
        tile = objects[ref["m_PathID"]].read_typetree()
        go = objects[tile["m_GameObject"]["m_PathID"]].read_typetree()
        components = [objects[r["component"]["m_PathID"]] for r in go["m_Component"]]
        transform, = [o.read_typetree() for o in components if o.type.name == "Transform"]
        pos = transform["m_LocalPosition"]
        row, col = int(pos["y"]), int(pos["x"])
        if (row != pos["y"] or col != pos["x"] or (row, col) in positions
                or scene.tile(row, col)["tileKey"] != tile["_tileKey"]
                or abs(pos["z"] + tile["_height"]) > 1e-5):
            raise ValueError("场景地块物理坐标与关卡格网不一致")
        positions[row, col] = dict(position=pos, locate_height_offset=tile["_locateHeightOffset"])
    source.update(map_component=owner.path_id, tile_count=len(positions))
    return positions, source
