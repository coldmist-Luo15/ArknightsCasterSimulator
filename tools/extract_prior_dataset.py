"""从正式入口复核胜例，导出按地图分组的机制需求与双通道真实射程训练数据。"""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import re

from arkengine.caster_stage import run_caster_stage
from arkengine.caster_catalog import MORPHEUS_NAMES
from arkengine.opening_scene import ordinary_fragment_anchor
from arkengine.replay_scope import combat_scope, DEPLOY
from .eval_seeds import read_json, write_json
from .placement_prior import BattleMap, load_profile, load_tables, MAP_FEATURES, MORPHEUS, ROLES, SITE_FEATURES, tags
from .seed_simulation import tables_for


from .placement_geometry import PURPOSES, purpose


def victories(paths):
    seen = set()
    rejected = []
    rechecked = {}
    for root in paths:
        for path in sorted(root.rglob("*.json") if root.is_dir() else [root]):
            if path.name != "request.json" and root.is_dir() and "examples" not in path.parts and root.name == "guides":
                continue
            q = read_json(path)
            if not isinstance(q, dict) or not {"squad", "actions", "stage_id"} <= q.keys():
                continue
            signature = json.dumps(q, sort_keys=True)
            if signature in seen:
                continue
            seen.add(signature)
            if q.get("scene_model") not in (None, "caster_combat"):
                rejected.append((str(path), "专项回放"))
                continue
            tables = tables_for(q)
            try:
                result = run_caster_stage(tables, q)
                scope = combat_scope(tables, q, result)
                if (result.get("stop") == "stage_victory_projected" and scope["status"]=="scenario_inputs"
                    and not scope["scenario_inputs"] and scope["fragment_start_frame"] != scope["native_fragment_start_frame"]
                    and scope["native_fragment_start_frame"] is not None):
                    native = ordinary_fragment_anchor(tables, q["stage_id"])
                    rechecked[str(path)] = dict(original=scope["fragment_start_frame"], native=native)
                    q = dict(q, clock=dict(q["clock"], fragment_start_frame=native))
                    tables.begin_scene()
                    result = run_caster_stage(tables, q)
                    scope = combat_scope(tables, q, result)
                    rechecked[str(path)]["native_stop"] = result.get("stop")
            except (ValueError, KeyError) as exc:
                rejected.append((str(path), str(exc)))
                continue
            if (result.get("stop") != "stage_victory_projected" or scope["combat_unresolved"] or
                scope["status"] != "observed" or any(a["participation"] == "support_only" for a in scope["operators"])
                or any(r["rule"] == "base_receiver_and_route_without_special_enemy_actions" for r in scope["applied_rules"])):
                rejected.append((str(path), f"{result.get('stop') or result.get('status')}/{scope['status']}"))
                continue
            yield path, q, tables, result, scope, rejected, rechecked
    yield None, None, None, None, None, rejected, rechecked


def deployments(q, result, scope, tables):
    events = result["events"]
    roster = {a["operator_id"]:a for a in scope["operators"] if a["participation"] == "observed"}
    picks = {}
    for pick in q["squad"]:
        card = load_profile(tables, pick)
        picks[card["operator_id"]] = card
    orders = [a for a in q["actions"] if a.get("kind", "deploy") == "deploy" and a.get("operator_id") in roster]
    successes = {(e["frame"], e.get("operator_id") or e.get("source") or result.get("operator_id"))
                 for e in events if e["kind"] in DEPLOY}
    orders = [a for a in orders if (a["frame"], a["operator_id"]) in successes]
    for i, a in enumerate(orders):
        uid, start = a["operator_id"], a["frame"]
        # Inspect this deployment's own combat lifetime; a later redeployment cannot lend it a hit.
        end = next((b["frame"] for b in orders[i+1:] if b["operator_id"] == uid), result["through_frame"]+1)
        leave = next((e["frame"] for e in events if start < e["frame"] < end and
                      e["kind"] in ("withdraw", "operator_defeated") and e.get("operator_id") == uid), end)
        segment = [e for e in events if start <= e["frame"] < end and e["frame"] <= leave]
        local = combat_scope(tables, q, dict(result, events=segment, through_frame=min(end-1, leave)))
        actor = next(x for x in local["operators"] if x["operator_id"] == uid)
        mine = [e for e in segment if (e.get("source") or e.get("operator_id")) == uid]
        sp = any(e["kind"]=="purgatory_sp" and e.get("granted",0)>0 and e.get("target")!=uid for e in mine)
        tanked = any(e.get("holder", e.get("target")) == uid and
                     (e.get("damage_q32", e.get("damage", 0)) or e.get("absorbed_q32", 0)) > 0 for e in segment)
        if not (actor["positive_hits"] or actor["blocked"] or actor["summons"] or sp or tanked):
            continue
        card = picks[uid]
        events_seen = " ".join(e["kind"] for e in mine)
        attack = actor["positive_hits"] > 0
        effects = [attack,
                   any(e.get("damage_type") in ("true", "REAL") or e.get("penetration_q32",0)>0 for e in mine),
                   any(k in events_seen for k in ("slow","stun","freeze","palsy","fear","bind","levitate","cold")),
                   "sleep" in events_seen, any(k in events_seen for k in ("res_down","resist","def_down","scorch")),
                   sp, tanked, bool(actor["blocked"] or actor["summons"]), attack and "first_cast" in actor]
        role = tags(card)
        labels = [int(supported and seen) for supported, seen in zip(role, effects)]
        yield (dict(operator_id=uid, skill=card["skill"], module=card["module"], module_level=card["module_level"],
                    potential=card["potential"], skill_level=card["skill_level"], level=card["level"], elite=card["elite"]),
               (a["row"],a["col"],a["direction"]), 0. if i == 0 else 1. if i == len(orders)-1 else .5, labels)


def label_sites(rows, actual, observed):
    """Only this phase earns a hit. A site proven in any phase cannot be a training negative."""
    negatives = []
    for row in rows:
        aliases = {(row["row"], row["col"], d) for d in row["directions"]}
        row["label"] = int(bool(aliases & actual))
        row["training"] = bool(row["label"])
        if not aliases & observed:
            negatives.append(row)
    return negatives


def read_placements(path):
    if path.suffix.lower() in {".yaml", ".yml"}:
        try:
            import yaml
        except ImportError as exc:
            raise ValueError("离线标准库支持 JSON 清单。读取 YAML 清单需要 PyYAML") from exc
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8-sig"))
        except yaml.YAMLError as exc:
            raise ValueError(f"{path} 的 YAML 格式无效，{exc}") from exc
    else:
        data = read_json(path)
    defaults = {k:v for k,v in data.items() if k != "placements"} if isinstance(data, dict) else {}
    rows = data.get("placements") if isinstance(data, dict) else data
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{path} 需要非空的 placements 数组")
    for index, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            raise ValueError(f"{path} 第 {index} 行需要一个站位对象")
        item = dict(defaults, **row)
        if item.get("verified", True) is not True:
            raise ValueError(f"{path} 第 {index} 行尚未核实")
        yield item


def parse_site(tile, direction):
    if isinstance(tile, str) and (match := re.fullmatch(r"([A-Z]+)([1-9][0-9]*)", tile.strip().upper())):
        row = 0
        for char in match[1]:
            row = row*26 + ord(char)-64
        at = (row-1, int(match[2])-1)
    elif isinstance(tile, dict):
        at = (tile["row"], tile["col"])
    elif isinstance(tile, list) and len(tile) == 2:
        at = tuple(tile)
    else:
        raise ValueError(f"无法识别游戏格位 {tile}")
    direction = str(direction).strip().upper()
    if any(type(n) is not int or n < 0 for n in at) or direction not in ("UP","DOWN","LEFT","RIGHT"):
        raise ValueError(f"无效的站位或朝向 {at} {direction}")
    return (*at, direction)


def extract(paths, *, negatives=6, seed=0, placement_lists=()):
    if not 5 <= negatives <= 10:
        raise ValueError("每个正样本需采 5 至 10 个合法负样本，格位不足时取全体")
    maps, grouped, contexts, sources = {}, defaultdict(set), {}, []
    for path, q, tables, result, scope, rejected, rechecked in victories(paths):
        if path is None:
            break
        records = list(deployments(q, result, scope, tables))
        if not records:
            rejected.append((str(path),"无可归属到实际部署的贡献"))
            continue
        stage = q["stage_id"]
        map_cfg = (stage,tuple(result.get("rune_ids",q.get("recal_rune_ids",()))),q.get("map_random_seed",0),q.get("battle_random_seed",0))
        if map_cfg not in contexts:
            contexts[map_cfg] = BattleMap(stage, q)
        context = contexts[map_cfg]
        signature = (context.map_key, tuple(context.global_features))
        # Equal map/rune features have one multi-label observation, independent of how many axes were archived.
        row = maps.setdefault(signature, dict(stage=stage, map_key=context.map_key, features=context.global_features,
                                               labels=[0]*len(ROLES)))
        for pick, at, phase, labels in records:
            row["labels"] = list(map(max, row["labels"], labels))
            grouped[map_cfg, json.dumps(pick, sort_keys=True), phase].add(at)
        sources.append(str(path))
    historical = []
    for path in placement_lists:
        for item in read_placements(path):
            stage = item["stage_id"]
            cfg = (stage, (), 0, "topology")
            if cfg not in contexts:
                contexts[cfg] = BattleMap(stage, topology_only=True)
            op = item.get("operator", item.get("operator_id"))
            table = load_tables("V080" if str(op).strip().casefold() in MORPHEUS_NAMES else "V079")
            if "skill" not in item:
                raise ValueError(f"{path} 缺少已核实的技能槽")
            card = load_profile(table, item)
            pick = {k:card[k] for k in ("operator_id","skill","module","module_level","potential","skill_level","level","elite")}
            if "purpose" in item:
                pick["purpose"]=purpose(item)
            at = parse_site(item["tile"], item["direction"])
            phase = item.get("phase", -1)
            roles = [item["role"]] if isinstance(item["role"], str) else item["role"]
            if (not isinstance(roles, list) or not roles or any(role not in ROLES for role in roles)
                    or type(phase) not in (int, float) or not (phase == -1 or 0 <= phase <= 1)):
                raise ValueError(f"{path} 的职能或部署阶段无效")
            grouped[cfg, json.dumps(pick, sort_keys=True), phase].add(at)
            evidence = dict(stage=stage, operator_id=card["operator_id"], skill=card["skill"], tile=list(at[:2]),
                direction=at[2], roles=roles, phase=phase, source=item.get("source", str(path)),
                score=item.get("score"), geometry="authored_base_routes", notes=contexts[cfg].notes)
            if evidence not in historical:
                historical.append(evidence)
    placements = []
    # Across replay seeds and deployments, never sample an observed positive of this loadout as a negative.
    positives = defaultdict(set)
    for (cfg, pick, _), sites in grouped.items():
        positives[contexts[cfg].map_key, pick].update(sites)
    replay_rng, historical_rng = Random(seed), Random(seed)
    signatures = set()
    for (cfg, pick_json, phase), actual in sorted(grouped.items()):
        pick = json.loads(pick_json)
        ctx = contexts[cfg]
        rng = historical_rng if ctx.topology_only else replay_rng
        table = load_tables("V080" if pick["operator_id"] == MORPHEUS else "V079")
        rows = ctx.sites(table, pick, phase)
        all_pos = positives[ctx.map_key, pick_json]
        neg = label_sites(rows, actual, all_pos)
        pos_count = sum(r["label"] for r in rows)
        if ctx.topology_only:
            legal = {(r["row"],r["col"],d) for r in rows for d in r["directions"]}
            if missing := actual-legal:
                raise ValueError(f"{cfg[0]} {pick['operator_id']} 的清单站位无法合法投影 {sorted(missing)}")
        if not pos_count:
            continue
        identity = sha256(json.dumps([ctx.map_key,pick_json,phase,rows],sort_keys=True).encode()).digest()
        if identity in signatures:
            continue
        signatures.add(identity)
        rng.shuffle(neg)
        neg.sort(key=lambda r:r["features"][0]+r["features"][4], reverse=True)
        n = min(len(neg), negatives*pos_count)
        hard = n//2
        for r in [*neg[:hard], *rng.sample(neg[hard:], n-hard)]:
            r["training"] = True
        tag=purpose(pick)
        placements.append(dict(stage=cfg[0], map_key=ctx.map_key, pick=pick, phase=phase, candidates=rows,
                               purpose=tag,purpose_features=[int(p==tag) for p in PURPOSES]))
        if ctx.topology_only:
            placements[-1]["geometry"] = "authored_base_routes"
    if not placements:
        raise ValueError("输入中没有可归属的胜局部署或经核实、可投影的历史站位")
    return dict(format=2, purposes=list(PURPOSES),map_features=list(MAP_FEATURES), placement_features=list(SITE_FEATURES), roles=list(ROLES),
                maps=list(maps.values()), placements=placements, sources=sources, rejected=rejected, native_clock_rechecks=rechecked,
                historical_placements=historical, sampling=dict(negatives_per_positive=negatives, seed=seed))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs", type=Path, nargs="+", default=[])
    p.add_argument("--placement-list", type=Path, action="append", default=[], help="经人工核实的 JSON 或 YAML 历史站位清单，可重复")
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--negatives", type=int, default=6)
    p.add_argument("--seed", type=int, default=0)
    a = p.parse_args()
    try:
        write_json(a.output, extract(a.inputs, negatives=a.negatives, seed=a.seed, placement_lists=a.placement_list))
    except (ValueError, KeyError, OSError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
