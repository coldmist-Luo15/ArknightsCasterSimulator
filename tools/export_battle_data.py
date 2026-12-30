"""从指定的已归档版本导出仿真参数。关卡及敌人可单独更新。"""
import argparse
from collections import deque
from functools import lru_cache
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from tools.package_animation import UnsupportedSkin, decode_skin, read_spine_events
from arkengine.caster_catalog import MORPHEUS, target_casters
from arkengine.caster_prefabs import _json_values, _references
from arkengine.model_data import MODEL_DIR, ParameterFile
from arkengine.opening_scene import OpeningScene
from tools.package_inputs import PackageTables
from arkengine.projectile_scene import stage_tile_positions
from arkengine.skill_assets import _script_classes
from tools.package_v080 import V080PackageTables


STAGE_EXAMPLES = """main_00-04 main_01-07 main_01-09 main_02-02 main_04-02 main_05-09 sub_02-01 sub_03-3-1
sub_05-1-2 wk_armor_1 wk_armor_3 wk_melee_5 hard_05-01 act28side_04 act28side_ex05 act28side_ex07
act28side_ex08 level_recalrune_01-03 level_recalrune_02-03 crisis_v2_04-01""".split()
MODEL_TABLES = ("excel/character_table.json", "excel/skill_table.json", "excel/range_table.json",
                "excel/gamedata_const.json", "excel/uniequip_table.json", "excel/battle_equip_table.json",
                "excel/skin_table.json", "buff_table.json", "battle/buff_template_data.json",
                "battle/ep_breakbuff_table.json", "battle/battle_misc_table.json")
NPC_ART = ("refs/arts/enm_art_base_0.ab", "refs/arts/enm_art_3.ab", "refs/arts/enm_art_6.ab")


def table_changes(before, after, path=()):
    """Replace changed rows, including explicit null values. A path alone deletes a row."""
    if before == after:
        return
    if isinstance(before, dict) and isinstance(after, dict) and len(path) < 3:
        for key in sorted(before.keys() - after.keys()):
            yield [(*path, key)]
        for key, value in after.items():
            if key in before:
                yield from table_changes(before[key], value, (*path, key))
            else:
                yield [(*path, key), value]
    else:
        yield [path, after]


def node(obj, fields):
    typ = obj.serialized_type
    return [obj.path_id, obj.type.name, (typ.old_type_hash or b"").hex(), (typ.script_id or b"").hex(), fields]


def group(root, *, token=False, placement_only=False):
    """Keep the combat hierarchy and local references. Discard textures, meshes and audio."""
    file = root.assets_file
    nodes = {}
    def visit(obj):
        if obj.path_id in nodes:
            return
        fields = obj.read_typetree()
        nodes[obj.path_id] = node(obj, fields)
        children = []
        if obj.type.name == "GameObject":
            children = [row["component"] for row in fields["m_Component"]]
        elif obj.type.name == "Transform":
            transforms = fields["m_Children"]
            if placement_only:
                transforms = [r for r in transforms if file.objects[file.objects[r["m_PathID"]].read_typetree()[
                    "m_GameObject"]["m_PathID"]].read_typetree()["m_Name"] == "Graphic"]
                fields = nodes[obj.path_id][-1] = dict(fields, m_Children=transforms)
            children = [file.objects[r["m_PathID"]].read_typetree()["m_GameObject"] for r in transforms]
        elif token and obj.type.name == "MonoBehaviour":
            children = [fields[k] for k in ("skeletonDataAsset", "skeletonJSON") if fields.get(k)]
        elif obj.type.name == "TextAsset":
            nodes[obj.path_id][-1] = dict(m_Name=fields["m_Name"], m_Script=read_spine_events(fields["m_Script"]))
        for ref in children:
            if ref["m_FileID"] == 0 and ref["m_PathID"]:
                visit(file.objects[ref["m_PathID"]])
    visit(root)
    return dict(root=root.path_id, name=file.name, externals=[r.path for r in file.externals], nodes=list(nodes.values()))


class Export:
    def __init__(self, tables, archive, kind):
        self.t = tables
        self.archive = archive
        self.written = set()
        tables.begin_scene()
        self.index = dict(format=1, kind=kind, version=tables.data_version,
                          source={k:v for k,v in tables.source.items() if k not in ("files", "official_prefabs")},
                          tables={}, roots={}, bundles={}, skins=[], geometry=[])
        self.assets = lru_cache(maxsize=5)(tables.battle_bundle)
        self.wanted = deque()
        self.seen = set()
        self.enemy_skeletons = set()
        self.placement_only = set()
        self.used_scripts = set()
        self.projectiles = {}
        self.base = (ParameterFile(MODEL_DIR / "models-V079.zip")
                     if kind == "model" and tables.data_version == "V080" else None)

    def write(self, key, value):
        if key not in self.written:
            info = ZipInfo(key)
            info.compress_type = ZIP_DEFLATED
            try:
                text = json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            except ValueError:
                text = json.dumps(_json_values(value), ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            self.archive.writestr(info, text.encode())
            self.written.add(key)

    def table(self, name, transform=None):
        if name in self.index["tables"]:
            return
        data = self.t.read(name)
        value = transform(data) if transform else data
        if self.base and name in self.base.index["tables"] and isinstance(value, dict):
            value = list(table_changes(self.base.read(name), value))
            self.index.setdefault("patches", []).append(name)
        self.write(name, value)
        self.index["tables"][name] = self.t.source["files"]["zh_CN/gamedata/" + name]

    def register(self, member, source):
        record = self.index["bundles"].setdefault(member, dict(source=source, containers={}, loose=[]))
        self.index["bundles"][source["member"]] = record
        return record

    def queue_refs(self, value):
        for category, key in _references(value):
            if category == "tokens":
                self.wanted.append(("[uc]tokens", key))
            elif category == "projectiles":
                self.wanted.extend(("[uc]projectiles", key+s) for s in ("", "_logic"))
            elif (category, key) not in self.seen:
                self.seen.add((category, key))
                table = "buff_table.json" if category == "buffs" else "battle/buff_template_data.json"
                self.queue_refs(self.t.read(table).get(key))

    def prefab(self, kind, key):
        relative = f"battle/prefabs/{kind}/{key}"
        if kind in ("characters", "[uc]tokens", "enemies"):
            root = self.t.prefab_root(relative)
            if not root:
                return
            entry = {k:root[k] for k in ("bundle", "container_path", "root_path_id", "source_archive")}
            self.index["roots"][relative] = entry
            member, path = entry["bundle"], entry["container_path"]
        else:
            member, path = f"battle/prefabs/{kind}.ab", f"dyn/{relative}.prefab"
        assets, source = self.assets(member)
        if path not in assets.container:
            return
        obj = assets.container[path].deref()
        # The Aphris sampling fixture also executes Astesia’s default melee attack.
        compact = key in self.placement_only and key != "char_274_astesi"
        data = group(obj, token=key.startswith("token_"), placement_only=compact)
        self.used_scripts.update(row[2] for row in data["nodes"] if row[1] == "MonoBehaviour")
        filename = relative + ".json"
        if kind == "[uc]projectiles" and self.index["kind"] == "model":
            self.projectiles[key] = data
        else:
            self.write(filename, data)
        self.register(member, source)["containers"][path] = filename
        if key not in self.placement_only:
            self.queue_refs([n[-1] for n in data["nodes"]])
        if kind == "enemies":
            for *_, fields in data["nodes"]:
                skel = fields.get("skeletonDataAsset")
                if skel and skel["m_FileID"]:
                    cab = obj.assets_file.externals[skel["m_FileID"]-1].path.rsplit("/", 1)[-1]
                    self.enemy_skeletons.add((cab, skel["m_PathID"]))
        if key.startswith("token_"):
            bake = f"bakemuzzledata/character/{key}_default.json"
            if "zh_CN/gamedata/" + bake in self.t._entries:
                self.table(bake)

    def drain(self):
        while self.wanted:
            pair = self.wanted.popleft()
            if pair not in self.seen:
                self.seen.add(pair)
                self.prefab(*pair)

    def models(self):
        t = self.t
        roster = target_casters(t)
        units = t.read("excel/character_table.json")
        edition = t.data_version
        actors = sorted(k for k in units if k.startswith("char_") and not units[k]["isNotObtainable"])
        if edition == "V080":
            actors = [MORPHEUS]
            roster = {MORPHEUS: units[MORPHEUS]}
        self.placement_only = {k for k in actors if units[k]["profession"] != "CASTER"}
        for name in MODEL_TABLES:
            if name == "excel/skin_table.json":
                self.table(name, lambda data: {"charSkins": {
                    key: {f:row[f] for f in ("charId", "tmplId", "battleSkin")} for key,row in data["charSkins"].items()}})
            else:
                self.table(name)
        self.index["clock"] = [t.fixed_timestep(), t.source["time_manager"]]
        self.index["physics"] = t.physics_settings()
        skills = t.read("excel/skill_table.json")
        equips = t.read("excel/battle_equip_table.json")
        for uid in actors:
            self.wanted.append(("characters", uid))
            if uid not in roster:
                continue
            unit = units[uid]
            self.queue_refs([unit["talents"], unit.get("tokenKey"), list(unit["displayTokenDict"] or ())])
            for binding in unit["skills"]:
                for level in skills[binding["skillId"]]["levels"]:
                    self.wanted.append(("[uc]skills", binding["overridePrefabKey"] or level["prefabId"]))
                    self.queue_refs(level["blackboard"])
            for mid in t.read("excel/uniequip_table.json")["charEquip"].get(uid, []):
                for phase in equips.get(mid, {}).get("phases", []):
                    self.queue_refs(phase)
                    self.wanted.extend(("[uc]equips", part["resKey"]) for part in phase["parts"] if part["resKey"])
        self.drain()
        # These templates are bound through native controller options in addition to the exported JSON buff graph.
        if edition == "V079":
            member = "config/buff_template_holder.ab"
            env, src = self.assets(member)
            holder, = (o for o in env.objects if o.type.name == "MonoBehaviour")
            rows = [r for r in holder.read_typetree()["_templates"]
                    if r["templateKey"].startswith(("lin_t_", "ebnhlz_e_", "enemy_erob_", "enemy_esheld_",
                                                     "enemy_esabr_", "trap_eradio_")) or
                    r["templateKey"] in ("empty", "switch_mode_restart_fsm")]
            file = "templates/controllers.json"
            self.write(file, dict(nodes=[node(holder, {"_templates": rows})]))
            self.register(member, src)["loose"].append(file)
        skins = t.read("excel/skin_table.json")["charSkins"].values()
        selected = sorted({(r["charId"], r["battleSkin"]["skinOrPrefabId"].lower()) for r in skins
                           if r["charId"] in actors and r.get("battleSkin") and r["battleSkin"].get("skinOrPrefabId")
                           and (r["charId"] in roster or r["battleSkin"]["skinOrPrefabId"].lower()=="defaultskin")})
        for uid, skin in selected:
            bake = f"bakemuzzledata/character/{uid}_{skin}.json"
            if "zh_CN/gamedata/" + bake not in t._entries:
                continue
            key = uid + "/" + skin
            # Position-only allies can be targeted, but never fire their own missiles.
            if uid in self.placement_only:
                def hit_mounts(data):
                    return dict(data, bakedAnimDatas={v: dict(view, bakedMPDatas={k: {
                        n:tr for n,tr in points.items() if n == "1"} for k,points in view["bakedMPDatas"].items()})
                        for v,view in data["bakedAnimDatas"].items()})
                self.table(bake, hit_mounts)
            else:
                self.table(bake)
            art = "chararts" if skin == "defaultskin" else "skinpack"
            try:
                tracks = decode_skin(t, f"{art}/{uid}.ab", skin)
            except UnsupportedSkin:
                continue
            self.write("skins/" + key + ".json", tracks)
            self.index["skins"].append(key)

    def flights(self):
        keys = {name.removesuffix("_logic") for name in self.projectiles}
        profiles = {key: self.t.flight_model(key) for key in sorted(keys)}
        # Both older component consumers and the common solver take speed/lifetime
        # from the same model. Distinct presentation-variant values remain explicit.
        classes = _script_classes(self.t)
        for name, data in self.projectiles.items():
            key = name.removesuffix("_logic")
            profile = profiles[key]
            root = next(row[-1] for row in data["nodes"] if row[0] == data["root"])
            ids = {r["component"]["m_PathID"] for r in root["m_Component"]}
            links = []
            for uid, _, digest, _, fields in data["nodes"]:
                names = classes.get(digest, ())
                if uid not in ids or len(names) != 1:
                    continue
                for script, field, prop in ((profile["movement"], "_speed", "speed"),
                                            ("SimpleProjectile", "_lifeTime", "lifetime")):
                    if names[0]["name"] == script and prop in profile and fields.get(field) == profile[prop]:
                        links.append((uid, field, prop))
                        del fields[field]
            if links:
                data["flight"] = [key, links]
            self.write(f"battle/prefabs/[uc]projectiles/{name}.json", data)
        self.write("projectiles.json", profiles)

    def stages(self, ids, *, include_catalog=False):
        t = self.t
        listing = t.read("excel/stage_table.json")["stages"].copy()
        crisis = t.read("excel/crisis_v2_table.json")
        for season in crisis["recalRuneData"]["seasons"].values():
            listing.update(season["stages"])
        main_contracts = {p.rsplit("/",1)[-1].removeprefix("level_"): {"levelId":p, "stageId":p.rsplit("/",1)[-1].removeprefix("level_")}
                          for p in crisis["battleCommentRuneData"]}
        listing.update(main_contracts)
        selected_ids = set(ids)
        if include_catalog and t.data_version == "V079":
            ids = list(dict.fromkeys([*ids, *main_contracts]))
        self.index["stages"] = {uid:"levels/" + listing[uid]["levelId"].lower() + ".json" for uid in ids}
        db_file = "levels/enemydata/enemy_database.json"
        database = {row["Key"]: row["Value"] for row in t.read(db_file)["enemies"]}
        self.table("excel/stage_table.json", lambda data: {"stages": {
            k:row if k in ids else {f:row[f] for f in ("stageId","levelId","code","name","difficulty","diffGroup")}
            for k,row in data["stages"].items() if include_catalog or k in ids}})
        self.table("excel/crisis_v2_table.json")
        self.table("excel/story_table.json", lambda data: {key:row for key,row in data.items()
                   if any(r["stageId"] in ids for r in (row.get("condition") or {}).get("requiredStages") or ())})
        enemy_ids = set()
        devices, device_skills, device_ranges = {}, {}, {}
        for uid in ids:
            stage = listing[uid]
            path = "levels/" + stage["levelId"].lower() + ".json"
            self.table(path)
            level = t.read(path)
            if uid in main_contracts and not (uid in ("crisis_v2_04-01", "crisis_v2_05-01") and uid in selected_ids):
                if uid in selected_ids:
                    enemy_ids.update(r["id"] for r in level["enemyDbRefs"] if r["useDb"])
                continue
            scene = OpeningScene(stage, level, {}, [], {}, {}, t.source)
            map_id = (level["mapId"] or stage["levelId"]).lower()
            if uid == "level_recalrune_01-03":
                map_id = listing["hard_05-01"]["levelId"].lower()
                scene.level = dict(level, mapId=map_id)
                self.wanted.append(("[uc]globalbuffs", "reduce_cost_by_interval"))
            if not uid.startswith("level_recalrune_") or uid == "level_recalrune_01-03":
                pos = stage_tile_positions(t, scene)
                self.write("geometry/" + map_id + ".json", [[[r,c,v] for (r,c),v in pos.items()], t.source["stage_geometry"]])
                self.index["geometry"].append(map_id)
            for ref in level.get("enemyDbRefs") or ():
                enemy = ref["id"]
                enemy_ids.add(enemy)
                key = next((r["enemyData"]["prefabKey"]["m_value"] for r in database.get(enemy, ())
                            if r["enemyData"]["prefabKey"]["m_value"]), enemy)
                self.wanted.append(("enemies", key))
                bake = f"bakemuzzledata/enemy/{key}.json"
                if "zh_CN/gamedata/" + bake in t._entries:
                    self.table(bake)
            for instances in (level.get("predefines") or {}).values():
                if isinstance(instances, list):
                    for obj in instances:
                        key = obj.get("inst", {}).get("characterKey") if isinstance(obj, dict) else None
                        if key and key.startswith("trap_"):
                            self.wanted.append(("[uc]tokens", key))
                            unit = devices[key] = t.read("excel/character_table.json")[key]
                            ranges = {phase["rangeId"] for phase in unit["phases"]}
                            for bind in unit["skills"]:
                                skill = t.read("excel/skill_table.json")[bind["skillId"]]
                                device_skills[bind["skillId"]] = skill
                                ranges.update(lv["rangeId"] for lv in skill["levels"])
                                self.wanted.extend(("[uc]skills", bind["overridePrefabKey"] or lv["prefabId"])
                                                   for lv in skill["levels"])
                            for range_id in sorted(r for r in ranges if r):
                                device_ranges[range_id] = t.read("excel/range_table.json")[range_id]
            self.wanted.extend(("[uc]tiles", r["tileKey"]) for r in level["mapData"]["tiles"])
        for table, rows in (("character", devices), ("skill", device_skills), ("range", device_ranges)):
            if rows:
                name = f"excel/{table}_table.json"
                self.write("devices/" + name, rows)
                self.index.setdefault("device_tables", {})[name] = t.file_source(name)
        self.table(db_file, lambda data: {"enemies": [r for r in data["enemies"] if r["Key"] in enemy_ids]})
        self.table("excel/enemy_handbook_table.json", lambda data: dict(data, enemyData={
            k:v for k,v in data["enemyData"].items() if k in enemy_ids}))
        self.drain()
        animation_packs = NPC_ART if "level_recalrune_01-03" in ids else NPC_ART[:1]
        if "crisis_v2_04-01" in ids:
            animation_packs += ("refs/arts/enm_art_10.ab", "refs/arts/enm_art_13.ab")
        if "crisis_v2_05-01" in ids:
            animation_packs += tuple(f"refs/arts/enm_art_{i}.ab" for i in (1, 6, 25, 26))
        for member in dict.fromkeys(animation_packs):
            env, src = self.assets(member)
            record = self.register(member, src)
            for obj in env.objects:
                if (obj.assets_file.name, obj.path_id) in self.enemy_skeletons:
                    file = f"animation/{obj.assets_file.name}/{obj.path_id}.json"
                    self.write(file, group(obj, token=True))
                    record["loose"].append(file)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--models", action="store_true", help="重建已锁定的干员与通用机制")
    group.add_argument("--stages", nargs="+", metavar="ID", help="只导出指定关卡与敌人，examples 为内置回放用图")
    parser.add_argument("--version", choices=("V079", "V080"), default="V079")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    tables = V080PackageTables() if args.version == "V080" else PackageTables()
    tables.allow_download = False
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with NamedTemporaryFile(dir=args.output.parent, delete=False) as tmp:
        path = Path(tmp.name)
    try:
        with ZipFile(path, "w") as archive:
            export = Export(tables, archive, "model" if args.models else "stage")
            if args.models:
                export.models()
                export.flights()
            else:
                defaults = STAGE_EXAMPLES if args.version == "V079" else ["main_01-09", "main_04-02"]
                examples = args.stages == ["examples"]
                export.stages(defaults if examples else args.stages, include_catalog=examples)
            classes = _script_classes(tables)
            export.write("scripts.json", {k:classes[k] for k in sorted(export.used_scripts) if k in classes})
            export.write("index.json", export.index)
        path.replace(args.output)
    finally:
        path.unlink(missing_ok=True)
    print(f"{args.output}  {args.output.stat().st_size:,} 字节")


if __name__ == "__main__":
    main()
