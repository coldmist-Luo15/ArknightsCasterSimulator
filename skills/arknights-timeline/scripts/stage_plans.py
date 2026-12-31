"""用实际准入的出兵路线、干员射程和地块生成可由整局检验的开荒方案。"""
from collections import Counter, defaultdict
from copy import deepcopy
from dataclasses import dataclass
from itertools import combinations, takewhile

from arkengine.area_caster_skills import APHRIS, DUSK
from arkengine.squad_dusk import freeling_options, ordered_tiles
from arkengine.baked_mount import single
from arkengine.elemental_casters import NECRAS
from arkengine.blocking import enemy_block_profile
from arkengine.caster_catalog import MORPHEUS, resolve_caster_loadout
from arkengine.caster_prefabs import caster_prefab_evidence
from arkengine.morphs_dreams import innate_dream_resistance
from arkengine.morphs_kaltons import kalton_tile_options
from arkengine.necras_servants import permits_summon
from arkengine.opening_cards import resolve_card, tile_permits_card
from arkengine.opening_scene import OpeningScene, load_opening_scene
from arkengine.opening_spawns import first_fragment_action_frame
from arkengine.recal_scene import load_recal_scene
from arkengine.stage_route_cursor import stage_navigation

from route_coverage import cell, placement_range, route_path


def default_picks(with_morpheus):
    picks = [{"operator": "艾雅法拉", "skill": 3, "module": "X"},
             {"operator": "伊芙利特", "skill": 2, "module": "X"}]
    if with_morpheus:
        picks[:0] = [{"operator": MORPHEUS, "skill": slot} for slot in (3, 2)]
    return picks


def planning_scene(tables, identity, stage, constraints, notes):
    uid = identity["stage_id"]
    if uid=="crisis_v2_04-01":
        from arkengine.arclight_scene import load_scene
        return load_scene(tables,constraints)
    if uid=="crisis_v2_05-01":
        from arkengine.dimo_scene import load_scene
        notes.append("字格的拓印、临时召唤和入水后的位移按本局战斗复核。静态路线只覆盖原生波次。")
        return load_scene(tables,constraints)
    runes = constraints.get("recal_rune_ids")
    if runes is not None:
        return load_recal_scene(tables, uid, runes)
    if identity["mode"] == "NORMAL":
        try:
            return load_opening_scene(tables=tables, stage_id=uid)
        except ValueError as exc:
            notes.append(str(exc))
    if identity["mode"] == "recal":
        notes.append("尚未指定全息词条，以下是原图几何。出兵和费用需按实选词条重算。")
    elif identity["mode"] == "crisis_v2":
        notes.append("主合约指标与满编同场尚待接入，以下只推演原图。")
    level = tables.read("levels/" + stage["levelId"].lower() + ".json")
    predefined = [unit for group in ("characterInsts", "tokenInsts")
                  for unit in (level.get("predefines") or {}).get(group) or () if not unit.get("hidden")]
    return OpeningScene(stage, level, {}, predefined, {}, {}, tables.source)


@dataclass
class PlannedSpawn:
    instance: str
    enemy: str
    order: tuple  # Wave, fragment and configured spawn offset in seconds, before movement.


@dataclass
class SpawnRoute:
    name: str
    entry: tuple
    goal: tuple
    cells: set
    checkpoints: set
    ground: bool
    enemies: Counter
    waves: set
    example_instance: str
    spawn_groups: dict
    path: tuple = ()
    spawns: tuple = ()
    entry_path: tuple = ()


def spawn_routes(tables, scene, seed, notes):
    level = scene.level
    admitted, _ = tables.for_combat(seed).admit_combat_actions(level)
    enemies, waves, groups = defaultdict(Counter), defaultdict(set), defaultdict(dict)
    spawns = defaultdict(list)
    for w, f, a in sorted(admitted):
        action = level["waves"][w]["fragments"][f]["actions"][a]
        if action["actionType"] == "SPAWN" and action["count"] > 0:
            key = ("extraRoutes" if action.get("useExtraRoute") else "routes", action["routeIndex"])
            enemies[key][action["key"]] += action["count"]
            waves[key].add(w)
            group = f"w{w}-f{f}-a{a}"
            groups[key][group] = action["key"]
            for n in range(action["count"]):
                offset = single(action["preDelay"] + single(n * action["interval"]))
                spawns[key].append(PlannedSpawn(f"{group}-n{n}", action["key"], (w, f, offset)))
    navigation = stage_navigation(scene)
    routes = []
    for (table, index), units in enemies.items():
        name = f"{table}/{index}"
        entries = level.get(table) or []
        if not 0 <= index < len(entries):
            notes.append(f"{name} 的路线记录缺失")
            continue
        route = entries[index]
        try:
            path = route_path(route, navigation)
            has_transfer = any(p["type"] in ("DISAPPEAR", "APPEAR_AT_POS") for p in route.get("checkpoints") or ())
            entry_path = route_path(route, navigation, entry_only=True) if has_transfer else path
        except ValueError as exc:
            notes.append(f"{name} 的轨迹待核对，{exc}")
            continue
        checkpoints = {cell(p["position"]) for p in route.get("checkpoints") or () if p["type"] == "MOVE"}
        routes.append(SpawnRoute(name, cell(route["startPosition"]), cell(route["endPosition"]), set(path),
                                 checkpoints, route["motionMode"] == "WALK", units, waves[table, index],
                                 next(iter(groups[table, index])) + "-n0", groups[table, index],
                                 path, tuple(spawns[table, index]), entry_path))
    if level.get("branches"):
        notes.append("条件分支出兵依赖关卡事件，候选覆盖仅统计主波次已准入的出兵。")
    return routes


@dataclass
class Site:
    card: dict
    at: tuple
    direction: str
    base: set
    active: set
    landings: set
    cost: int
    slots: int
    summon_block: int = 0

    def describe(self, focus):
        c = self.card
        return dict(operator=c["name"], operator_id=c["operator_id"], skill=c["skill"], module=c["module"],
                    elite=c["elite"], level=c["level"], potential=c["potential"], skill_level=c["skill_level"],
                    module_level=c["module_level"], row=self.at[0], col=self.at[1], direction=self.direction,
                    first_cost=self.cost, slots=self.slots, focus_in_base=focus in self.base,
                    focus_in_skill=focus in self.active, summonable_in_base=sorted(self.landings))


def placements(tables, scene, picks, notes, *, require_executor=True):
    grid = scene.level["mapData"]["map"]
    rows, cols = len(grid), len(grid[0])
    banned = {cell(p) for p in scene.level.get("tilesDisallowToLocate") or ()}
    occupied = {cell(u["position"]) for u in scene.predefines}
    tiles = {(r, c): scene.tile(r, c) for r in range(rows) for c in range(cols) if (r, c) not in occupied}
    result = []
    if scene.recal and require_executor:
        # 四个同场入口的可用干员并不相同。使用正式编辑器与回放共用的关卡分派。
        from tools.axis_native import SHARED

        battle = SHARED[scene.stage["stageId"]]
    for pick in picks:
        name = pick.get("operator", pick.get("operator_id"))
        card = resolve_caster_loadout(tables, name, **{k: pick[k] for k in
            ("skill", "module", "module_level", "skill_level", "elite", "level", "potential") if k in pick})
        uid = card["operator_id"]
        if uid in (scene.level.get("excludeCharIdList") or ()):
            notes.append(f"{card['name']} 被关卡禁用")
            continue
        equipment = {k: card[k] for k in ("elite", "level", "potential", "module", "module_level", "skill", "skill_level")}
        hand = resolve_card(tables, uid, **equipment)
        cost = hand["cost"]
        if scene.recal:
            if require_executor:
                try:
                    battle.factory(uid, card)
                except ValueError as exc:
                    notes.append(str(exc))
                    continue
            cost = int(scene.recal.prepare_panel(uid, "CASTER", card["panel_attributes"])["cost"])
        # 空图只投影当前几何。队友转向、中继延伸和仆役生成后的位置由实战重算。
        state = None
        landings = set()
        summon_block = 0
        if uid == APHRIS:
            state = dict(relays=[], allied_turns=[])
        elif card.get("skill_id") == "skchr_marcil_2":
            # 部署后的第一次开技没有升级使魔。第二次的扩展格不能提前算入。
            state = dict(upgraded=False)
        elif uid == NECRAS and card["skill"]:
            # Default 召唤在不开技能时也会发生。这里只取普攻范围内的合法格。
            # S1 的圆形伤害还依赖生成或升级时的仆役中心，不提前给爆炸计分。
            if card["skill"] == 1:
                state = dict(area="summon_tiles")
            evidence = caster_prefab_evidence(tables, uid, card["skill"], skill_level=card["skill_level"],
                                               module_id=card["module"], module_level=card["module_level"])
            selector, = (c["fields"]["_options"] for c in evidence["character"]["components"]
                         if c["script"] == "NecromancerQueueTileSelector"
                         and c["path"].startswith("Modes/Default/") and "/TrySpawnToken/" in c["path"])
            landings = {p for p, tile in tiles.items() if permits_summon(tile, selector, p in banned)}
        elif uid in (MORPHEUS, DUSK):
            evidence = caster_prefab_evidence(tables, uid, card["skill"])
            selector = kalton_tile_options(evidence) if uid == MORPHEUS else freeling_options(evidence)
            token_id, = evidence["tokens"]
            phase = tables.read("excel/character_table.json")[token_id]["phases"][card["elite"]]
            summon_block = phase["attributesKeyFrames"][-1]["data"]["blockCnt"]
            landings = {p for p, tile in tiles.items() if permits_summon(tile, selector, p in banned)}
        for pos, tile in tiles.items():
            if pos in banned or not tile_permits_card(hand, tile):
                continue
            for heading in ("RIGHT", "UP", "LEFT", "DOWN"):
                place = dict(row=pos[0], col=pos[1], direction=heading)
                base = set(placement_range(tables, card, place, rows, cols)["cells"])
                active = placement_range(tables, card, place, rows, cols, True, state=state) if card["skill"] else {}
                if active.get("reason") and active["reason"] not in notes:
                    notes.append(active["reason"])
                possible = base & landings
                if uid == DUSK and card["module"] == "uniequip_003_dusk" and card["module_level"] >= 2:
                    # First hit only. Exclude occupied tiles before taking the first two in facing order.
                    possible = {tile for origin in base for tile in
                                [p for p in ordered_tiles(origin, heading) if p != pos and p in landings][:2]}
                result.append(Site(card, pos, heading, base, set(active.get("cells", ())),
                                   possible - {pos}, cost, hand["slots"], summon_block))
    return result


def distance(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def summon_handoff(routes, keeper, focus, profiles, cannot_hold):
    """Find an earlier kill on the desired tile for an ordinary, unstacked Kalton."""
    approaches = {r.name: set(r.path[:r.path.index(focus)]) for r in routes
                  if focus in r.path and focus not in (r.entry, r.goal)}
    passing = [(spawn, route) for route in routes if route.name in approaches
               for spawn in route.spawns if spawn.enemy in profiles]
    first_spawn = {}
    for spawn, _ in passing:
        if spawn.enemy not in first_spawn or spawn.order < first_spawn[spawn.enemy]:
            first_spawn[spawn.enemy] = spawn.order

    tiers = {"BOSS": 2, "ELITE": 1}

    def can_set_up(earlier_key, later_key):
        early, late = profiles[earlier_key], profiles[later_key]
        return (early["hp"] <= late["hp"] and early["life_cost"] <= late["life_cost"]
                and tiers.get(early["level"], 0) <= tiers.get(late["level"], 0))

    first_setup = {}
    for key in first_spawn:
        required = profiles[key]["required_block"]
        if key not in cannot_hold and required is not None and required <= keeper.summon_block:
            first_setup[key] = min(order for early, order in first_spawn.items() if can_set_up(early, key))
    targets = [(spawn, route) for spawn, route in passing if route.ground and spawn.enemy in first_setup
               and first_setup[spawn.enemy] < spawn.order]
    if not targets:
        return None

    def block_priority(pair):
        spawn, _ = pair
        enemy = profiles[spawn.enemy]
        tier = tiers.get(enemy["level"], 0)
        return -enemy["life_cost"], -tier, -enemy["hp"], spawn.order, spawn.instance

    later, later_route = min(targets, key=block_priority)

    def setup_priority(pair):
        spawn, route = pair
        wave, fragment, seconds = spawn.order
        early_coverage = len(approaches[route.name] & keeper.base)
        return -wave, -fragment, profiles[spawn.enemy]["hp"], early_coverage, -seconds, spawn.instance

    earlier, approach = min(((spawn, route) for spawn, route in passing
                             if spawn.order < later.order and can_set_up(spawn.enemy, later.enemy)), key=setup_priority)
    before_tile = approaches[approach.name]

    def describe(spawn, route):
        wave, fragment, seconds = spawn.order
        return dict(instance=spawn.instance, enemy_key=spawn.enemy, route=route.name,
                    wave=wave, fragment=fragment, configured_offset_seconds=seconds, **profiles[spawn.enemy])

    setup, target = describe(earlier, approach), describe(later, later_route)
    proposal = dict(setup_target=setup, block_target=target, kill_tile=focus,
                    unstacked_block_capacity=keeper.summon_block,
                    owner_early_attack_cells=sorted(before_tile & keeper.base),
                    decision=f"争取让{setup['name']}走到 {focus} 再击杀，在该格召唤卡尔顿接{target['name']}。",
                    conditions="按配置出兵顺序提出。须在该格先击杀前者，还有召唤名额、落点可用，后者抵达时卡尔顿仍有足够阻挡数。",
                    if_already_held="若该格现有的卡尔顿能撑到后者抵达且阻挡数足够，可提前清掉前者。")
    return proposal, approach.entry, before_tile


def choose_plans(routes, sites, slots, max_operators, cannot_hold, can_dream, profiles=None):
    if not sites or not routes or not slots:
        return []
    sites = [s for s in sites if s.slots <= slots]
    by_cell = defaultdict(list)
    for route in routes:
        for pos in route.cells - {route.entry, route.goal}:
            by_cell[pos].append(route)
    ground = {p: [r for r in group if r.ground and any(e not in cannot_hold for e in r.enemies)]
              for p, group in by_cell.items()}
    summoners = [s for s in sites if s.card["operator_id"] == MORPHEUS]
    possible = set().union(*(s.landings for s in summoners))
    summon_focus = [p for p in possible if ground.get(p)]
    coverage = ground if summon_focus else by_cell
    focus_cells = summon_focus or [p for p in by_cell if any(p in s.base for s in sites)]
    if not focus_cells:
        return []

    def anchor_score(pos):
        group = coverage[pos]
        counts = [sum(n for e, n in r.enemies.items() if not summon_focus or e not in cannot_hold) for r in group]
        return (len({r.entry for r in group}), sum(counts),
                sum(n for r, n in zip(group, counts) if pos in r.checkpoints),
                -min(distance(pos, r.goal) for r in group), pos)

    focus = max(focus_cells, key=anchor_score)
    holding = [s for s in (summoners if summon_focus else sites)
               if focus in (s.landings if summon_focus else s.base)]
    group = coverage[focus]

    def hold_score(site):
        return (min(len(site.base & r.cells) for r in group),
                len(site.base & by_cell.keys()), -distance(site.at, focus), -site.cost)

    holding.sort(key=hold_score, reverse=True)
    keeper = holding[0]
    entries = sorted({r.entry for r in group})
    hold = dict(kind="hold_junction", objective="summon_and_block" if summon_focus else "cover_routes",
                focus=focus, entries=entries, assignments=[keeper.describe(focus)], route_ids=[r.name for r in group],
                enemies=sorted({key for r in group for key in r.enemies if not summon_focus or key not in cannot_hold}),
                waves=sorted(set.union(*(r.waves for r in group))),
                prediction=("首轮技能前因击倒敌人在候选格生成第一只卡尔顿，它随后挡住一名敌人。"
                            if summon_focus else "同一高台在交汇处先后有效命中所列路线上的敌人。"),
                check=("对照首只 kalton_spawn 的位置、实际 register_block 对象与首漏帧。"
                       if summon_focus else "对照各入口敌人的首次实际命中与首漏。"))
    # Retain a legal alternative for each facing without flooding the report with equivalent tiles.
    facings = {}
    for site in holding:
        if site.card is keeper.card and site.direction != keeper.direction:
            facings.setdefault(site.direction, site)
    hold["other_facings"] = [s.describe(focus) for s in facings.values()]
    handoff = summon_handoff(routes, keeper, focus, profiles, cannot_hold) if summon_focus and profiles else None
    if handoff:
        hold["summon_handoff"], setup_entry, before_tile = handoff
    plans = [hold]
    by_entry = defaultdict(set)
    for pos, paths in by_cell.items():
        starts = {r.entry for r in paths}
        if len(starts) == 1 and pos != focus:
            by_entry[next(iter(starts))].add(pos)
    # Cells before a merge are candidates for shifting fire out of the shared kill zone.
    choices = []
    for entry, lane in sorted(by_entry.items()):
        for site in sites:
            covered = site.base & lane
            if not covered or site.at == keeper.at:
                continue
            pair = (max_operators >= 2 and site.slots + keeper.slots <= slots
                    and site.card["operator_id"] != keeper.card["operator_id"] and site.at != focus)
            protect = (-len(site.base & before_tile), entry != setup_entry) if pair and handoff else (0, False)
            choices.append(((pair, *protect, len(covered), -min(distance(entry, p) for p in covered), -site.cost),
                            site, entry, covered))
    if choices:
        rank, front, entry, cells = max(choices, key=lambda item: item[0])
        first = min(cells, key=lambda p: (distance(entry, p), p))
        assignments = [front.describe(first)]
        if rank[0]:
            assignments.append(keeper.describe(focus))
        front_plan = dict(kind="split_lanes" if rank[0] else "intercept_lane", focus=first,
                          entries=[entry], assignments=assignments, route_ids=[r.name for r in routes if r.entry == entry],
                          prediction="这路先受到有效攻击，抵达交汇处时与另一路争抢的火力减少。",
                          check="同种子比较前路敌人到交汇前的受击、后路首漏及第二人的到费帧。"
                          if rank[0] else "同种子比较前路首次受击和其余路线最早进点的敌人。")
        if rank[0] and handoff:
            front_plan["summon_handoff"] = dict(hold["summon_handoff"], partner=front.card["operator_id"],
                                                partner_early_attack_cells=sorted(front.base & before_tile))
        plans.append(front_plan)
    # A sleep plan needs a target with both native statuses available. Rank the longest
    # contact with that route so the repeated chance to trigger S2 can be tested in combat.
    dream_choices = []
    for route in routes:
        targets = route.enemies.keys() & can_dream
        if not targets:
            continue
        for site in summoners:
            if site.card["skill"] != 2:
                continue
            exposure = site.active & (route.cells - {route.entry, route.goal})
            if exposure:
                rank = (len(exposure), sum(route.enemies[e] for e in targets), -site.cost)
                dream_choices.append((rank, site, route, targets, exposure))
    if dream_choices:
        _, site, route, targets, exposure = max(dream_choices, key=lambda choice: choice[0])
        first = min(exposure, key=lambda p: (distance(route.entry, p), p))
        plans.append(dict(kind="sleep_lane", objective="nightmare_on_route", focus=first, entries=[route.entry],
                          assignments=[site.describe(first)], route_ids=[route.name], enemies=sorted(targets),
                          spawn_groups=sorted(k for k, e in route.spawn_groups.items() if e in targets),
                          prediction="二技能期间这路至少有一名目标进入噩梦，控制时间可让另一波先通过。",
                          check="查该路实际进入噩梦的敌人与帧，另查惊醒和自然结束的原因，再看首漏。"))
    return plans


def entry_crossfire(routes, sites, slots, cap, scene, targets):
    """Find overlapping normal attack grids at the spawn or its first step."""
    if cap < 2:
        return None
    attackers = [s for s in sites if s.card["branch"] != "phalanx" and s.slots <= slots]

    def target_rank(spawn):
        data = scene.enemies.get(spawn.enemy)
        if not data:
            return (0, 0)
        return (data["lifePointReduce"]["m_value"],
                {"BOSS": 2, "ELITE": 1}.get(scene.enemy_level(spawn.enemy), 0))

    best_rank, best_plan = None, None
    for route in routes:
        candidates = [s for s in route.spawns if not targets or s.instance in targets or s.enemy in targets]
        if not candidates:
            continue

        spawn = max(sorted(candidates, key=lambda s: s.order), key=target_rank)
        priority = target_rank(spawn)
        # A later loop, a return through the gate or a teleport is a separate firing opportunity.
        seen, approach = set(), []
        for pos in route.entry_path:
            if pos == route.goal or pos in seen:
                break
            seen.add(pos)
            approach.append(pos)
        if not approach:
            continue
        for step, focus in enumerate(approach[:2]):
            path = approach[step:]
            coverage = [(site, sum(1 for _ in takewhile(site.base.__contains__, path)))
                        for site in attackers if focus in site.base]
            for (left, n), (right, m) in combinations(coverage, 2):
                if (left.card["operator_id"] == right.card["operator_id"] or left.at == right.at
                        or left.slots + right.slots > slots):
                    continue
                shared = min(n, m)
                cost = left.cost + right.cost
                rank = (priority, shared, -step, -cost, *(-v for v in spawn.order))
                if best_rank is not None and rank <= best_rank:
                    continue
                best_rank = rank
                best_plan = dict(kind="entry_crossfire", objective="burst_at_entry", focus=focus,
                                 entries=[route.entry], route_ids=[route.name], enemies=[spawn.enemy],
                                 target=dict(instance=spawn.instance, enemy_key=spawn.enemy, wave=spawn.order[0],
                                             fragment=spawn.order[1], configured_offset_seconds=spawn.order[2]),
                                 assignments=[s.describe(focus) for s in (left, right)], steps_from_entry=step,
                                 shared_route_cells=path[:shared], combined_first_cost=cost,
                                 prediction="目标离开这段共同射程前，两名术师有机会集火并击杀它。",
                                 check="确认两人到费入场、目标可选及技能状态，从此时算到离开末格，扣掉抢靶和来不及落地的攻击。若伤害不足，比较拖住它先清另一批。")
    return best_plan


def plan_stage(tables, identity, row, constraints, picks, entry_target=None):
    notes = []
    if constraints.get("stage_id", identity["stage_id"]) != identity["stage_id"]:
        raise ValueError("请求中的 stage_id 与要推演的地图不一致")
    scene = planning_scene(tables, identity, row, constraints, notes)
    seed = constraints.get("battle_random_seed", 0)
    opts = scene.level["options"]
    squad_limit = scene.recal.squad_limit if scene.recal else 13
    cap = constraints.get("max_operators", squad_limit)
    life_loss = constraints.get("max_life_loss", opts["maxLifePoint"] - 1)
    if type(cap) is not int or not 1 <= cap <= squad_limit:
        raise ValueError(f"本关可用的编队人数上限须在 1 至 {squad_limit} 之间")
    if type(life_loss) is not int or not 0 <= life_loss < opts["maxLifePoint"]:
        raise ValueError(f"允许损失的生命须在 0 至 {opts['maxLifePoint'] - 1} 之间")
    routes = spawn_routes(tables, scene, seed, notes)
    sites = placements(tables, scene, picks, notes)
    slots = max(0, opts["characterLimit"] - sum(scene.predefine_slot_costs.values()))
    resistance, profiles = {}, {}
    if any(s.card["operator_id"] == MORPHEUS for s in sites):
        for key in sorted({e for route in routes for e in route.enemies}):
            enemy = scene.enemies.get(key)
            if enemy is not None:
                prefab = enemy["prefabKey"]["m_value"] or key
                sleep, dream, free = innate_dream_resistance(tables, enemy, prefab)
                airborne = enemy["motion"]["m_value"] == "FLY"
                resistance[key] = dict(sleep_immune=sleep, nightmare_immune=dream, block_free=free,
                                       airborne=airborne)
                attr = enemy["attributes"]
                required_block = None
                if not free and not airborne:
                    try:
                        block = enemy_block_profile(tables, prefab)
                    except (KeyError, ValueError, FileNotFoundError):
                        notes.append(f"{key} 的阻挡配置缺失，无法指定给单只卡尔顿接手。")
                    else:
                        if not block["special_condition"]["_type"] and not block["specific_mask"]:
                            volume = attr["blockVolume"]["m_value"]
                            required_block = volume if volume >= 0 else block["base_volume"]
                if attr["maxHp"]["m_value"] > 0:
                    profiles[key] = dict(name=enemy["name"]["m_value"] or key, hp=attr["maxHp"]["m_value"],
                                         level=scene.enemy_level(key), life_cost=enemy["lifePointReduce"]["m_value"],
                                         required_block=required_block)
            else:
                resistance[key] = None
    if any(flags is None for flags in resistance.values()):
        notes.append("部分敌人缺少本关属性，这些敌人只计入火力覆盖，尚待确认阻挡资格。")
    cannot_hold = {k for k, flags in resistance.items() if not flags or flags["block_free"] or flags["airborne"]}
    max_block = max((s.summon_block for s in sites), default=0)
    cannot_hold.update(key for key, enemy in profiles.items()
                       if enemy["required_block"] is None or enemy["required_block"] > max_block)
    can_dream = {k for k, flags in resistance.items() if flags and not flags["sleep_immune"] and not flags["nightmare_immune"]}
    plans = choose_plans(routes, sites, slots, cap, cannot_hold, can_dream, profiles)
    targets = set()
    if entry_target is not None:
        targets.add(entry_target)
        targets.update(key for key, unit in scene.enemies.items() if unit["name"]["m_value"] == entry_target)
    gate = entry_crossfire(routes, sites, slots, cap, scene, targets)
    if gate:
        plans.append(gate)
    elif entry_target is not None:
        if any(s.instance in targets or s.enemy in targets for route in routes for s in route.spawns):
            notes.append(f"{entry_target} 的出生路线与当前编队、人数和部署位缺少双人门前交叉火力。")
        else:
            notes.append(f"已读到的准入路线中没有 {entry_target}，请按敌人 ID 或出兵实例选择。")
    if not plans:
        notes.append("准入路线与所选编队缺少可比较的合法站位。")
    for plan in plans:
        # Expose actual native IDs from distinct entries for the existing per-enemy comparison.
        examples = {}
        for route in routes:
            if route.name in plan["route_ids"]:
                examples.setdefault(route.entry, route.example_instance)
        if plan.get("target"):
            plan["inspect_instances"] = [plan["target"]["instance"]]
        elif plan.get("spawn_groups"):
            plan["inspect_instances"] = [plan["spawn_groups"][0] + "-n0"]
        else:
            plan["inspect_instances"] = list(examples.values())
        plan["settlement_check"] = f"从 F0 连续复跑到结算，允许损失至多 {life_loss} 点生命。"
        if (identity["mode"] == "NORMAL" and len(plan["assignments"]) > 1
                and any(s["operator_id"] == MORPHEUS for s in plan["assignments"])):
            plan["execution_note"] = "普通图的莫菲丝可与夜烟 S2、爱丽丝 S2、术师阿米娅 S3、炎狱炎熔 S1 自主合队，其余队友按实际回放核对。"
    return dict(stage=identity, model_version=tables.data_version, battle_random_seed=seed,
                rune_ids=scene.recal.rune_ids if scene.recal and identity['mode']!='NORMAL' else constraints.get("recal_rune_ids"),
                native_fragment_start_frame=0 if scene.recal else first_fragment_action_frame(scene.level, tables.fixed_timestep()),
                constraints=dict(max_operators=cap, available_slots=slots, initial_cost=opts["initialCost"],
                                 initial_life=opts["maxLifePoint"], max_life_loss=life_loss),
                evaluated_loadouts=picks, routed_spawns=sum(r.enemies.total() for r in routes), plans=plans,
                morpheus_innate_resistance=resistance,
                scope="依据当前地图和选定种子的静态候选。费用、动态封格、索敌、有效命中和实际漏敌由整局验证。",
                notes=list(dict.fromkeys(notes)))


def verify_plans(tables, result, request):
    """Keep the player's loadouts, seeds, timings and subsequent redeployments in each full replay."""
    from arkengine.caster_stage import run_caster_stage
    from arkengine.replay_scope import combat_scope

    if not request.get("actions") or not request.get("squad"):
        raise ValueError("--verify 需要一份含编队与操作的 --request")
    native = deepcopy(request)
    native.pop("end_frame", None)
    native.update(stage_id=result["stage"]["stage_id"], scene_model="caster_combat")
    anchor = result["native_fragment_start_frame"]
    if anchor is None:
        raise ValueError("本关缺少用于原图时钟验证的首片段")
    native["clock"] = {**native.get("clock", {}), "fragment_start_frame": anchor, "spawn_schedule": "native_wave"}
    native["clock"].setdefault("cost_input_order", "cost_before_input")
    native.setdefault("movement", {"first_born_tick_delay_frames": 1})
    result["verification_clock"] = dict(battle_start_frame=0, fragment_start_frame=anchor,
        input_fragment_start_frame=request.get("clock", {}).get("fragment_start_frame"), run_to_settlement=True)
    targets = result["constraints"]
    for plan in result["plans"]:
        trial = deepcopy(native)
        deploys = {}
        attempts = Counter()
        for action in sorted(trial["actions"], key=lambda a: a["frame"]):
            if action.get("kind", "deploy") == "deploy":
                uid = action.get("operator_id")
                deploys.setdefault(uid, action)
                attempts[uid, action["frame"]] += 1
        missing = [s["operator_id"] for s in plan["assignments"] if s["operator_id"] not in deploys]
        if missing:
            plan["trial"] = dict(status="missing_deployment", operators=missing)
            continue
        for site in plan["assignments"]:
            deploys[site["operator_id"]].update({k: site[k] for k in ("row", "col", "direction")})
        tables.begin_scene()
        try:
            replay = run_caster_stage(tables, trial)
        except (KeyError, ValueError) as exc:
            plan["trial"] = dict(status="unresolved", reason=str(exc))
            continue
        scope = combat_scope(tables, trial, replay)
        life = replay.get("remaining_life")
        stop = replay.get("stop", replay.get("status"))
        settled = stop in ("stage_victory_projected", "stage_defeat", "stage_defeated")
        life_goal = (stop == "stage_victory_projected" and targets["initial_life"] - life <= targets["max_life_loss"]
                     if settled and isinstance(life, int) else None)
        roster = len(scope["operators"])
        roster_goal = roster <= targets["max_operators"]
        actors = {a["operator_id"]: a for a in scope["operators"]}
        deployments = []
        for site in plan["assignments"]:
            uid = site["operator_id"]
            frame = deploys[uid]["frame"]
            actor = actors[uid]
            first = actor.get("first_deploy", {}).get("frame")
            accepted = None
            if attempts[uid, frame] == 1:
                if first is not None:
                    accepted = first == frame
                elif actor.get("first_rejection", {}).get("frame") == frame:
                    accepted = False
            deployments.append(dict(operator_id=uid, frame=frame, accepted=accepted,
                                    row=site["row"], col=site["col"], direction=site["direction"]))
        placement_checks = {d["accepted"] for d in deployments}
        placed = False if False in placement_checks else None if None in placement_checks else True
        events = replay.get("events", [])
        exits = replay.get("escapes") or [dict(instance=e["target"], frame=e["frame"])
                                          for e in events if e.get("kind") == "enemy_escaped"]
        trial_result = dict(status=stop, through_frame=replay.get("through_frame"), remaining_life=life,
                            roster_size=roster, roster_goal_met=roster_goal, life_goal_met=life_goal,
                            deployments=deployments,
                            verified_clear=(roster_goal and life_goal and placed) if scope["status"] == "observed" else None,
                            first_escape=min(exits, key=lambda e: e["frame"]) if exits else None, combat_scope=scope)
        if plan.get("objective") == "summon_and_block":
            first = next((e for e in events if e.get("kind") == "kalton_spawn"), None)
            cast = next((e for e in events if e.get("kind") == "morphs_skill_start"), None)
            block = next((e for e in events if e.get("kind") == "register_block"
                          and first and e.get("holder") == first["servant"]), None)
            met = bool(first and first.get("reason") == "enemy_defeated" and tuple(first["position"]) == tuple(plan["focus"])
                       and (not cast or first["frame"] < cast["frame"]) and block)
            trial_result["first_summon_held_focus"] = met if met or settled else None
        elif plan.get("objective") == "nightmare_on_route":
            dream = next((e for e in events if e.get("kind") == "nightmare_start"
                          and e["target"].rsplit("-n", 1)[0] in plan["spawn_groups"]), None)
            trial_result["nightmare_on_route"] = bool(dream) if dream or settled else None
            trial_result["first_nightmare_on_route"] = dream
        plan["trial"] = trial_result
