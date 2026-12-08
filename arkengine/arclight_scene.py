"""V079 滞空焦点原图、主图指标和开局数据。"""
from copy import deepcopy
from .opening_scene import OpeningScene
from .arclight_contracts import contract_selection, selection
from .arclight_runes import apply_runes

STAGE = "crisis_v2_04-01"
LEVEL = "Obt/Crisis/V2/level_crisis_v2_04-01"
STAR = "enemy_1334_ristar"
GRAVITY = "trap_121_gractrl"
# PRTS Widget:Crisis v2 04-01, oldid=360927. Keys below are the displayed icon IDs.
# These three nodes each have a direct edge from the same unlocked start.
START_NODES = {
    "enemy_atk_1": ("源石环境：刺激I", 20, "enemy_atk", .40),
    "enemy_physical_reduction_1": ("源石环境：硬化I", 10, "physical_reduction", .25),
    "enemy_magical_reduction_1": ("源石环境：干扰I", 10, "arts_reduction", .25),
}


def overlay(base, patch):
    if isinstance(patch, dict):
        if "m_defined" in patch:
            return patch if patch["m_defined"] or base is None else base
        return {**(base or {}), **{k:overlay((base or {}).get(k), v) for k,v in patch.items()}}
    return base if patch is None else patch


def load_scene(tables, request):
    tables.begin_scene()
    tables.select_stage(STAGE)
    season=tables.read("excel/crisis_v2_table.json")
    if LEVEL not in season["battleCommentRuneData"]:
        raise ValueError("所选版本没有滞空焦点原图")
    level=deepcopy(tables.read("levels/"+LEVEL.lower()+".json"))
    if level.get("runes") or level.get("globalBuffs") or level.get("branches"):
        raise ValueError("弧光原图增加了未处理的场景规则")
    chosen, score=selection(request)
    database={r["Key"]:r["Value"] for r in tables.read("levels/enemydata/enemy_database.json")["enemies"]}
    enemies={}
    for ref in level["enemyDbRefs"]:
        uid=ref["id"]
        data={}
        if ref["useDb"]:
            rows=sorted((r for r in database[uid] if r["level"]<=ref["level"]), key=lambda r:r["level"])
            if not rows or rows[-1]["level"]!=ref["level"]:
                raise ValueError(f"弧光敌人缺少等级行 {uid}")
            for row in rows:
                data=overlay(data,row["enemyData"])
        unit=deepcopy(overlay(data,ref.get("overwrittenData") or {}))
        enemies[uid]=unit
    rules=apply_runes(level,enemies,chosen,score)
    stage=dict(stageId=STAGE,levelId=LEVEL,code="哥伦比亚",name="滞空焦点",difficulty=None,stageType=None)
    presets=level["predefines"]["tokenInsts"]
    if len(presets)!=1 or presets[0]["inst"]["characterKey"]!=GRAVITY:
        raise ValueError("弧光重力预置发生变化")
    return OpeningScene(stage,level,enemies,presets,{}, {},tables.source,recal=rules)

