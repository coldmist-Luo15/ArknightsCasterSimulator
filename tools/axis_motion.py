"""以原生出怪和移动代码估算无交战轨迹。只供战前部署，不把预计到门当作真实结算。"""

from collections import Counter, defaultdict
from copy import copy
from math import hypot

from arkengine.action_timeline import _cell
from arkengine.opening_spawns import first_fragment_action_frame, native_wave_schedule
from arkengine.route_timing import birth_timer, route_clock_snapshots
from arkengine.routes import compile_route
from arkengine.stage_route_cursor import StageRouteCursor, stage_navigation
from tools.placement_prior import enemy_range


def travel(scene, tables, nav, spawn, clocks, delay, paths):
    key = spawn["instance_id"]
    enemy = spawn["enemy_key"]
    index = spawn["route_index"]
    route = compile_route(scene, index, enemy)
    if not route["base_move_speed"] or route["base_move_speed"] < 0:
        raise ValueError("静止或事件移动")
    if any(c["kind"] == "UNSUPPORTED" for c in route["commands"]):
        raise ValueError("含事件检查点")
    birth = spawn["frame"]
    commands = route["commands"]
    absolute = any(c["kind"] in clocks for c in commands)
    signature = (enemy, index, birth if absolute else None, tuple(sorted(clocks.items())) if absolute else None)
    if signature in paths:
        return [(cell, birth + lo, birth + hi) for cell, lo, hi in paths[signature]]
    prefab = scene.enemies[enemy]["prefabKey"]["m_value"] or enemy
    start = tuple(route["start"][a] + route["spawn_offset"][b] for a, b in (("row", "y"), ("col", "x")))
    cursor = StageRouteCursor(
        route,
        commands[0]["source"],
        start,
        (0.0, 0.0),
        tables.enemy_steering(prefab),
        tables.fixed_timestep(),
        clocks,
        [],
        nav,
    )
    timer = birth_timer(dict(_delayToBorn=delay(enemy, index), _onlyDelayToBornOnTileStart=0))
    move = birth + 1 + timer["first_default_request_update"]
    spans = []
    # 只限制静态估计的工作量。未知路径回到带移速倍率的格距估计，不截断任何战斗。
    for f in range(birth, move + 30 * 300 + sum(round(c.get("seconds", 0) * 30) for c in commands)):
        if f >= move:
            _, escaped = cursor.step(f, key, cursor.normal, sample=False)
            if escaped:
                if not spans:
                    raise ValueError("无可见移动区间")
                paths[signature] = [(p, lo - birth, hi - birth) for p, lo, hi in spans]
                return spans
        if cursor.hidden:
            continue
        cell = _cell(*cursor.position)
        if spans and spans[-1][0] == cell and spans[-1][2] == f:
            spans[-1] = (cell, spans[-1][1], f + 1)
        else:
            spans.append((cell, f, f + 1))
    raise ValueError("未能在无交战模型中走到终点")


def project(board, tables, seed):
    scene = board.scene
    if not scene.enemies:
        return {}, ["未装载正式敌人，使用格距估计"]
    level = scene.level
    nav = stage_navigation(scene)
    dt = tables.fixed_timestep()
    admitted, _ = tables.for_combat(seed).admit_combat_actions(level)

    def delay(key, index=None):
        prefab = scene.enemies[key]["prefabKey"]["m_value"] or key
        fields = tables.enemy_birth(prefab)
        if fields["_onlyDelayToBornOnTileStart"]:
            if index is None:
                return None
            tile = scene.tile(**level["routes"][index]["startPosition"])
            if tile["tileKey"] not in ("tile_start", "tile_flystart"):
                return 0
        return fields["_delayToBorn"]

    def counts(key):
        excluded = scene.enemies[key]["notCountInTotal"]
        return not (excluded["m_defined"] and excluded["m_value"])

    options = (
        {}
        if scene.recal
        else dict(
            fragment_start_frame=first_fragment_action_frame(level, dt),
            enemy_counts=counts,
            story_skipped=lambda _: True,
        )
    )
    releases = {}
    result = {}
    notes = []
    paths = {}
    for _ in range(len(level["waves"]) + 1):
        schedule = native_wave_schedule(level, delay, dt, admitted=admitted, wave_releases=releases, **options)
        clocks = route_clock_snapshots(level, schedule, dt)
        previous = len(releases)
        for spawn in schedule["events"]:
            if spawn["kind"] != "spawn":
                continue
            key = spawn["instance_id"]
            if key in releases:
                continue
            try:
                spans = travel(
                    scene,
                    tables,
                    nav,
                    spawn,
                    clocks[spawn["wave_index"], spawn["fragment_index"]],
                    delay,
                    paths,
                )
            except (ValueError, KeyError) as exc:
                notes.append(f"{key} 无交战路径改用格距估计，{exc}")
                continue
            result[key] = spans
            releases[key] = spans[-1][2]
        if not schedule["pending"] or len(releases) == previous:
            if schedule["pending"]:
                notes.append(f"后续出兵依赖战斗事件，格距估计原因 {schedule['pending'].get('reason')}")
            break
    return result, list(dict.fromkeys(notes))


def refine(board, tables, seed=0):
    try:
        paths, notes = project(board, tables, seed)
    except (ValueError, KeyError) as exc:
        paths, notes = {}, [f"无交战推进未完成，改用带关卡移速的格距估计，{exc}"]
    board.notes.extend(notes)
    board.projected = set(paths) & board.trajectories.keys()
    board.nominal = set()
    for route in board.routes:
        table, index = route.name.split("/")
        raw = board.level[table][int(index)]
        if any((raw.get("spawnRandomRange") or {}).values()) or any(
            c.get("randomizeReachOffset") for c in raw.get("checkpoints") or []
        ):
            board.nominal.update(s.instance for s in route.spawns if s.instance in board.projected)
    if board.nominal:
        board.notes.append(
            f"{len(board.nominal)} 个敌人的出生或检查点含随机偏移，战前仅取给定偏移，不预抽战斗随机数。"
        )
    if len(board.projected) != len(board.trajectories):
        fallback = copy(board)
        fallback.trajectories = {}
        fallback.occupancy = defaultdict(list)
        fallback.exposure = Counter()
        fallback.notes = []
        fallback._timing(tables, set(), route_scale=True)
        board.trajectories.update(fallback.trajectories)
    board.trajectories.update({k: paths[k] for k in board.projected})
    # Keep raw trajectory observations separate from the trained prior's original
    # occupancy features. Do not change the input scale of an already fitted model.
    exposure = Counter()
    by_range = defaultdict(Counter)
    board.exposure_sources = defaultdict(list)
    board.incoming_cache = {}
    for route in board.routes:
        for enemy in route.spawns:
            unit = board.enemies[enemy.enemy]
            if radius := enemy_range(unit):
                for p, lo, hi in board.trajectories[enemy.instance]:
                    by_range[radius][p] += hi - lo
                    board.exposure_sources[radius, p].append((enemy.instance, lo, hi))
    for radius, by_cell in by_range.items():
        for cell, total in by_cell.items():
            for tile in board.grid:
                if hypot(cell[0] - tile[0], cell[1] - tile[1]) <= radius:
                    exposure[tile] += total
    return exposure


def incoming_windows(board, receiver):
    """按受击体半径缓存每格的远程暴露。保留相交的每个射手，不能把两人当一人。"""
    if receiver not in board.incoming_cache:
        windows = defaultdict(list)
        for (radius, p), shots in board.exposure_sources.items():
            for tile in board.grid:
                if hypot(p[0] - tile[0], p[1] - tile[1]) <= radius + receiver:
                    windows[tile].extend(shots)
        board.incoming_cache[receiver] = {
            tile: tuple(sorted(rows, key=lambda r: (r[1], r[0]))) for tile, rows in windows.items()
        }
    return board.incoming_cache[receiver]
