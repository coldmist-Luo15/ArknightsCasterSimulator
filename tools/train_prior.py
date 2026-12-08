"""训练机制需求与站位排序，并在整张未见地图的全部合法候选上做留一验证。"""
import argparse
from collections import Counter
from pathlib import Path
from statistics import fmean

from .eval_seeds import read_json, write_json
from .light_model import fit, score
from .placement_geometry import NAMES, fit_sites, geometry, purpose, rank_score
from .placement_prior import MAP_FEATURES, ROLES, SITE_FEATURES


def heads(maps, groups, backend, geometry_head=True):
    x = [m["features"] for m in maps]
    needs = [fit(MAP_FEATURES, x, [m["labels"][i] for m in maps], backend) if maps else
             dict(format=1, features=list(MAP_FEATURES), backend="constant", bias=0.) for i in range(len(ROLES))]
    rows = [r for g in groups for r in g["candidates"] if r["training"]]
    placement = fit_sites(groups) if geometry_head else fit(SITE_FEATURES,[r["features"] for r in rows],[r["label"] for r in rows],backend)
    return needs, placement


def hits(ordered):
    total = sum(ordered)
    return {f"{metric}_at_{k}": (int(any(ordered[:k])) if metric=="hit" else sum(ordered[:k])/total if total else 0.)
            for k in (3,5) for metric in ("hit","recall")}


def average(records):
    return {k:fmean(r[k] for r in records) for k in records[0]} if records else {}


def important(model, vectors):
    totals = Counter()
    for v in vectors:
        _, contributions = score(model, v, explain=True)
        totals.update(dict(zip(model["features"], map(abs, contributions))))
    return [dict(feature=f, mean_abs_logit_contribution=s/len(vectors)) for f,s in totals.most_common(5)] if vectors else []


def train(data, backend="auto"):
    if (data["map_features"] != list(MAP_FEATURES) or data["placement_features"] != list(SITE_FEATURES)
            or data["roles"] != list(ROLES)):
        raise ValueError("训练数据的特征顺序或职能标签不匹配")
    maps, groups = data["maps"], data["placements"]
    keys = sorted({g["map_key"] for g in groups})
    if len(keys)<2:
        raise ValueError("按地图留一验证至少需要两张不同布局的地图，每图要有已验证的部署站位")
    folds = []
    for key in keys:
        demand, ranking = heads([m for m in maps if m["map_key"] != key],
                                [g for g in groups if g["map_key"] != key], backend)
        held = [g for g in groups if g["map_key"] == key]
        placements = []
        reference=[]
        examples=[]
        train_rows=[r for g in groups if g["map_key"]!=key for r in g["candidates"] if r["training"]]
        old=fit(SITE_FEATURES,[r["features"] for r in train_rows],[r["label"] for r in train_rows],backend)
        for g in held:
            tag=g.get("purpose") or purpose(g.get("pick",{}))
            rows=sorted(g["candidates"],key=lambda r:rank_score(ranking,r,tag),reverse=True)
            original=sorted(g["candidates"],key=lambda r:rank_score(old,r,tag),reverse=True)
            placements.append(hits([r["label"] for r in rows]))
            reference.append(hits([r["label"] for r in original]))
            if g.get("geometry")=="authored_base_routes":
                for idx,r in enumerate(rows,1):
                    if r["label"]:
                        examples.append(dict(stage=g["stage"],pick=g["pick"],purpose=tag,row=r["row"],col=r["col"],
                            direction=r["direction"],directions=r["directions"],rank=idx,previous_rank=original.index(r)+1,
                            candidates=len(rows),score=rank_score(ranking,r,tag),baseline=geometry(r,tag)[0]))
        needs = []
        for m in maps:
            if m["map_key"] == key and any(m["labels"]):
                order = sorted(range(len(ROLES)), key=lambda i:score(demand[i], m["features"]), reverse=True)
                needs.append(hits([m["labels"][i] for i in order]))
        folds.append(dict(map_key=key, stages=sorted({g["stage"] for g in held}), heldout_groups=len(held),
                          placement=average(placements),previous=average(reference),historical_cases=examples,demand=average(needs)))
    needs, placement = heads(maps, groups, backend)
    vectors = [r["features"] for g in groups for r in g["candidates"] if r["training"]]
    global_vectors = [m["features"] for m in maps]
    contributions=Counter()
    for g in groups:
        tag=g.get("purpose") or purpose(g.get("pick",{}))
        for r in g["candidates"]:
            if r["training"]:
                contributions.update(dict(zip(NAMES,map(abs,rank_score(placement,r,tag,explain=True)[1]))))
    return dict(format=2, task="caster_placement_prior", roles=list(ROLES), demand=needs, placement=placement,
                maps=len(keys), training_sites=len(vectors), source_wins=len(data["sources"]),
                historical_placements=len(data.get("historical_placements", [])), demand_labeled_maps=len({m["map_key"] for m in maps}),
                cv=dict(method="leave-one-stage-out", folds=folds, placement=average([f["placement"] for f in folds]),
                        previous_placement=average([f["previous"] for f in folds]),
                        demand=average([f["demand"] for f in folds if f["demand"]]),
                        evaluated_candidates="all_legal_dual_range_directions"),
                important=dict(placement=[dict(feature=k,mean_abs_score_contribution=v/len(vectors)) for k,v in contributions.most_common(5)],
                               demand={name:important(head, global_vectors) for name, head in zip(ROLES, needs)}))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset", type=Path, required=True)
    p.add_argument("--cv", choices=("leave-one-stage-out",), default="leave-one-stage-out")
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--backend", choices=("auto","python","numpy","sklearn","lightgbm"), default="auto")
    a=p.parse_args()
    try:
        write_json(a.output, train(read_json(a.dataset), a.backend))
    except (ValueError, OSError, KeyError, ImportError) as exc:
        p.error(str(exc))


if __name__=="__main__":
    main()
