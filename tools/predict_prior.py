"""读新图的机制需求，列出每个职能的候选技能和真实普攻、技能双通道站位。"""
import argparse
from pathlib import Path

from .eval_seeds import read_json, write_json
from .light_model import score
from .placement_geometry import NAMES, geometry, purpose, rank_score
from .placement_prior import BENCHMARK, BattleMap, MAP_FEATURES, MORPHEUS, ROLES, SITE_FEATURES, load_profile, load_tables, tags
from export_timeline import position


PRESSURE_PROBE = Path(__file__).resolve().parents[1]/"mechanics/prior-resistance-75.json"
SITE_ORDER = {
    "群体减速或控场": ("skill_range_concurrent_peak", "skill_range_elite_boss_frames"),
    "沉睡打断": ("skill_range_elite_boss_frames", "skill_range_routes"),
    "减抗破防": ("skill_range_elite_boss_frames", "normal_range_contact_frames"),
    "召唤物阻挡": ("ground_routes_in_range", "skill_range_concurrent_peak"),
    "全图或长手": ("skill_range_routes", "skill_range_concurrent_peak"),
}


def key_for(row):
    return row.get("operator_id", row.get("operator")), row["skill"], row["module"]


def ranked_sites(ctx, tables, pick, phase, model):
    results = []
    tag = purpose(pick)
    residual = model.get("kind") == "purpose_geometry_residual"
    for s in ctx.sites(tables, pick, phase):
        values = dict(zip(SITE_FEATURES, s["features"], strict=True))
        prob, contrib = rank_score(model,s,tag,explain=True)
        inputs = s["features"]
        if residual:
            baseline, inputs, _ = geometry(s, tag)
        top=sorted(zip(model["features"],inputs,contrib,strict=True),key=lambda v:abs(v[2]),reverse=True)[:3]
        projection = {name: values[name] for name in dict.fromkeys(f for dims in SITE_ORDER.values() for f in dims)
                      if name in values}
        projection["ground_routes_in_range"] = s.get("ground_routes_in_range", 0)
        row = dict(row=s["row"], col=s["col"], tile=position(s["row"],s["col"]),
                   direction=s["direction"], equivalent_directions=s["directions"], score=prob,purpose=tag,
                   top_features=[dict(feature=n,value=v,logit_contribution=c) for n,v,c in top],
                   normal_routes=values["normal_range_routes"],skill_routes=values["skill_range_routes"],
                   kalton_tiles=values["skill_range_kalton_tiles"], deploy_cost=s["deploy_cost"], projection=projection)
        if "skill_projection_condition" in s:
            row["skill_projection_condition"] = s["skill_projection_condition"]
        if residual:
            row.update(geometry_score=baseline, residual_adjustment=prob-baseline)
            # Preserve the historical key for JSON consumers while labeling the score scale.
            for feature in row["top_features"]:
                feature["score_contribution"] = feature["logit_contribution"]
        if "summonable_in_base" in s:
            row["summonable_in_base"] = s["summonable_in_base"]
            row["summonable_tiles"] = [position(r,c) for r,c in s["summonable_in_base"]]
        results.append(row)
    return sorted(results, key=lambda s:-s["score"])


def resistance_rows(base, pressure, required, maximum, notes):
    """Never compare two resistance levels or silently omit an unmeasured loadout."""
    if pressure is None and PRESSURE_PROBE.is_file() and maximum == 75 and base.get("resistance") != maximum:
        pressure = read_json(PRESSURE_PROBE)
    if pressure is not None:
        fixed = ("fps", "hp", "defense", "seeds", "stage", "enemy", "level_type", "deploy_frame",
                 "operator_tile", "direction", "target_wait_tile", "spawn_lead_frames", "windows_seconds")
        if pressure.get("resistance") != maximum or any(pressure.get(f) != base.get(f) for f in fixed):
            notes.append("法抗对照的靶面板、样本或观测窗口不匹配，本榜统一使用基础靶。")
        else:
            rows = {key_for(r):r for r in pressure["rows"]}
            if required <= rows.keys():
                return rows, maximum
            notes.append("最高法抗对照尚未覆盖全部适配配置，本榜统一使用基础靶。")
    return {key_for(r):r for r in base["rows"]}, base.get("resistance")


def role_values(role, panel, cells, damage, window):
    """Lexicographic evidence for THIS role. The map's demand weights belong to role selection."""
    other = 30 if window == 10 else 10
    d = {f"damage{s}":damage[f"damage{s}"]["mean"] for s in (window, other)}
    if role in SITE_ORDER:
        fields = SITE_ORDER[role]
        site = max(cells, key=lambda s:tuple(s["projection"][f] for f in fields))
        metrics = {f:site["projection"][f] for f in fields}
        return dict(**metrics, **d), dict(tile=site["tile"],direction=site["direction"])
    if role == "落地补技力":
        return dict(negative_deploy_cost=-cells[0]["deploy_cost"], **d), None
    if role == "高台抗伤":
        return dict(max_hp=panel["maxHp"], defense=panel["def"], resistance=panel["magicResistance"], **d), None
    return d, None


def predict(stage, model, top_k=5, *, request=None, phase=.5, benchmark=None, pressure_benchmark=None, damage_window=30):
    if (top_k < 1 or not 0 <= phase <= 1 or damage_window not in (10, 30) or
            model.get("task") != "caster_placement_prior" or model["roles"] != list(ROLES)):
        raise ValueError("先验模型、观测窗口、候选数或部署阶段无效")
    fields=NAMES if model["placement"].get("kind")=="purpose_geometry_residual" else SITE_FEATURES
    if model["placement"]["features"] != list(fields) or any(h["features"] != list(MAP_FEATURES) for h in model["demand"]):
        raise ValueError("模型的输入字段与当前地图特征不匹配")
    ctx = BattleMap(stage, request)
    weights = [score(head, ctx.global_features) for head in model["demand"]]
    base = benchmark or read_json(BENCHMARK)
    pool, cache = [], {}
    excluded = set((request or {}).get("excluded_operator_ids", ()))
    for r in base["rows"]:
        if r["operator"] in excluded:
            continue
        pick = dict(operator_id=r["operator"], skill=r["skill"], module=r["module"])
        card = load_profile(load_tables(r["version"]), pick)
        roles = [n for n,f in zip(ROLES, tags(card)) if f]
        pool.append((r, pick, card, roles))

    required = {key_for(r) for r, _, _, roles in pool if "真伤或法穿" in roles}
    pressure, resistance = resistance_rows(base, pressure_benchmark, required,
                                         ctx.global_features[MAP_FEATURES.index("max_res")], ctx.notes)
    from .axis_capabilities import available

    roster, heatmaps, reviews = {}, [], []
    executable = {}
    estimates = {"主核输出": [], "真伤或法穿": []}
    for role in ROLES:
        candidates = []
        morph_pick = None
        for row, pick, card, roles in pool:
            if role not in roles:
                continue
            key = key_for(pick)
            if key not in cache:
                cache[key] = ranked_sites(ctx, load_tables(row["version"]), pick, phase, model["placement"])
            cells = cache[key]
            if role == "召唤物阻挡" and pick["operator_id"] == MORPHEUS:
                cells = [s for s in cells if s.get("summonable_in_base")]
            if pick["operator_id"] == MORPHEUS:
                morph_pick = pick
            if not cells:
                continue
            damage = pressure[key] if role == "真伤或法穿" else row
            target_res = resistance if role == "真伤或法穿" else base.get("resistance")
            if role in estimates and damage["method"] == "estimate":
                estimates[role].append(dict(**pick, name=card["name"], benchmark_resistance=target_res,
                    damage10=damage["damage10"]["mean"], damage30=damage["damage30"]["mean"],
                    condition=damage.get("note"), damage_method="estimate"))
                continue
            panel = card["panel_attributes"]
            if role == "高台抗伤" and ctx.scene.recal:
                panel = ctx.scene.recal.prepare_panel(pick["operator_id"], "CASTER", panel)
            metrics, site = role_values(role, panel, cells, damage, damage_window)
            choice = dict(**pick, name=card["name"], version=row["version"], roles=roles, role_metrics=metrics,
                          executor_available=available(ctx.identity["stage_id"], pick["operator_id"], pick["skill"]),
                          score=next(iter(metrics.values())), score_metric=next(iter(metrics)),
                          metric_site=site, damage10=damage["damage10"]["mean"], damage30=damage["damage30"]["mean"],
                          damage_method=damage["method"], benchmark_resistance=target_res)
            if "skill_projection_condition" in cells[0]:
                choice["damage_condition"] = cells[0]["skill_projection_condition"]
            candidates.append((tuple(metrics.values()), choice, cells))
        # A squad cannot field two skills or modules of the same operator simultaneously.
        candidates.sort(key=lambda x:x[0], reverse=True)
        distinct = {}
        for _, choice, cells in candidates:
            distinct.setdefault(choice["operator_id"], (choice, cells))
        # 保留原来的纯几何和伤害榜。另给能在本图自主行动的技能排序，
        # 在干员去重之前过滤，否则未接入的技能会挡住同一干员已接入的另一招。
        ready = {}
        for _, choice, cells in candidates:
            if choice["executor_available"]:
                ready.setdefault(choice["operator_id"], (choice, cells))
        executable[role] = [dict(p, sites=cells[:top_k]) for p, cells in list(ready.values())[:3]]
        selected = list(distinct.values())[:3]
        roster[role] = [p for p,_ in selected]
        heatmaps.extend(dict(role=role, name=p["name"], operator_id=p["operator_id"], skill=p["skill"],
                             module=p["module"], sites=cells[:top_k]) for p,cells in selected)
        if morph_pick and not any(p["operator_id"] == MORPHEUS for p,_ in selected):
            m, cells = distinct.get(MORPHEUS, (morph_pick, []))
            rank = list(distinct).index(MORPHEUS)+1 if MORPHEUS in distinct else None
            reviews.append(dict(role=role, reason="莫菲丝未进入本职能前三，请结合本图个案讨论",
                                rank=rank, morpheus=m, sites=cells[:top_k], ranked=roster[role],
                                kalton_ground_tiles=len(ctx.land), selected_runes=list(ctx.scene.recal.rune_ids) if ctx.scene.recal else [],
                                routes=[dict(route=r.name,path=r.path) for r in ctx.routes]))
    if MORPHEUS not in excluded and not any(p["operator_id"] == MORPHEUS for _,p,_,_ in pool):
        reviews.append(dict(role=None,rank=None,reason="当前统一伤害基准缺少莫菲丝，须补齐基准才能核对排名"))
    return dict(stage=ctx.identity, demand=dict(zip(ROLES, weights)), map_features=dict(zip(MAP_FEATURES,ctx.global_features)),
                deployment_phase=phase, candidates=roster, executable_candidates=executable,
                heatmaps=heatmaps, case_review=reviews, damage_window=damage_window,
                estimate_only_damage=estimates,
                rank_basis=dict(demand="需求头估计本图优先考虑的职能。每个职能独立选三名不同干员。",
                    damage=f"输出按 {damage_window} 秒单靶期望总伤排序，平手比较另一窗口。法穿榜优先采用与本图最高法抗匹配的同靶实测。仅有估算的配置单列待测。",
                    coverage=SITE_ORDER, support="覆盖指标依次比较，同值时比较固定窗口伤害。地图几何只表示接敌机会。落地补技力比较部署费，高台承伤先比较静态生命面板。",
                    sites="按技能用途的几何基准分加有界线性残差排序。" if
                    model["placement"].get("kind")=="purpose_geometry_residual" else "按原站位模型的预测分排序。"),
                scope="candidates 是读图和单靶基准排名。executable_candidates 另查本图该技能能否自主行动。同场组合、费用、实际阻挡与全守仍须整局回放。",
                notes=list(dict.fromkeys(ctx.notes)))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stage",required=True)
    p.add_argument("--request",type=Path,help="采用已接入的全息词条与种子")
    p.add_argument("--model",type=Path,required=True)
    p.add_argument("--benchmark",type=Path,help="含新干员技能的同口径 10 秒、30 秒单体伤害基准")
    p.add_argument("--resistance-benchmark",type=Path,help="与本图最高法抗一致、其余条件及种子与基础靶相同的复测")
    p.add_argument("--damage-window",type=int,choices=(10,30),default=30,help="输出职能优先比较的秒数，默认 30")
    p.add_argument("--top-k",type=int,default=5)
    p.add_argument("--deployment-phase",type=float,default=.5,help="0 开局，0.5 中期，1 收尾")
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    try:
        q=read_json(a.request) if a.request else None
        write_json(a.output,predict(a.stage,read_json(a.model),a.top_k,request=q,phase=a.deployment_phase,
                                   benchmark=read_json(a.benchmark) if a.benchmark else None, damage_window=a.damage_window,
                                   pressure_benchmark=read_json(a.resistance_benchmark) if a.resistance_benchmark else None))
    except (ValueError,OSError,KeyError) as exc:
        p.error(str(exc))


if __name__=="__main__":
    main()
