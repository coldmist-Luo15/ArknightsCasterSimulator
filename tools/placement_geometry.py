"""技能用途的显式几何分与小样本线性残差。数值均使用统一量纲的有界特征。"""
from .light_model import fit_regression, score
from math import tanh

PURPOSES=("output_choke","highground_tank","summon_block","global_safe")
DIMS=("normal_paths","normal_contact","skill_paths","elite_contact","peak","blue_coverage","ground",
      "straight_run","near_red","near_blue","pressure","safety","pressure_measured")
WEIGHTS={
    "output_choke":{"normal_paths":.12,"normal_contact":.16,"skill_paths":.22,"elite_contact":.18,"peak":.18,"blue_coverage":.08,"straight_run":.06},
    "highground_tank":{"pressure":.38,"near_red":.15,"normal_contact":.15,"normal_paths":.10,"elite_contact":.12,"skill_paths":.10},
    "summon_block":{"ground":.34,"skill_paths":.18,"peak":.14,"normal_paths":.14,"near_blue":.10,"blue_coverage":.10},
    "global_safe":{"safety":.60,"near_blue":.15,"normal_contact":.12,"normal_paths":.08,"blue_coverage":.05}}
NAMES=(*DIMS,*PURPOSES,*(p+"_"+d for p in PURPOSES for d in DIMS))


def purpose(pick):
    explicit=pick.get("purpose")
    if explicit:
        if explicit not in PURPOSES:
            raise ValueError(f"未知技能用途 {explicit}")
        return explicit
    uid=pick.get("operator_id",pick.get("operator"))
    skill=pick.get("skill")
    if uid in ("char_4152_morphs","莫菲丝") or uid in ("char_2015_dusk","夕") and skill==3:
        return "summon_block"
    if (uid in ("char_4133_logos","逻各斯") and skill==2 or
        uid in ("char_4080_lin","林","char_344_beewax","蜜蜡","char_388_mint","薄绿","char_426_billro","卡涅利安","char_1046_sbell2","圣聆初雪")):
        return "highground_tank"
    if uid in ("char_377_gdglow","澄闪","char_1038_whitw2","荒芜拉普兰德") and skill==3:
        return "global_safe"
    return "output_choke"


def scaled(x,unit):
    return x/(unit+x) if x>0 else 0.


def geometry(row,tag):
    norm,tiles,contact,_,routes,elite,_,peak,blue,ground,line,_,red,gate,exposure=row["features"][:15]
    near_red=1/(1+max(0,red)/3) if red>=0 else 0.
    near_blue=1/(1+max(0,gate)/3) if gate>=0 else 0.
    # Historical topology-only inputs have no exposure clock. Red-side proximity is a proxy.
    pressure=scaled(exposure,300) if exposure>=0 else near_red
    values=(scaled(norm,3),scaled(contact,600) if contact>=0 else scaled(tiles,5),
            scaled(routes,3),scaled(elite,450) if elite>=0 else scaled(line,3),
            scaled(peak,3) if peak>=0 else scaled(routes,4),max(0,blue),
            scaled(len(row["summonable_in_base"]) if "summonable_in_base" in row else ground,4),
            scaled(line,4),near_red,near_blue,pressure,1-pressure,int(exposure>=0))
    terms=[WEIGHTS[tag].get(k,0)*x for k,x in zip(DIMS,values)]
    onehot=[int(tag==p) for p in PURPOSES]
    vector=[*values,*onehot,*(indicator*x for indicator in onehot for x in values)]
    return sum(terms),vector,terms


def fit_sites(groups):
    vectors,targets=[],[]
    for g in groups:
        tag=g.get("purpose") or purpose(g.get("pick",{}))
        for row in g["candidates"]:
            if row["training"]:
                base,v,_=geometry(row,tag)
                vectors.append(v)
                targets.append(row["label"]-base)
    residual=fit_regression(NAMES,vectors,targets,"python",ridge=2.)
    return dict(format=2,kind="purpose_geometry_residual",features=list(NAMES),purposes=list(PURPOSES),
                residual=residual,residual_weight=.10,geometry_version=1)


def rank_score(model,row,tag,*,explain=False):
    if model.get("kind")!="purpose_geometry_residual":
        return score(model,row["features"],explain=explain)
    base,vector,terms=geometry(row,tag)
    change,contrib=score(model["residual"],vector,explain=True)
    weight=model["residual_weight"]
    adjustment=weight*tanh(change)
    value=base+adjustment
    if explain:
        effects=[c*(adjustment/change if change else weight) for c in contrib]
        for i,term in enumerate(terms):
            effects[i]+=term
        return value,effects
    return value
