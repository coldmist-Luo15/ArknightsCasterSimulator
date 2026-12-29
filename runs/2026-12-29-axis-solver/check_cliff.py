"""本地 V079 同版校核。只保存参数、时序和文件签名，不导出原始组件。"""

import json
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from arkengine.blacksteel_cliff import _ability
from arkengine.caster_prefabs import _prefab
from arkengine.lin_incoming import CLIFF
from arkengine.opening_scene import (
    CATALOG_SHA256,
    COMMIT,
    INDEX_SHA256,
    VERSION,
    PinnedTables,
    load_opening_scene,
)
from tools.package_inputs import PackageTables


def digest(obj):
    return sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()


def main():
    local = PackageTables()
    local.allow_download = False
    runtime = PinnedTables()
    assert local.fixed_timestep() == runtime.fixed_timestep()
    sources = {}

    def get(group, key):
        p = _prefab(local, group, key)
        model = _prefab(runtime, group, key)
        assert model and p["source"] == model["source"] and p["components"] == model["components"]
        assert p["source"]["catalog_sha256"] == CATALOG_SHA256
        sources[key] = {
            name: p["source"][name] for name in ("member", "archive", "sha256", "official_md5", "root_id")
        }
        return p["components"]

    components = get("enemies", CLIFF)
    for key in sorted(
        {
            c["fields"]["_projectileKey"]
            for c in components
            if c["script"] in ("RangedAttack", "MultiRangedAttack")
        }
    ):
        get("[uc]projectiles", key)

    def database(t):
        return next(
            r["Value"] for r in t.read("levels/enemydata/enemy_database.json")["enemies"] if r["Key"] == CLIFF
        )

    assert database(runtime) == database(local)
    bake = "bakemuzzledata/enemy/" + CLIFF + ".json"
    assert runtime.read(bake) == local.read(bake)
    scene = load_opening_scene(stage_id="act28side_ex08", tables=runtime)
    row = scene.enemies[CLIFF]
    stats = {k: row["attributes"][k]["m_value"] for k in ("maxHp", "atk", "def", "magicResistance")}
    assert stats == dict(maxHp=65000, atk=1300, magicResistance=70, **{"def": 2500})
    talent = {v["key"]: v["value"] for v in row["talentBlackboard"]}
    (revive,) = (c["fields"] for c in components if c["script"] == "RebornTalent")
    assert revive["_maxRespawnCnt"] == 1 and revive["_hpRechargeRatio"] == 1 and revive["_modeIndex"] == 1
    (boost,) = (b for b in revive["_buffs"] if b["buffKey"] == "cliff_s2")
    items = [
        (m["attributeType"], m["formulaItem"])
        for m in boost["attributes"]["attributeModifiers"]
        if m["loadFromBlackboard"]
    ]
    assert items == [(1, 1), (2, 0), (7, 0)]
    (rest,) = (
        c["fields"] for c in components if c["path"] == "Talents/reborn/Rest" and c["script"] == "BuffToOwner"
    )
    finish = "finish_current_wave_when_buff_finish"
    assert any(v["templateKey"] == finish for v in rest["_buffs"])
    assets, src = local.battle_bundle("config/buff_template_holder.ab")
    assert src["catalog_sha256"] == CATALOG_SHA256
    (holder,) = (a for a in assets.objects if a.type.name == "MonoBehaviour")
    nodes = {
        r["templateKey"]: {
            e["key"]: json.loads(e["value"]["SerializedState"]) for e in r["eventToActions"]["_items"]
        }
        for r in holder.read_typetree()["_templates"]
        if r["templateKey"].startswith("enemy_cliff_") or r["templateKey"] == finish
    }
    assert nodes[finish][1][0]["$type"].endswith("+FinishCurrentWave")
    assert not nodes[finish][1][0]["_finishAndSkip"]
    select, clear = nodes["enemy_cliff_reset_eradio_sp"][0]
    assert select["_filterTag"] == "TAG_TRAP_ERADIO" and clear["$type"].endswith("+ClearCharacterSp")
    damage, grant = nodes["enemy_cliff_trap_debuff"][10]
    assert damage["_filterTag"] == "TAG_TRAP_ERADIO" and grant["_buff"]["durationKey"] == "debuff_time"
    mult = [(v["attributeType"], v["formulaItem"]) for v in grant["_buff"]["attributes"]["attributeModifiers"]]
    assert mult == [("ATK", "MULTIPLIER"), ("DEF", "MULTIPLIER")]
    skills = []
    for phase in (1, 2):
        s = _ability(runtime, scene, phase)
        mark = f"enemy_cliff_s{phase}_mark"
        passive = nodes[f"enemy_cliff_s{phase}_passive"][0][0]
        assert passive["_abilityName"] == f"MarkStunAttack_S{phase}"
        assert passive["_buff"]["templateKey"] == mark
        assert nodes[mark][0][0]["$type"].endswith("+EmitProjectileOnSourceRootTile")
        assert (4 in nodes[mark]) == (phase == 2)
        assert len(s["shots"]) == phase * 3
        skills.append(
            dict(
                phase=phase,
                board=s["board"],
                initial=s["initial"],
                cooldown=s["cooldown"],
                mark=s["mark"],
                stun=s["stun"],
                release=list(s["shots"]),
                length=s["length"],
            )
        )
    lost = nodes["enemy_cliff_s2_mark"][4][0]["_buff"]["buffKey"]
    tested, removed, blink, *_ = nodes["enemy_cliff_blink"][0]
    assert tested["_buffKeys"] == [lost] and removed["_buffKey"] == lost
    assert blink["$type"].endswith("+BlinkNode") and not blink["_toNextCheckpoint"]
    data = dict(
        version=VERSION,
        catalog=CATALOG_SHA256,
        export_commit=COMMIT,
        export_index=INDEX_SHA256,
        bundles=sources,
        holder=src,
        templates={k: digest(v) for k, v in nodes.items()},
        inherited_stats=stats,
        clock_seconds=runtime.fixed_timestep(),
        talent=talent,
        direct_modifiers=items,
        vent_modifiers=mult,
        respawns=revive["_maxRespawnCnt"],
        restored_fraction=revive["_hpRechargeRatio"],
        skills=skills,
        marks_departure=lost,
        clear_filter=select["_filterTag"],
        early_wave_finish=finish,
        boundary="源组件与内置导出一致。清技力取复生收尾动作的攻击事件，闪现取下一移动检查点方向。精确帧序待实机抽检。",
    )
    result = HERE / "cliff-v079.json"
    result.write_text(
        json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    print(result.name, len(sources), len(nodes), skills)


if __name__ == "__main__":
    main()
