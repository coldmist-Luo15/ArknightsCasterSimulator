"""从本地国服 Android 2.8.01 APK、锁定热更目录和同版配置导出重查双睡眠路径。"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from arkengine.caster_catalog import IRIS, MORPHEUS
from arkengine.caster_prefabs import _prefab, caster_prefab_evidence
from arkengine.iris_haze_stage import component, iris_wake_radius
from arkengine.morphs_dreams import nightmare_burst_profile
from arkengine.mystic_timing import fixed_wait_frames
from arkengine.v080_tables import CATALOG, COMMIT, RELEASE, TABLE_INDEX, V080Tables
from tools.package_v080 import V080PackageTables


def main():
    source = V080PackageTables(ROOT)
    source.allow_download = False
    local = V080Tables()
    dt = source.fixed_timestep()
    assert dt == local.fixed_timestep()
    bundles = {}

    def get(kind, key):
        p = _prefab(source, kind, key)
        assert p and p["source"]["catalog_sha256"] == CATALOG
        bundles[key] = {k: p["source"][k] for k in ("archive", "member", "official_md5", "sha256", "root_id")}
        return p

    skill = component(get("[uc]skills", "skchr_iris_2"), "", "RangedAttack")
    key = skill["_projectileKey"]
    missiles = {v: get("[uc]projectiles", key + suffix) for v, suffix in (("base", ""), ("logic", "_logic"))}
    bindings = [
        component(p, "", "SimpleProjectile")["_actionController"]["_extraBuffsInTheEnd"]
        for p in missiles.values()
    ]
    assert bindings[0] == bindings[1]
    sleep, countdown = bindings[0]
    assert sleep["durationKey"] == "sleep" and not countdown["attributes"]["abnormalCombos"]
    (shot,) = (r["valueStr"] for r in sleep["blackboard"] if r["key"] == "projectile")
    wake = get("[uc]projectiles", shot)
    fields = component(wake, "", "AttachToTarget")
    proj = component(wake, "", "SimpleProjectile")
    hit = component(wake, "", "HitBehaviour")
    unit = get("characters", MORPHEUS)
    get("[uc]skills", "skchr_morphs_2")
    aura = component(unit, "Modes/S2/Body/GeneralAbilities/Ability0", "GlobalAuraAbility")["_buffs"][0]
    templates = source.read("battle/buff_template_data.json")
    buff = source.read("buff_table.json")["nightmare"]
    assert buff == local.read("buff_table.json")["nightmare"]
    keys = [
        "nightmare",
        aura["templateKey"],
        sleep["templateKey"],
        countdown["templateKey"],
        "morphs_s_2[nightmare_listener]",
        "morphs_s_2[wake_burst]",
    ]
    for k in keys:
        assert templates[k] == local.read("battle/buff_template_data.json")[k], k
    actions = templates[aura["templateKey"]]["eventToActions"]["ON_BUFF_TRIGGER"][2]["_failNodes"]
    assert actions[0]["_buffKey"] == "nightmare"
    assert actions[3]["_buff"]["templateKey"] == "morphs_s_2[nightmare_listener]"
    nodes = templates[sleep["templateKey"]]["eventToActions"]["ON_BUFF_FINISH"]
    assert nodes[0]["_buffKey"] == countdown["buffKey"] and nodes[0]["_checkBuffSource"]
    seconds, radius = nightmare_burst_profile(templates)
    iris = iris_wake_radius(
        dict(templates=templates, projectiles={key: missiles, shot: dict(base=wake)}), skill
    )
    runtime = caster_prefab_evidence(local, IRIS, 2)
    assert iris_wake_radius(runtime, component(runtime["skill"], "", "RangedAttack")) == iris

    # V079 omits excludedBuffKeys, V080 serializes the empty list explicitly.
    # Permit only this missing vs empty field. A nonempty exclusion is a new targeting rule.
    def behavior(prefab):
        return [(c["path"], c["script"], c["enabled"], c["active"], c["fields"]) for c in prefab["components"]]

    from copy import deepcopy

    comparable = deepcopy(wake)
    old_hit = component(runtime["projectiles"][shot]["base"], "", "HitBehaviour")["_targetOptions"]
    assert hit["_targetOptions"]["excludedBuffKeys"] == []
    if "excludedBuffKeys" not in old_hit:
        del component(comparable, "", "HitBehaviour")["_targetOptions"]["excludedBuffKeys"]
    for v in missiles:
        assert behavior(missiles[v]) == behavior(runtime["projectiles"][key][v])
    assert behavior(comparable) == behavior(runtime["projectiles"][shot]["base"])
    assert skill == component(runtime["skill"], "", "RangedAttack")
    data = dict(
        edition="Android CN 2.8.01 / V080",
        release=RELEASE,
        catalog=CATALOG,
        source_files=bundles,
        export_index=TABLE_INDEX,
        export_commit=COMMIT,
        table_exports=source.source["files"],
        time_manager=source.source["time_manager"],
        dt=dt,
        iris=dict(
            attack=key,
            template=sleep["templateKey"],
            countdown=countdown["buffKey"],
            wake=shot,
            excluded_buffs_v080=hit["_targetOptions"]["excludedBuffKeys"],
            excluded_buffs_runtime=old_hit.get("excludedBuffKeys", "field_absent"),
            forced=nodes[-1]["_forceDealHitTarget"],
            random_delay=proj["_randomDelayToBorn"],
            immediate=fields["_immediatelyReach"],
            on_stop=hit["_onlyCheckHitWhenStop"],
            delays=[fields[k] for k in ("_delayToStart", "_delayTime", "_extraDelayTime")],
            lifetime=proj["_lifeTime"],
            radius=iris,
        ),
        morpheus=dict(
            aura=aura["templateKey"],
            interval=aura["triggerInterval"],
            threshold=next(p["value"] for p in buff["blackboard"] if p["key"] == "nightmare_wake_hp_ratio"),
            wake_state_seconds=seconds,
            model_delay=fixed_wait_frames(seconds / dt),
            radius=radius,
        ),
        confirmed_matching_exports=keys,
        boundary="APK 核对组件和时间配置，锁定同版导出核对状态模板。发射后的帧内碰撞调度沿用引擎约定，未实机抽检。",
    )
    path = HERE / "dreams-v080.json"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf8")
    print(path, data["iris"], data["morpheus"])


if __name__ == "__main__":
    main()
