"""生成可直接导入调轴面板的地图包。仅依赖 Python 标准库，可单独复制。"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile, ZipInfo

MANIFEST = "panel.json"
FORMAT = "arkskill.map.v1"


def _load(archive, name):
    try:
        return json.loads(archive.read(name))
    except (KeyError, ValueError, UnicodeError) as exc:
        raise ValueError(f"地图包缺少有效的 {name}") from exc


def _files(archive):
    files = Counter(archive.namelist())
    if any(n != 1 or not key.endswith(".json") or "\\" in key or ":" in key
           or any(p in ("", ".", "..") for p in key.split("/")) for key, n in files.items()):
        raise ValueError("地图包只接受路径有效、无重复文件名的 JSON 数据")
    if sum(f.file_size for f in archive.infolist()) > 256 * 1024**2:
        raise ValueError("地图参数解压后超过 256 MiB，请单独导出本关")
    return files


def _check(archive, request):
    files = _files(archive)
    index = _load(archive, "index.json")
    if not isinstance(index, dict) or index.get("format") != 1 or index.get("kind") != "stage":
        raise ValueError("需要引擎的关卡参数包（kind=stage）")
    if not isinstance(request, dict) or not isinstance(request.get("stage_id"), str):
        raise ValueError("地图请求须包含 stage_id")
    stage = request["stage_id"]
    if not isinstance(index.get("stages"), dict) or stage not in index["stages"]:
        raise ValueError(f"该参数包没有 {stage}，请核对关卡 ID 和模式")
    if not isinstance(request.get("actions", []), list) or not isinstance(request.get("squad", []), list):
        raise ValueError("编队和操作须为 JSON 数组")
    if not all(isinstance(p, dict) for p in [*request.get("squad", []), *request.get("actions", [])]):
        raise ValueError("编队与操作数组中的每项都需要一个对象")
    if any(k in request for k in ("combat_scope", "battle_outcome", "format", "runs", "events")):
        raise ValueError("请使用正式关卡请求，不能把回放、统计表或练习场当作关卡")
    level = index["stages"][stage]
    if not isinstance(level, str) or not level.startswith("levels/") or not level.endswith(".json"):
        raise ValueError("关卡索引中的地形路径无效")
    required = {level, "scripts.json", "levels/enemydata/enemy_database.json", "excel/stage_table.json"}
    if not required.issubset(files) or not isinstance(index.get("tables"), dict) or level not in index["tables"]:
        raise ValueError("关卡缺少地形、敌人或索引数据，请重新导出完整参数")
    data = _load(archive, level)
    if not isinstance(data, dict) or not isinstance(data.get("mapData"), dict) or not isinstance(data.get("waves"), list):
        raise ValueError("关卡地形表缺少 mapData 或 waves")
    geometry = (data.get("mapId") or level[len("levels/"):-len(".json")]).lower()
    if stage == "level_recalrune_01-03":
        # 与 tools.export_battle_data 的全息 H5-1 映射一致。
        geometry = "obt/hard/level_hard_05-01"
    if (not isinstance(index.get("geometry"), list) or geometry not in index["geometry"] or
            f"geometry/{geometry}.json" not in files or not index.get("roots") or not index.get("bundles")):
        raise ValueError("缺少格子坐标、对象索引或行为参数，不能进行正式战斗")
    return index


def list_stages(path):
    """有些旧参数包保存了多个模式的索引，但只有其中一部分带可用坐标。"""
    with ZipFile(path) as archive:
        _files(archive)
        matched = []
        for stage in sorted(_load(archive, "index.json")["stages"]):
            try:
                _check(archive, {"stage_id": stage})
            except ValueError:
                continue
            matched.append(stage)
        return matched


def spawn_batches(level):
    """保留原始数组下标，非出兵动作也占 a 的编号。"""
    for w, wave in enumerate(level["waves"]):
        for f, fragment in enumerate(wave["fragments"]):
            for i, action in enumerate(fragment["actions"]):
                if action.get("actionType") == "SPAWN":
                    yield action, [f"w{w}-f{f}-a{i}-n{n}" for n in range(action["count"])]


def stage_reference(path, stage):
    """给制图者的静态索引。实际出兵、禁部署和数值仍由合约与整局引擎确定。"""
    with ZipFile(path) as archive:
        index = _check(archive, {"stage_id": stage})
        level = _load(archive, index["stages"][stage])
        db = _load(archive, "levels/enemydata/enemy_database.json")
    names = {}
    for enemy in db.get("enemies", []):
        for version in enemy["Value"]:
            name = (version["enemyData"].get("name") or {}).get("m_value")
            if name:
                names[enemy["Key"]] = name
                break
    tiles = level["mapData"]["tiles"]
    matrix = level["mapData"]["map"]
    banned = {(p["row"],p["col"]) for p in level.get("tilesDisallowToLocate") or ()}
    positions = {}
    for row, line in enumerate(reversed(matrix)):
        for col, number in enumerate(line):
            tile = tiles[number]
            kind = tile["buildableType"]
            if (kind != "NONE" and tile.get("playerSideMask","ALL") == "ALL" and
                    not tile["tileKey"].endswith("_forbidden") and (row,col) not in banned):
                positions.setdefault(kind,[]).append([row,col])
    routes = [dict(route=i, start=r["startPosition"], end=r["endPosition"], motion=r["motionMode"])
              for i,r in enumerate(level["routes"])]
    batches = []
    for a, ids in spawn_batches(level):
        item = dict(enemy=a["key"], name=names.get(a["key"],a["key"]), route=a["routeIndex"], targets=ids)
        for field in ("hiddenGroup","randomSpawnGroupKey","randomSpawnGroupPackKey"):
            if a.get(field):
                item[field] = a[field]
        batches.append(item)
    return dict(format="arkskill.map-reference.v1", stage_id=stage, version=index["version"],
                note="静态资料。格子按 [row,col]，左下为 [0,0]。词条、随机组、隐藏组和动态生成单位以实际回放为准。",
                rows=len(matrix), cols=len(matrix[0]), base_buildable=positions,
                routes=routes, spawn_batches=batches)


def read_map(path):
    try:
        with ZipFile(path) as archive:
            _files(archive)
            manifest = _load(archive, MANIFEST)
            if not isinstance(manifest, dict) or manifest.get("format") != FORMAT:
                raise ValueError(f"请提供 {FORMAT} 地图包")
            request = manifest.get("request")
            _check(archive, request)
            return request
    except (BadZipFile, RuntimeError, NotImplementedError) as exc:
        raise ValueError(f"无法读取地图包 {Path(path).name}，请检查文件是否完整") from exc


def read_document(path):
    path = Path(path)
    return read_map(path) if path.suffix.lower() == ".arkmap" else json.loads(path.read_bytes())


def write_map(output, pack, request):
    """沿用原生 stage ZIP。只替换面板请求，不覆盖地图表和参数，也不解压或执行外部文件。"""
    output = Path(output)
    if output.suffix.lower() != ".arkmap":
        raise ValueError("地图包须使用 .arkmap 扩展名")
    if not pack:
        raise ValueError("缺少地图参数包，请先用 axis_map.py 生成地图")
    output.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=output.parent, delete=False) as tmp:
        temp = Path(tmp.name)
    try:
        with ZipFile(pack) as source, ZipFile(temp, "w") as dest:
            _check(source, request)
            for name in source.namelist():
                if name != MANIFEST:
                    dest.writestr(ZipInfo(name), source.read(name), ZIP_DEFLATED)
            info = dict(format=FORMAT, request=request)
            payload = json.dumps(info, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
            dest.writestr(ZipInfo(MANIFEST), payload.encode("utf-8"), ZIP_DEFLATED)
        read_map(temp)
        os.replace(temp, output)
    except (BadZipFile, RuntimeError, NotImplementedError) as exc:
        raise ValueError("地图参数 ZIP 损坏或使用了未支持的压缩方式") from exc
    finally:
        temp.unlink(missing_ok=True)


def write_toolkit(output, base):
    """从单文件 EXE 携带的资料导出干净的制图包，不包含当前用户的编队、回放或种子。"""
    from tempfile import TemporaryDirectory
    output, base = Path(output), Path(base)
    if output.suffix.lower() != ".zip":
        raise ValueError("请将制图资料保存为 .zip 文件")
    with TemporaryDirectory(dir=output.parent) as tmp:
        tmp = Path(tmp)
        sample = tmp / "示例地图.arkmap"
        request = base / "examples/axis-arclight.json"
        write_map(sample, base/"mechanics/stages-arclight-V079.zip", read_document(request))
        files = {"示例地图.arkmap": sample, "axis_map.py": base/"tools/axis_map.py",
                 "axis-arclight.json": request, "生成调轴地图.md": base/"prompts/生成调轴地图.md"}
        for path in sorted((base/"mechanics").glob("stages-*.zip")):
            files["已有地图数据/" + path.name] = path
        with ZipFile(tmp/"kit.zip", "w") as z:
            for name, path in files.items():
                z.writestr(ZipInfo(name), path.read_bytes(), ZIP_DEFLATED)
        os.replace(tmp/"kit.zip", output)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    selection = p.add_mutually_exclusive_group(required=True)
    selection.add_argument("--pack", type=Path, help="原生 stages-*.zip 或现有 .arkmap")
    selection.add_argument("--list", action="store_true", help="列出制图工具旁的参数包及关卡 ID")
    p.add_argument("--stage", help="给定关卡 ID，查看候选部署格、路线和出兵实例，配合 --output 导出参考 JSON")
    p.add_argument("--request", type=Path, help="生成地图所需的正式 request.json")
    p.add_argument("--output", type=Path, help="生成 .arkmap；未传 --request 时提取请求到 .json")
    args = p.parse_args()
    try:
        if args.list:
            if args.stage or args.request or args.output:
                p.error("--list 仅用于列出参数包")
            root = Path(__file__).resolve().parent
            catalogs = root / "已有地图数据"
            if not catalogs.is_dir():
                catalogs = root.parent / "mechanics"
            packs = sorted(catalogs.glob("stages-*.zip"))
            if not packs:
                p.error("未找到制图资料，请用 --pack 指向用户提供的地图包")
            for path in packs:
                print(path.name, *list_stages(path))
            return
        if args.stage:
            if args.request:
                p.error("请分开查询关卡和打包请求")
            info = json.dumps(stage_reference(args.pack,args.stage), ensure_ascii=False, indent=2) + "\n"
            if args.output:
                if args.output.suffix.lower() != ".json" or args.output.resolve() == args.pack.resolve():
                    p.error("请另选 .json 文件保存关卡参考")
                args.output.write_text(info, encoding="utf-8")
            else:
                print(info)
            return
        if args.request:
            if not args.output:
                p.error("生成地图需要 --output 地图.arkmap")
            if args.output.resolve() in (args.pack.resolve(), args.request.resolve()):
                p.error("请使用新文件保存地图，保留原始数据")
            request = json.loads(args.request.read_bytes())
            write_map(args.output, args.pack, request)
            print(f"已生成 {args.output}")
        elif args.pack.suffix.lower() == ".arkmap":
            request = read_map(args.pack)
            if args.output:
                if args.output.suffix.lower() != ".json":
                    p.error("提取请求需要 --output 请求.json")
                args.output.write_text(json.dumps(request, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        else:
            print("含地块坐标的关卡 ID", *list_stages(args.pack))
            return
        actions = request.get("actions", [])
        print(request["stage_id"], len(request.get("squad", [])), "人", len(actions), "手",
              sum("when" in a for a in actions), "条条件操作")
    except (KeyError, TypeError, ValueError, OSError, BadZipFile) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
