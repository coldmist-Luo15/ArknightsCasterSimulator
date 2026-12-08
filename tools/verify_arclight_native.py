"""核对 V079 主图重力、十字路口取向和交通亭弹射的 ARM64 调用。此工具仅在维护机取证。"""
from hashlib import sha256
from pathlib import Path
import sqlite3
import struct
from arkengine.arclight_scene import load_scene
from arkengine.caster_prefabs import _prefab
from arkengine.opening_scene import PinnedTables

from .eval_seeds import write_json
LIB=Path(__file__).resolve().parents[1]/"runs/2026-11-18-cn2791-base-index/extracted/lib/arm64-v8a/libil2cpp.so"
DIGEST="8cc0ab1328afd3c9d0d5674f4be300c5f2368a8a36d02fc293e9345e153b973e"

METHODS={"RistarRecordDirection.Execute":0x31db5ac,"RistarMove.Execute":0x31dba98,
    "HasTileAlongDirection.Execute":0x325f5e0,"MapUtil.ParseDirection":0x2b82f08,
    "GravityButtonTile._CheckSingleEnemyMass":0x2913b04,"GravityButtonTile._CheckEnemiesMass":0x2913c74,
    "GravityButtonTile._CheckCharacterBlockCount":0x2914080,"GravityButtonTile._SetDirection":0x2913254,
    "SummonEnemiesFollowMyRoute.Execute":0x322ec00,
    "<SpawnSummonedEnemyTrackedInGameMode>d__131.MoveNext":0x29be890,
    "Enemy.get_originCursorIndex":0x2b01764,"DirectionCursor.AssignHostRouteProgress":0x28fefb8}
SITES={
    0x31db728:(0x394052c8,"读取 _isAura"),0x31db734:(0x340006c8,"仅非光环分支跳走"),
    0x31db76c:(0x97e5fec6,"碎屑 get_mapPosition"),0x31db784:(0x97e5fec0,"来源 get_mapPosition"),
    0x31db78c:(0x1e203908,"横坐标作差"),0x31db790:(0x1e213929,"纵坐标作差"),
    0x31db7a0:(0x1e2703e2,"四向权重偏置为零"),0x31db7b0:(0x97e69dd6,"调用 MapUtil.ParseDirection"),
    0x2b83080:(0x1a93c2d3,"仅严格较大点积更新方向"),
    0x325f878:(0x97e48c00,"沿指定方向枚举地块"),0x31dbd40:(0x97e69f51,"求指定方向最远轨道格"),
    0x31dbf60:(0x97e5312f,"移动时更新碎屑受击计数"),0x2913e5c:(0x97ffff2a,"逐敌核对重量"),
    0x2913c6c:(0x15be4fd8,"比较敌人重量阈值"),0x29141c0:(0x15be4e83,"比较我方阻挡阈值"),
    0x29133bc:(0x97f8f190,"向重力控制器提交 Entity.SetBodyDirection"),
    0x322f604:(0x97de117d,"沿父路线召唤时调用 Scheduler.SpawnSummonedEnemyTrackedInGameMode"),
    0x29be990:(0x94050b46,"调度器读取父单位原始路线"),
    0x29bec90:(0x94050ab5,"读取父单位原始路线检查点序号"),
    0x29bec98:(0xb9009a60,"将该 32 位序号保存在协程字段 0x98"),
    0x29bed98:(0x97ffd5d4,"创建子单位"),
    0x29bedf8:(0xb9409a61,"取回同一个检查点序号作为参数"),
    0x29bee00:(0x97fd006e,"调用 DirectionCursor.AssignHostRouteProgress"),
    0x28ff020:(0xb9001a93,"该方法的常规分支将传入序号写入游标字段 0x18")}


def template_keys(value):
    if isinstance(value,list):
        for item in value:
            yield from template_keys(item)
    elif isinstance(value,dict):
        if isinstance(value.get("templateKey"),str) and value["templateKey"]:
            yield value["templateKey"]
        for item in value.values():
            yield from template_keys(item)


def stage_assets():
    tables=PinnedTables()
    scene=load_scene(tables,{})
    templates=tables.read("battle/buff_template_data.json")
    rows={}
    for uid,unit in scene.enemies.items():
        prefab=unit["prefabKey"]["m_value"]
        parts=_prefab(tables,"enemies",prefab)["components"]
        bindings=sorted(set(template_keys([c["fields"].get("_buffs",[]) for c in parts])))
        rows[uid]=dict(prefab=prefab,attributes={k:v["m_value"] for k,v in unit["attributes"].items() if v["m_defined"]},
            blackboard=unit.get("talentBlackboard") or [],templates={k:sorted(templates[k]["eventToActions"])
            if k in templates else None for k in bindings},
            attacks=[dict(path=c["path"],component=c["script"],damage_type=c["fields"].get("_damageType"))
                for c in parts if c["script"] in ("RangedAttack","MeleeAttack","AuraAbility","PassiveBuffAbility")])
        if "enemy_cbterm_summon" in bindings:
            summon, = templates["enemy_cbterm_summon"]["eventToActions"]["ON_OWNER_KILLED"]
            rows[uid]["ejection"] = {k: summon[k] for k in ("$type", "_delayTime", "_managedByScheduler",
                "_skipCheckPoint", "_useTargetPosition", "_useMapPosition", "_spawnOnMyRouteWithDistance")}
    return rows

def verify():
    binary=LIB.read_bytes()
    if sha256(binary).hexdigest()!=DIGEST:
        raise ValueError("原生库版本或散列不符")
    path=LIB.parents[3]/"native-index/symbols.sqlite"
    with sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True) as db:
        for method,expected in METHODS.items():
            cls,name=method.split(".",1)
            (token,),=db.execute("select m.token from methods m join types t on t.id=m.type_id where t.image_id=0 and t.name=? and m.name=?",(cls,name))
            address,=struct.unpack_from("<Q",binary,0xccd2db8+8*((token&0xffffff)-1))
            if address!=expected:
                raise ValueError(method)
    for addr,(opcode,meaning) in SITES.items():
        word,=struct.unpack_from("<I",binary,addr)
        if 0x31d8000<=addr<0x31dc000:
            word^=0x18181818
        if word!=opcode:
            raise ValueError(f"{addr:#x} {meaning}")
    return dict(version="CN Android 2.7.91 / V079",libil2cpp_sha256=DIGEST,stage_assets=stage_assets(),
        methods={k:hex(v) for k,v in METHODS.items()},instructions={hex(a):dict(opcode=hex(op),effect=text)
        for a,(op,text) in SITES.items()})


if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    write_json(p.parse_args().output,verify())
