"""Map-independent geometry, threat exposure and loadout profiles for the placement prior."""
from collections import Counter, defaultdict, deque
from functools import lru_cache
from hashlib import sha256
import json
from math import hypot
from pathlib import Path
import re
import sys

from arkengine.caster_catalog import MORPHEUS, resolve_caster_loadout
from arkengine.caster_ranges import GLOBAL_DRONE_ACQUISITION
from arkengine.caster_prefabs import caster_prefab_evidence
from arkengine.eyja_ignition import ignition_circle_overlap
from arkengine.lin_incoming import CLIFF
from arkengine.morphs_kaltons import kalton_tile_options
from arkengine.elemental_casters import NECRAS
from arkengine.area_caster_skills import DUSK
from arkengine.necras_servants import permits_summon
from arkengine.opening_scene import PinnedTables
from arkengine.opening_spawns import first_fragment_action_frame
from arkengine.stage_route_cursor import stage_navigation
from arkengine.v080_tables import V080Tables
from .caster_damage_benchmark import RESULT as BENCHMARK

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"skills/arknights-timeline/scripts"))
from stage_brief import lookup
from stage_plans import placements, planning_scene, spawn_routes, SpawnRoute
from route_coverage import route_path

ROLES = ("主核输出", "真伤或法穿", "群体减速或控场", "沉睡打断", "减抗破防", "落地补技力", "高台抗伤", "召唤物阻挡", "全图或长手")
MAP_FEATURES = ("first_exit_frame_est", "mean_res", "max_res", "boss_total_hp", "concurrent_routes_peak",
                "ranged_enemy_fraction", "kalton_tiles", "cost_interval", "attack_speed_penalty", "banned_tile_fraction")
SITE_FEATURES = ("normal_range_routes", "normal_range_path_tiles", "normal_range_contact_frames", "normal_range_sp_contact_frames",
                 "skill_range_routes", "skill_range_elite_boss_frames", "skill_range_elite_boss_fraction", "skill_range_concurrent_peak",
                 "skill_range_last_three", "skill_range_kalton_tiles", "skill_range_straight_run", "skill_range_high_res_fraction",
                 "red_gate_distance", "blue_gate_distance", "ranged_exposure_frames", "deployment_phase", *ROLES)


@lru_cache(maxsize=2)
def load_tables(version):
    return V080Tables() if version == "V080" else PinnedTables()


def tags(card):
    """Classify the verified effects on this loadout. IDs and tile addresses never enter a model."""
    pieces = [card["skill_row"]["description"] if card["skill_row"] else "",
              *(t.get("description") or "" for t in card["base_talents"])]
    for part in (card.get("module_phase") or {}).get("parts", ()):
        for field in ("addOrOverrideTalentDataBundle", "overrideTraitDataBundle"):
            for row in (part.get(field) or {}).get("candidates") or ():
                pieces.extend(row.get(k) or "" for k in ("description", "additionalDescription", "overrideDescripton"))
    def active_clause(piece):
        clauses = re.split(r"装备技能([123])时", re.sub(r"<[^>]*>", "", piece))
        return clauses[0] + "".join(value for number, value in zip(clauses[1::2], clauses[2::2])
                                    if int(number) == card["skill"])
    skill_text, *talents = [active_clause(piece) for piece in pieces]
    text = " ".join((skill_text, *talents))
    # On-defeat, revival and retaliation effects need the trigger to actually occur.
    # They do not establish an offensive control slot before a squad or an axis exists.
    offensive = " ".join([skill_text, *(t for t in talents if not t.lstrip().startswith(
        ("被击倒时", "被击倒后", "倒地", "受到伤害时", "受到致命伤害时")))])
    grids = [g for area in (card.get("base_range"), card.get("skill_range")) if area for g in area["grids"]]
    branch = card["branch"]
    return [True, bool(re.search(r"真实伤害|伤害类型变为真实|无视.{0,32}法术抗性|法术穿透", text)),
            bool(re.search(r"停顿|束缚|晕眩|移动速度降低|移动速度-|移动速度\{[^}]*move_speed|寒冷|冻结|恐惧|麻痹|浮空", offensive)),
            bool(re.search(r"陷入沉睡|使(?:目标|敌人).{0,8}沉睡|施加.{0,6}沉睡", text)),
            bool(re.search(r"(?:降低|削弱).{0,12}(?:法术抗性|防御力)|(?:法术抗性|防御力)(?:降低|减少|-)", text)),
            bool(re.search(r"(部署|入场).{0,40}(术师|友方).{0,30}技力", text)),
            branch == "phalanx" or bool(re.search(r"抵挡伤害|抵消.{0,12}伤害|法术闪避|免受.{0,12}伤害", text)),
            card.get("operator_id") == DUSK or branch == "soulcaster" or bool(re.search(r"阻挡.{0,12}敌人", text) and re.search(r"召唤|召出", text)),
            card["skill_id"] in GLOBAL_DRONE_ACQUISITION or
            max((max(abs(c["col"]), abs(c["row"])) for c in grids), default=0) >= 4]


def load_profile(tables, pick):
    uid = pick.get("operator", pick.get("operator_id"))
    return resolve_caster_loadout(tables, uid, **{k:pick[k] for k in
        ("skill", "module", "module_level", "skill_level", "elite", "level", "potential") if k in pick})


def enemy_range(data):
    """会远攻的混合敌人也能威胁高台。护障等光环半径不属于攻击范围。"""
    if data["applyWay"]["m_value"] in ("RANGED", "ALL"):
        return max(0.0, data["rangeRadius"]["m_value"])
    return 0.0


def health_pools(key, data):
    """只计已在战斗入口实装的整条生命。扣点数仍按单个实例算。"""
    return 2 if (data.get("prefabKey", {}).get("m_value") or key) == CLIFF else 1


def native_profiles(tables, scene):
    if scene.enemies:
        return scene.enemies
    db = {e["Key"]:e["Value"] for e in tables.read("levels/enemydata/enemy_database.json")["enemies"]}
    def overlay(base, patch):
        if isinstance(patch, dict):
            if "m_defined" in patch:
                return patch if patch["m_defined"] or base is None else base
            return {**(base or {}), **{k:overlay((base or {}).get(k), v) for k,v in patch.items()}}
        return base if patch is None else patch
    profiles = {}
    for ref in scene.level["enemyDbRefs"]:
        uid = ref["id"]
        base = {}
        if ref["useDb"]:
            levels = [r for r in db.get(uid, ()) if r["level"] <= ref["level"]]
            if not levels or max(r["level"] for r in levels) != ref["level"]:
                raise ValueError(f"{uid} 等级 {ref['level']} 缺少入包敌人属性")
            for level in sorted(levels, key=lambda r:r["level"]):
                base = overlay(base, level["enemyData"])
        profiles[uid] = overlay(base, ref.get("overwrittenData") or {})
    return profiles


def graph_distance(walkable, gates):
    steps = dict.fromkeys(gates, 0)
    queue = deque(steps)
    while queue:
        r,c = queue.popleft()
        for pos in ((r+1,c),(r-1,c),(r,c+1),(r,c-1)):
            if pos not in steps and pos in walkable:
                steps[pos] = steps[r,c]+1
                queue.append(pos)
    return steps


def adjacent_distance(steps, pos):
    r,c = pos
    return steps.get(pos, min((steps[p]+1 for p in ((r+1,c),(r-1,c),(r,c+1),(r,c-1)) if p in steps), default=-1))


def peak(intervals, *, routes=False):
    events = sorted((t, delta, route) for lo, hi, route in intervals if hi > lo
                    for t, delta in ((lo, 1), (hi, -1)))
    counts = Counter()
    maximum = total = 0
    for _, delta, route in events:
        counts[route] += delta
        if not counts[route]:
            del counts[route]
        total += delta
        maximum = max(maximum, len(counts) if routes else total)
    return maximum


def uninterrupted_line(path, cells):
    longest = run = 0
    previous = heading = None
    for pos in path:
        step = (pos[0]-previous[0], pos[1]-previous[1]) if previous else None
        if pos not in cells:
            run = 0
        elif run and step != heading:
            run = 2
        else:
            run += 1
        longest = max(longest, run)
        previous, heading = pos, step
    return longest


def authored_routes(scene, notes):
    routes = []
    navigation = stage_navigation(scene)
    for table in ("routes", "extraRoutes"):
        for index, route in enumerate(scene.level.get(table) or []):
            name = f"{table}/{index}"
            try:
                path = tuple(route_path(route, navigation))
            except ValueError as exc:
                notes.append(f"{name} 的几何轨迹未解析，{exc}")
                continue
            if path:
                routes.append(SpawnRoute(name, path[0], path[-1], set(path), set(), route["motionMode"] == "WALK",
                                         Counter(), set(), "", {}, path=path))
    if not routes:
        raise ValueError("关卡没有可解析的路径")
    return routes


class BattleMap:
    def __init__(self, stage, request=None, *, topology_only=False):
        request = request or {}
        tables = load_tables("V079")
        matches = lookup(tables, stage.casefold())
        if len(matches) != 1:
            raise ValueError(f"关卡 {stage} 需要唯一的 stage_id，匹配 {[i['stage_id'] for i,_ in matches]}")
        self.identity, entry = matches[0]
        if request.get("stage_id", self.identity["stage_id"]) != self.identity["stage_id"]:
            raise ValueError("请求中的关卡与 --stage 不一致")
        if self.identity["mode"] == "crisis_v2" and self.identity["stage_id"] not in ("crisis_v2_04-01","crisis_v2_05-01") and any(request.get(k) for k in
                ("crisis_rune_ids", "rune_ids", "contract_ids", "recal_rune_ids")):
            raise ValueError("该主图指标尚未绑定到正式处理器，可读取未加词条的原图先验")
        self.notes = []
        tables.select_stage(self.identity["stage_id"])
        self.scene = scene = planning_scene(tables, self.identity, entry, request, self.notes)
        self.topology_only = topology_only
        self.routes = (authored_routes(scene, self.notes) if topology_only else
                       spawn_routes(tables, scene, request.get("battle_random_seed", 0), self.notes))
        self.enemies = {} if topology_only else native_profiles(tables, scene)
        self.level = lv = scene.level
        self.grid = {(r,c):scene.tile(r,c) for r in range(len(lv["mapData"]["map"]))
                     for c in range(len(lv["mapData"]["map"][0]))}
        # All contract variants and aliases of this base layout belong in one fold.
        base_map = tables.read("levels/"+entry["levelId"].lower()+".json")["mapData"]
        base_tiles = [[(r,c), base_map["tiles"][i]["tileKey"]]
                      for r, row in enumerate(reversed(base_map["map"])) for c, i in enumerate(row)]
        self.map_key = sha256(json.dumps(base_tiles).encode()).hexdigest()[:20]
        banned = {(p["row"],p["col"]) for p in lv.get("tilesDisallowToLocate") or ()}
        occupied = {(p["position"]["row"],p["position"]["col"]) for p in scene.predefines}
        opts = kalton_tile_options(caster_prefab_evidence(load_tables("V080"), MORPHEUS, 3))
        self.land = {p for p,t in self.grid.items() if p not in occupied and permits_summon(t, opts, p in banned)}
        walk = {p for p,t in self.grid.items() if t["passableMask"] == "ALL" and t["tileKey"] != "tile_hole"}
        self.red = graph_distance(walk, {r.entry for r in self.routes})
        self.blue = graph_distance(walk, {r.goal for r in self.routes})
        self.occupancy = defaultdict(list)
        self.exposure = Counter()
        # Keep identity and authored order for joint planning. These are deliberately
        # the same estimates as occupancy, never a replay or a deadline for pruning.
        self.trajectories = {}
        self.cache = {}
        # Movement exposure is a pre-combat estimate. Integrate authored route legs, waits,
        # wave/fragment offsets and versioned speed; each footprint uses the same estimator.
        self.global_features = None if topology_only else self._timing(tables, banned)

    def _timing(self, tables, banned, *, route_scale=False):
        lv = self.level
        origin = 0 if self.scene.recal else first_fragment_action_frame(lv, tables.fixed_timestep())
        origin -= round(30*lv["waves"][0]["fragments"][0]["preDelay"])
        by_wave = defaultdict(list)
        for route in self.routes:
            for spawn in route.spawns:
                by_wave[spawn.order[0]].append((route, spawn))
        res_total, ranges, exits, boss_hp, count = [], [], [], 0., 0
        streams = []
        self.elite_frames = 0
        for w, wave in enumerate(lv["waves"]):
            start = origin
            wave_end = origin
            for f, frag in enumerate(wave["fragments"]):
                start += round(30*frag["preDelay"])
                last = start
                for route, spawn in by_wave[w]:
                    if spawn.order[1] != f:
                        continue
                    e = self.enemies[spawn.enemy]
                    attr = e["attributes"]
                    speed, res = attr["moveSpeed"]["m_value"], attr["magicResistance"]["m_value"]
                    if route_scale and speed>0:
                        from arkengine.enemy_speed import move_attribute,movement_cap
                        speed=movement_cap(move_attribute(speed),lv["options"]["moveMultiplier"])
                    level = e["levelType"]["m_value"] if e["levelType"]["m_defined"] else "NORMAL"
                    elite = level in ("ELITE", "BOSS")
                    hp = attr["maxHp"]["m_value"]
                    radius = enemy_range(e)
                    count += 1
                    res_total.append(res)
                    ranges.append(radius)
                    boss_hp += hp * health_pools(spawn.enemy, e) if level == "BOSS" else 0
                    tick = start + round(30*spawn.order[2])
                    born = tick
                    last = max(last, tick)
                    path = self.trajectories[spawn.instance] = []
                    if speed <= 0:
                        self.notes.append(f"{spawn.enemy} 的静止时长由关卡事件决定，未计入移动停留估计")
                        continue
                    table,index = route.name.split("/")
                    authored = lv[table][int(index)]
                    waits = defaultdict(list)
                    ptr, current = 0, route.entry
                    for cmd in authored.get("checkpoints") or ():
                        if cmd["type"] in ("MOVE", "APPEAR_AT_POS"):
                            current = cmd["position"]["row"], cmd["position"]["col"]
                            if current in route.path[ptr:]:
                                ptr = route.path.index(current, ptr)
                        elif cmd["type"].startswith("WAIT"):
                            waits[ptr].append((cmd["type"], round(30*cmd["time"])))
                    for j, cell in enumerate(route.path):
                        end = tick
                        for kind, duration in waits[j]:
                            if kind == "WAIT_FOR_SECONDS":
                                end += duration
                            elif kind in ("WAIT_CURRENT_FRAGMENT_TIME", "WAIT_CURRENT_WAVE_TIME"):
                                end = max(end, (start if "FRAGMENT" in kind else origin)+duration)
                        if j+1 < len(route.path):
                            nxt = route.path[j+1]
                            distance = hypot(cell[0]-nxt[0], cell[1]-nxt[1])
                            if distance <= 1.5:  # appearance at a distant waypoint has no walked segment
                                end += 30*distance/speed
                        self.occupancy[cell].append((tick, end, route.name, elite, res))
                        path.append((cell, tick, end))
                        if elite:
                            self.elite_frames += end-tick
                        if radius > 0:
                            for tile in self.grid:
                                if hypot(cell[0]-tile[0], cell[1]-tile[1]) <= radius:
                                    self.exposure[tile] += end-tick
                        tick = end
                    exits.append(tick)
                    streams.append((born, tick, route.name))
                    wave_end = max(wave_end, tick)
                start = last+1
            wait = wave["maxTimeWaitingForNextWave"]
            origin = (min(wave_end, start+30*wait) if wait >= 0 else wave_end)+30*wave["postDelay"]
            if w+1 < len(lv["waves"]):
                origin += 30*lv["waves"][w+1]["preDelay"]
        aspd = 0.
        if self.scene.recal:
            aspd = 100-self.scene.recal.prepare_panel("", "CASTER", {"attackSpeed":100})["attackSpeed"]
        if not count:
            raise ValueError("本图没有可用于先验的已准入出兵")
        return [round(min(exits),1) if exits else -1, sum(res_total)/count, max(res_total), boss_hp,
                peak(streams, routes=True), sum(r>0 for r in ranges)/count, len(self.land),
                lv["options"]["costIncreaseTime"], aspd, len(banned)/len(self.grid)]

    def coverage(self, cells):
        key = frozenset(cells)
        if key not in self.cache and self.topology_only:
            touched = [r for r in self.routes if cells & r.cells]
            self.cache[key] = (len(touched), len(set().union(*(cells & r.cells for r in touched))),
                -1., -1., -1., -1., int(any(cells.intersection(r.path[-3:]) for r in touched)), len(cells & self.land),
                max((uninterrupted_line(r.path, cells) for r in touched), default=0), -1.)
        if key not in self.cache:
            intervals = [item for p in cells for item in self.occupancy.get(p, ())]
            frames = sum(hi-lo for lo,hi,*_ in intervals)
            elite = sum(hi-lo for lo,hi,_,e,_ in intervals if e)
            high = sum(hi-lo for lo,hi,_,_,r in intervals if r>=50)
            self.cache[key] = (len({route for _,_,route,_,_ in intervals}), len(cells & self.occupancy.keys()), frames,
                elite, elite/self.elite_frames if self.elite_frames else 0., peak([item[:3] for item in intervals]),
                int(any(cells.intersection(r.path[-3:]) for r in self.routes)), len(cells & self.land),
                max((uninterrupted_line(r.path, cells) for r in self.routes),default=0), high/frames if frames else 0.)
        return self.cache[key]

    def sites(self, tables, pick, phase, *, raw_sites=None):
        # The squad planner needs the exact footprints as well as their features.
        sites = raw_sites if raw_sites is not None else placements(
            tables, self.scene, [pick], self.notes,
            require_executor=self.identity["stage_id"] not in ("crisis_v2_04-01","crisis_v2_05-01"))
        result = []
        seen = {}
        if not sites:
            return result
        card = sites[0].card
        role = tags(card)
        ring_radius = None
        if card["skill_id"] == "skchr_blaze2_1":
            ring, = tables.read("battle/buff_template_data.json")["blaze2_s_1"]["eventToActions"]["ON_BUFF_TRIGGER"]
            ring_radius = ring["_rangeRadius"]
        for s in sites:
            if s.card["skill"] and not s.active:
                continue  # location-dependent effects require a resolved native projection
            active = s.active if s.card["skill"] else s.base
            if ring_radius is not None:
                center = dict(row=s.at[0], col=s.at[1])
                active = {(r,c) for r,c in self.grid
                          if ignition_circle_overlap(center, dict(row=r,col=c), ring_radius, 0.)}
            key = (s.at, frozenset(s.base), frozenset(active))
            if key in seen:
                seen[key]["directions"].append(s.direction)
                continue
            normal, skill = self.coverage(s.base), self.coverage(active)
            sp = (s.card.get("skill_row") or {}).get("spData", {}).get("spType")
            sp_contact = normal[2] if sp == "INCREASE_WHEN_ATTACK" else 0.
            contact = 0. if s.card["branch"] == "phalanx" else normal[2]
            features = [*normal[:2], contact, sp_contact, skill[0], *skill[3:], adjacent_distance(self.red, s.at),
                        adjacent_distance(self.blue, s.at), -1. if self.topology_only else self.exposure[s.at], phase, *map(int, role)]
            row = dict(row=s.at[0], col=s.at[1], direction=s.direction, directions=[s.direction], deploy_cost=s.cost, features=features)
            if ring_radius is not None:
                row["skill_projection_condition"] = "火圈由烛煌本人承载，按格心投影。其他友方成为最高生命宿主时须按其位置复算。"
            if s.card["operator_id"] == "char_4229_aphris":
                row["skill_projection_condition"] = "尚未部署中继器和转向队友，按直线投影。实战按当帧折线重算。"
            servant_spawn = s.card.get("skill_id") == "skchr_necras_1"
            if servant_spawn:
                row["skill_projection_condition"] = "仆役候选召唤区。实际爆炸中心由生成或升级时的位置确定。"
            if s.card["operator_id"] == DUSK:
                row["skill_projection_condition"] = "小自在首击按实际落点与朝向检查。仅列可选格，S3 同格刷新不增加阻挡人数。"
            if s.card["operator_id"] in (MORPHEUS, NECRAS, DUSK):
                row["summonable_in_base"] = sorted(s.landings)
            if role[ROLES.index("召唤物阻挡")]:
                # 当前已解析的合法落格不含未来占位，具体生成仍须回放。
                footprint = s.landings if s.card["operator_id"] in (MORPHEUS, NECRAS, DUSK) else active
                row["ground_routes_in_range"] = sum(r.ground and bool(footprint.intersection(r.path)) for r in self.routes)
            seen[key] = row
            result.append(row)
        return result
