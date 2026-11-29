"""Cross-check community entity references against the local official Unity containers."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys
import zipfile

import UnityPy
from UnityPy.enums import CompressionFlags
from UnityPy.helpers import CompressionHelper

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parents[1] / "tools"))
from vendor.lz4ak import decompress_lz4ak

CompressionHelper.DECOMPRESSION_MAP[CompressionFlags.LZHAM] = decompress_lz4ak
release = root.parent / "2026-11-18-core-cn2791"
gamedata = root / "zh_CN/gamedata"


def read(path):
    return json.loads(path.read_bytes())


def jsonl(name, items):
    with (root / name).open("w", encoding="utf-8", newline="\n") as f:
        for item in items:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")


catalog = read(release / "hot_update_list.json")
ab_map = {v["name"]: v for v in catalog["abInfos"]}
assert len(ab_map) == len(catalog["abInfos"])
archives = {}
for file in sorted((release / "hot-update").glob("*.dat")):
    with zipfile.ZipFile(file) as z:
        for info in z.infolist():
            name = info.filename
            if name in archives or info.file_size != ab_map[name]["abSize"]:
                raise ValueError(f"Missing, duplicate, or wrong-size archive member {name}")
            archives[name] = file.name
assert set(archives) == ab_map.keys()

resource = read(root / "zh_CN/resource_manifest_idx.json")
bundles = resource["bundles"]
names = {b["name"] for b in bundles}
assert len(names) == len(bundles)
assert names == ab_map.keys() - {catalog["manifestName"]}
assert all(0 <= ref < len(bundles) for b in bundles for ref in b["allDependencies"])
assets = resource["assetToBundleList"]
assert all(0 <= row["bundleIndex"] < len(bundles) for row in assets)
name_map = defaultdict(list)
for row in assets:
    name_map[row["assetName"]].append(row)

characters = read(gamedata / "excel/character_table.json")
enemies = read(gamedata / "levels/enemydata/enemy_database.json")["enemies"]
templates = read(gamedata / "excel/char_patch_table.json")
records = []
resource_paths = set()


def add(group, identifier, prefix, name=None):
    asset_name = "battle/prefabs/" + prefix + "/" + identifier
    result = dict(group=group, id=identifier, direct_asset=asset_name if asset_name in name_map else None)
    if name:
        result["name"] = name
    if result["direct_asset"]:
        resource_paths.add(asset_name)
    records.append(result)
    return result


for key, char in sorted(characters.items()):
    kind = key.split("_")[0]
    if kind == "char":
        group = "nonobtainable_char" if char["isNotObtainable"] else "obtainable_char"
        add(group, key, "characters", char["name"])
    elif kind in {"trap", "token"}:
        add(kind, key, "[uc]tokens", char["name"])
    else:
        raise ValueError(key)

for key, char in sorted(templates["patchChars"].items()):
    rec = add("patch_char", key, "characters", char["name"])
    rec["template_parents"] = [k for k, v in templates["infos"].items() if key in v["tmplIds"]]

assert len(enemies) == len({enemy["Key"] for enemy in enemies})
for enemy in enemies:
    key = enemy["Key"]
    rec = add("enemy", key, "enemies")
    rec["db_levels"] = []
    for level in enemy["Value"]:
        val = level["enemyData"]["prefabKey"]
        asset = None
        if val["m_defined"]:
            address = "battle/prefabs/enemies/" + val["m_value"]
            if address in name_map:
                asset = address
                resource_paths.add(asset)
        rec["db_levels"].append(dict(level=level["level"], prefabKey=val, resolved_explicit=asset))

by_bundle = defaultdict(list)
for address in sorted(resource_paths):
    mapped = name_map[address]
    if len(mapped) != 1:
        raise ValueError(f"Nonunique community mapping for {address}")
    row = mapped[0]
    by_bundle[bundles[row["bundleIndex"]]["name"]].append(row)

proofs = {}
for name, rows in sorted(by_bundle.items()):
    with zipfile.ZipFile(release / "hot-update" / archives[name]) as z:
        data = z.read(name)
    digest = hashlib.md5(data).hexdigest()
    if digest != ab_map[name]["md5"]:
        raise ValueError(f"Mismatch with official catalog digest {name}")
    env = UnityPy.load(data)
    hit = {}
    for obj in env.objects:
        if obj.type.name != "AssetBundle":
            continue
        bundle = obj.read_typetree()
        for path, value in bundle["m_Container"]:
            if path in hit:
                raise ValueError(f"Duplicate container entry {name} {path}")
            ref = value["asset"]
            target = obj.assets_file.objects.get(ref["m_PathID"]) if ref["m_FileID"] == 0 else None
            hit[path] = (ref, target)
    for row in rows:
        path = row["path"]
        ref, obj = hit[path]
        if obj is None or obj.type.name != "GameObject":
            raise ValueError(f"Unexpected prefab root {name} {path} {ref}")
        prefab_name = obj.read_typetree()["m_Name"]
        proofs[row["assetName"]] = dict(asset=row["assetName"], container_path=path,
            bundle=name, verified_catalog_md5=digest, source_archive=archives[name],
            root_path_id=ref["m_PathID"], root_type=obj.type.name, root_name=prefab_name)
    del env, hit

jsonl("entity-prefab-rows.jsonl", records)
jsonl("official-prefab-roots.jsonl", (proofs[k] for k in sorted(proofs)))
missing_enemy = {r["id"] for r in records if r["group"] == "enemy" and not r["direct_asset"]}
level_refs = []
for path in sorted((gamedata / "levels").rglob("*.json")):
    if path.parent.name == "enemydata":
        continue
    level = read(path)
    if not isinstance(level, dict):
        continue
    for index, item in enumerate(level.get("enemyDbRefs") or []):
        if item["id"] in missing_enemy:
            override = item.get("overwrittenData")
            level_refs.append(dict(path=path.relative_to(gamedata).as_posix(),
                enemyDbRefs_index=index, id=item["id"], useDb=item.get("useDb"),
                level=item.get("level"), has_overwrittenData=override is not None,
                override_prefabKey=override.get("prefabKey") if isinstance(override, dict) else None))
jsonl("unmatched-enemy-map-refs.jsonl", level_refs)
summary = dict(community_commit=read(root / "manifest.json")["commit"],
    catalog_version=catalog["versionId"], catalog_sha256=hashlib.sha256((release / "hot_update_list.json").read_bytes()).hexdigest(),
    mapped_assets=len(assets), mapped_bundles=len(names), official_catalog=len(ab_map),
    verified_local_catalog_names_and_sizes=len(archives), local_dat_containers=len(set(archives.values())),
    extra_official=catalog["manifestName"], verified_prefab_bundles=len(by_bundle),
    verified_prefab_assets=len(proofs), counts_by_group={}, missing_direct_enemies=sorted(missing_enemy),
    explicit_enemy_prefab_keys=0, undefined_enemy_prefab_key_rows=0, enemies_with_explicit_prefab=0,
    map_refs_for_missing_direct_enemies=len(level_refs),
    map_refs_useDb=dict(Counter(str(r["useDb"]) for r in level_refs)),
    map_refs_with_prefab_override=sum(r["override_prefabKey"] is not None and r["override_prefabKey"].get("m_defined") is True for r in level_refs),
    missing_direct_referenced_in_map=sorted(set(r["id"] for r in level_refs)))
for group in sorted({r["group"] for r in records}):
    members = [r for r in records if r["group"] == group]
    summary["counts_by_group"][group] = dict(total=len(members), direct=sum(r["direct_asset"] in proofs for r in members))
    if group == "enemy":
        for row in members:
            values = row["db_levels"]
            summary["explicit_enemy_prefab_keys"] += sum(v["resolved_explicit"] in proofs for v in values)
            summary["undefined_enemy_prefab_key_rows"] += sum(not v["prefabKey"]["m_defined"] for v in values)
            summary["enemies_with_explicit_prefab"] += any(v["resolved_explicit"] in proofs for v in values)
(root / "entity-prefab-audit.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({key: val for key,val in summary.items() if not isinstance(val, list)},ensure_ascii=False))
