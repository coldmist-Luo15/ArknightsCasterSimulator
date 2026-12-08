"""给定干员、格位和朝向，查原图上与射程相交的静态路线。坐标从左下起算。"""
import argparse
import json
from collections import defaultdict
from itertools import groupby
from math import floor
from pathlib import Path
import sys

from stage_brief import lookup


def cell(position):
    return position["row"], position["col"]


def segment_cells(start, end):
    """按穿过格线的先后取区间中点。只在一角相切时不计入相邻两格。"""
    cuts = {0.0, 1.0}
    for a, b in zip(start, end):
        for boundary in range(min(a, b), max(a, b)):
            cuts.add((boundary + 0.5 - a) / (b - a))
    ordered = sorted(cuts)
    for left, right in zip(ordered, ordered[1:]):
        middle = (left + right) / 2
        yield tuple(floor(a + (b - a) * middle + 0.5) for a, b in zip(start, end))


def route_path(route, navigation, *, entry_only=False):
    position = cell(route["startPosition"])
    visible = True
    tiles = [position]
    mode = route["motionMode"]
    if mode not in ("WALK", "FLY"):
        raise ValueError(f"未识别的移动方式 {mode}")
    if mode == "WALK" and (route.get("visitEveryTileCenter") or route.get("visitEveryNodeCenter")):
        raise ValueError("逐格或逐节点经过中心的路线需查实际轨迹")
    commands = list(route.get("checkpoints") or ())
    commands.append({"type": "END", "position": route["endPosition"]})
    for command in commands:
        kind = command["type"]
        if entry_only and kind in ("DISAPPEAR", "APPEAR_AT_POS"):
            break
        if kind in ("WAIT_FOR_SECONDS", "WAIT_CURRENT_FRAGMENT_TIME", "WAIT_CURRENT_WAVE_TIME"):
            continue
        if kind == "DISAPPEAR":
            visible = False
            continue
        if kind not in ("APPEAR_AT_POS", "MOVE", "END"):
            raise ValueError(f"需要核对路线命令 {kind}")
        goal = cell(command["position"])
        if kind == "APPEAR_AT_POS":
            position = goal
            visible = True
            tiles.append(goal)
            continue
        if visible:
            if mode == "FLY":
                tiles.extend(segment_cells(position, goal))
            else:
                _, following = navigation.get_map(goal, route["allowDiagonalMove"])
                while position != goal:
                    if position not in following:
                        raise ValueError(f"静态地形无法从 {position} 到 {goal}")
                    waypoint = following[position]
                    tiles.extend(segment_cells(position, waypoint))
                    position = waypoint
        position = goal
    return tuple(point for point, _ in groupby(tiles))


def route_tiles(route, navigation):
    return set(route_path(route, navigation))


def placement_range(tables, card, placement, rows, cols, active=False, state=None):
    from arkengine.attack_range import RangeContacts
    from arkengine.caster_ranges import skill_range_cells

    if active:
        if card["skill"] is None:
            raise ValueError("这名干员没有可开启的技能")
        return skill_range_cells(tables, card, dict(state or {}, rows=rows, cols=cols, placement=placement))
    contacts = RangeContacts()
    contacts.deploy(tables, card, placement, rows, cols)
    return dict(status="resolved", shape="base_grid", range_id=contacts.report["range_id"], cells=contacts.cells)


def coverage(tables, identity, row, card, placement, active, state):
    from arkengine.opening_cards import tile_permits_card
    from arkengine.opening_scene import OpeningScene
    from arkengine.stage_route_cursor import stage_navigation

    level = tables.read("levels/" + row["levelId"].lower() + ".json")
    # The static query needs the original map and its tile accessor, including on
    # difficulties whose combat scripts or enemy overrides have yet to be loaded.
    scene = OpeningScene(stage=identity, level=level, enemies={}, predefines=[], device_skills={},
                         predefine_slot_costs={}, source=tables.source)
    grid = level["mapData"]["map"]
    rows, cols = len(grid), len(grid[0])
    tile = scene.tile(placement["row"], placement["col"])
    unit = tables.read("excel/character_table.json")[card["operator_id"]]
    if (not tile_permits_card(unit, tile) or
            {"row": placement["row"], "col": placement["col"]} in (level.get("tilesDisallowToLocate") or ())):
        raise ValueError("原图不允许这名干员部署在所选格")

    area = placement_range(tables, card, placement, rows, cols, active, state)
    result = dict(stage=identity, operator=card["name"], skill=card["skill"], module=card["module"],
                  placement=placement, skill_active=active, geometry=area,
                  scope="原图格心、静态寻路与射程格的交集。按此筛选站位。偏移、碰撞体、空地资格、装置改道、实际刷怪与命中由候选整局回放核对。")
    if "cells" not in area:
        result["route_status"] = area.get("reason", "该效果使用连续坐标或独立作用中心，请查对应动作的实际命中")
        return result

    footprint = {tuple(point) for point in area["cells"]}
    navigation = stage_navigation(scene)
    spawns = defaultdict(set)
    for wave_index, wave in enumerate(level["waves"]):
        for fragment in wave["fragments"]:
            for action in fragment["actions"]:
                if action["actionType"] == "SPAWN":
                    spawns[action["routeIndex"]].add((wave_index, action["key"]))

    matches, misses, unknown = [], [], []
    for table in ("routes", "extraRoutes"):
        for index, route in enumerate(level.get(table) or ()):
            refs = spawns[index] if table == "routes" else set()
            if route["motionMode"] == "E_NUM" and not refs:
                continue  # Empty route table slot.
            key = f"{table}/{index}"
            try:
                shared = sorted(footprint & route_tiles(route, navigation))
            except ValueError as exc:
                unknown.append(dict(route=key, reason=str(exc)))
                continue
            if shared:
                matches.append(dict(route=key, movement=route["motionMode"], start=cell(route["startPosition"]),
                                    end=cell(route["endPosition"]), cells=shared,
                                    wave_spawn_refs=sorted(refs)))
            else:
                misses.append(key)
    result.update(matches=matches, misses=misses, unresolved_routes=unknown)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", help="关卡代号或准确的 stage_id")
    parser.add_argument("--operator", required=True, help="干员名或 ID")
    parser.add_argument("--skill", help="携带的技能，例如 S2")
    parser.add_argument("--module", help="模组分支，省略表示无模组")
    parser.add_argument("--at", type=int, nargs=2, metavar=("ROW", "COL"), required=True)
    parser.add_argument("--direction", type=str.upper, choices=("UP", "DOWN", "LEFT", "RIGHT"), required=True)
    parser.add_argument("--active", action="store_true", help="使用技能生效时的几何范围")
    parser.add_argument("--state", type=Path, help="技能范围依赖的状态 JSON，例如含 relays 的对象")
    args = parser.parse_args()
    if not Path("arkengine/opening_scene.py").is_file():
        parser.error("请在模拟器仓库根目录运行")
    sys.path.insert(0, str(Path.cwd()))
    from arkengine.caster_catalog import MORPHEUS_NAMES, resolve_caster_loadout
    from arkengine.opening_scene import PinnedTables
    from arkengine.v080_tables import V080Tables

    try:
        tables = V080Tables() if args.operator.strip().casefold() in MORPHEUS_NAMES else PinnedTables()
        choices = lookup(tables, args.stage.strip().casefold())
        if len(choices) != 1:
            ids = [identity["stage_id"] for identity, _ in choices]
            parser.error(f"请从匹配的关卡中选定准确的 stage_id，候选为 {ids}")
        state = json.loads(args.state.read_text(encoding="utf-8-sig")) if args.state else {}
        if not isinstance(state, dict) or (args.state and not args.active):
            parser.error("--state 需要与 --active 一起使用，内容须为 JSON 对象")
        card = resolve_caster_loadout(tables, args.operator, args.skill, args.module)
        placement = dict(row=args.at[0], col=args.at[1], direction=args.direction)
        report = coverage(tables, *choices[0], card, placement, args.active, state)
        print(json.dumps(report, ensure_ascii=False, indent=2))
    except (KeyError, ValueError, OSError) as exc:
        parser.exit(2, f"查询路线覆盖失败：{exc}\n")


if __name__ == "__main__":
    main()
