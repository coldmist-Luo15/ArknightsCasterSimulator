"""CN 2.8.01 tables and battle bundles. Resolve logical names through the V080 delivery catalog."""
from functools import lru_cache
from hashlib import md5, sha256
import json
from pathlib import Path, PurePosixPath
import re
from zipfile import ZipFile

from tools.package_inputs import PackageTables, load_unity_data
from arkengine.public_assets import fetch_bundle
from arkengine.runtime_data import DATA_ROOT


from arkengine.v080_tables import CATALOG, CDN, COMMIT, PLAYER, RELEASE, SNAPSHOT, TABLE_INDEX, TIME_MANAGER


class V080PackageTables(PackageTables):
    data_version = "V080"
    script_asset_sha256 = "443eea0ba8e13dc87b123968c81a15f55fe285cf11e20060d281ad2530ceb535"

    def __init__(self, data_root=DATA_ROOT):
        self.root = Path(data_root) / SNAPSHOT / "extracted"
        self.release = Path(data_root) / PLAYER
        try:
            index = (self.root / "files.json").read_bytes()
            catalog = (self.release / "hot_update_list.json").read_bytes()
        except FileNotFoundError as exc:
            raise FileNotFoundError("请先运行 python -m tools.prepare_data --source-cache --version V080 准备同版取证数据") from exc
        if sha256(index).hexdigest() != TABLE_INDEX or sha256(catalog).hexdigest() != CATALOG:
            raise ValueError("V080 配置索引或官方热更目录哈希不符")
        self._entries = {r["path"]: r for r in json.loads(index)}
        self._catalog = {r["name"]: r for r in json.loads(catalog)["abInfos"]}
        self._members = {re.sub(r"\.[0-9a-f]{6}\.ab$", ".ab", name): name for name in self._catalog}
        self._cache, self._prefab_data, self._prefab_roots = {}, {}, {}
        self._bundle = lru_cache(maxsize=24)(self._read_bundle)
        self.public_assets = True
        self.begin_scene()

    @property
    def player_archive(self):
        apk = self.release / "client.apk"
        return apk if apk.is_file() else apk.with_name("runtime-members.zip")

    def begin_scene(self):
        self.source = dict(server="zh_CN", source="国服 Android 2.8.01 官包与热更新，配套国服表导出",
                           commit=COMMIT, version_label=f"V080 / Client:2.8.01 Data:{RELEASE}",
                           index_sha256=TABLE_INDEX, files={}, official_prefabs={})

    def fixed_timestep(self):
        member = "assets/bin/Data/globalgamemanagers"
        if member not in self._cache:
            with ZipFile(self.player_archive) as z:
                raw = z.read(member)
            if sha256(raw).hexdigest() != TIME_MANAGER:
                raise ValueError("V080 时间设置哈希不符")
            obj, = (v for v in load_unity_data(raw).objects if v.type.name == "TimeManager")
            self._cache[member] = obj.path_id, obj.read_typetree()["Fixed Timestep"]
        path_id, dt = self._cache[member]
        self.source["time_manager"] = dict(member=member, path_id=path_id, sha256=TIME_MANAGER)
        return dt

    def _read_bundle(self, member):
        entry = self._catalog[member]
        path = self.player_archive
        with ZipFile(path) as apk:
            try:
                raw = apk.read("assets/AB/Android/" + member)
            except KeyError:
                raw = None
        archive = path.name
        if raw is None or md5(raw).hexdigest() != entry["md5"]:
            name = str(PurePosixPath(member).with_suffix("")).replace("/", "_").replace("#", "__") + ".dat"
            dest = self.release / "hot-update" / name
            if not dest.is_file():
                if not getattr(self, "allow_download", True):
                    raise FileNotFoundError(f"指定的本地资料缺少 {member}")
                fetch_bundle(member, entry, dest, cdn=CDN)
            with ZipFile(dest) as hot:
                raw = hot.read(member)
            archive = name
        if len(raw) != entry["abSize"] or md5(raw).hexdigest() != entry["md5"]:
            raise ValueError(f"V080 资源包与官方目录不符 {member}")
        return raw, dict(archive=archive, member=member, sha256=sha256(raw).hexdigest(),
                         official_md5=entry["md5"], catalog_sha256=CATALOG)

    def verified_bundle(self, member):
        name = member if member in self._catalog else self._members[member]
        raw, source = self._bundle(name)
        return raw, source.copy()
