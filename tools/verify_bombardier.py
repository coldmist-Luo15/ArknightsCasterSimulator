"""Verify the V079 ranged attack body, visual event and target search components of the CV-EX-7 bombardier."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.animation_assets import READER, RUNTIME
from arkengine.blacksteel_threats import BOMBER, _bomber_rules, _energy_rules
from arkengine.bombardier_attack import _gun
from arkengine.lin_interactions import AXE
from arkengine.opening_scene import PinnedTables, bundle_environment, load_opening_scene
from arkengine.skill_assets import _script_classes
from tools.verify_mystic_rounding import DIGEST, LIB
from tools.v079_instructions import check_sites


def verify():
    tables = PinnedTables()
    scene = load_opening_scene(tables=tables, stage_id="act28side_ex07")
    radius, board = _bomber_rules(tables,scene)
    assert _energy_rules(tables,AXE)
    default = ("Modes","Default","Body","Attack")
    scripts = _script_classes(tables)

    def component(path, keys, expected):
        fields = tables._component_fields("enemies",BOMBER,keys,"enemy_gun_component",children=path)
        src = tables.source["enemy_gun_component"][BOMBER]
        raw,_ = tables.verified_bundle(src["member"])
        obj, = (o for o in bundle_environment(raw).objects if o.path_id==src["component_path_id"])
        script, = scripts[obj.serialized_type.old_type_hash.hex()]
        assert script["name"] == expected
        return fields, obj

    trigger, _ = component((*default,"Selector"),("_keepTarget","_minTargetNum","_overrideSearchTargetTick"),"SelectorTrigger")
    options, _ = component((*default,"Selector"),("_targetSide","_targetMotion","_targetCategory"),"AdvancedSelector")
    circle, _ = component((*default,"Selector"),("_useBlackboardRangeId","_extendable","_scaleble"),"CircleRange")
    attack,_ = component(default,("_animKey","_waitForAttackEvent","_projectileKey","_atkScale","_damageType"),"RangedAttack")
    view,_ = component(("Graphic",),("_animations",),"SingleSpineAnimator")
    skeleton, obj = component(("Graphic","FaceSwitcher","Spine"),("skeletonDataAsset",),"SkeletonAnimation")
    assert trigger == dict(_keepTarget=0,_minTargetNum=1,_overrideSearchTargetTick=-1)
    assert options == dict(_targetSide=2,_targetMotion=1,_targetCategory=1) and not any(circle.values())
    assert attack["_waitForAttackEvent"] and attack["_animKey"] == "Attack"
    binding, = (a for a in view["_animations"] if a["animKey"] == attack["_animKey"])
    assert binding["speed"] == 1 and not binding["loop"]
    pptr = skeleton["skeletonDataAsset"]
    file_name = obj.assets_file.externals[pptr["m_FileID"]-1].path.rsplit("/",1)[-1]
    raw,src = tables.verified_bundle("refs/arts/enm_art_14.ab")
    data, = (o for o in bundle_environment(raw).objects if o.assets_file.name==file_name and o.path_id==pptr["m_PathID"])
    skel_ref = data.read_typetree()["skeletonJSON"]
    assert skel_ref["m_FileID"] == 0
    text = data.assets_file.objects[skel_ref["m_PathID"]].read_typetree()
    assert text["m_Name"] == BOMBER+".skel"
    binary = text["m_Script"]
    if isinstance(binary,str):
        binary = binary.encode("utf8","surrogateescape")
    with TemporaryDirectory() as folder:
        path, out = Path(folder)/"enemy.skel",Path(folder)/"events.json"
        path.write_bytes(binary)
        subprocess.run(["node",str(READER),str(RUNTIME),str(path),str(out)], check=True,stdout=subprocess.DEVNULL)
        decoded = json.loads(out.read_bytes())
    clip, = (c for c in decoded["animations"] if c["name"]==binding["animName"])
    event, = (e for e in clip["events"] if e["name"]=="OnAttack")
    gun = _gun(tables,scene,BOMBER)
    assert gun and (gun["duration_ticks"],gun["cooldown_ticks"])==(60,135)
    assert gun["speed"]==5 and gun["box"]==dict(x=3,y=3)
    selector_src=tables.source["bombardier_trigger"][BOMBER]
    raw,_=tables.verified_bundle(selector_src["member"])
    selector_obj, = (o for o in bundle_environment(raw).objects if o.path_id==selector_src["component_path_id"])
    objects=selector_obj.assets_file.objects
    selector_go=objects[selector_obj.read_typetree()["m_GameObject"]["m_PathID"]].read_typetree()
    components=[objects[ref["component"]["m_PathID"]] for ref in selector_go["m_Component"]]
    names=[scripts[obj.serialized_type.old_type_hash.hex()][0]["name"] if obj.type.name=="MonoBehaviour"
           else obj.type.name for obj in components]
    assert set(names)=={"Transform","CircleCollider2D","AdvancedSelector","SelectorTrigger","CircleRange"}
    selector_path = (*default,"Selector")
    for depth in range(len(selector_path)+1):
        tr = tables._component_fields("enemies",BOMBER,("m_LocalScale","m_LocalPosition"),"bombardier_circle_transform",
                                      component_type="Transform",children=selector_path[:depth])
        assert tr["m_LocalScale"] == dict(x=1.,y=1.,z=1.) and not any(tr["m_LocalPosition"].values())
    bodies = {}
    characters = tables.read("excel/character_table.json")
    for key in ("char_4080_lin","char_4046_ebnhlz"):
        body = tables._component_fields("characters",key,("m_Radius","m_Offset","m_Enabled"),"bombardier_receiver_radius",
                                        component_type="CircleCollider2D")
        transform = tables._component_fields("characters",key,("m_LocalScale",),"bombardier_receiver_scale",
                                             component_type="Transform")
        taunts = {f["data"]["tauntLevel"] for p in characters[key]["phases"] for f in p["attributesKeyFrames"]}
        assert body == dict(m_Radius=.25,m_Offset=dict(x=0.,y=0.),m_Enabled=1)
        assert transform["m_LocalScale"] == dict(x=1.,y=1.,z=1.) and taunts == {0}
        bodies[key] = dict(body=body,scale=transform["m_LocalScale"],base_taunt=0)
    image = LIB.read_bytes()
    assert hashlib.sha256(image).hexdigest() == DIGEST
    native = check_sites(image, {
        "circle_query": {0x2a1cdec:"b #0x9b9b62c",0x2a1bdf8:"bl #0x2a1b310",
                         0x2a1b33c:"bl #0x9b9b5f0",0x2a1b354:"bl #0x9b50294",
                         0x2a1be58:"bl #0x6665928",0x2a1becc:"cbz w8, #0x2a1bfbc",
                         0x2a1bfd0:"bl #0x9b4e6ac",0x2a1c024:"bl #0x9b9a2f0"},
        "operator_hatred": {0x2ae122c:"bl #0x266d70c",0x2ae1230:"str x0, [x19, #0x398]",
                            0x2ae14ec:"add w9, w9, #1",0x2ae14f8:"bl #0x2ae81b4",
                            0x2ae82a0:"ldr x21, [x19, #0x398]",0x2ae82cc:"bl #0x98a6ee4",
                            0x2ae82dc:"bl #0x98a6d98",0x2ae8334:"bl #0x274d974",
                            0x2ae8364:"str x0, [x19, #0x390]",0x2adca14:"ldr x0, [x19, #0x390]"}
    }, {0x2a18000:-0x30000,0x2ae8000:0x50000})
    return dict(enemy=BOMBER,stage="act28side_ex07",attack_radius=radius,selector=options,trigger=trigger,
                ability=attack,animation=dict(name=clip["name"],duration=clip["duration"],on_attack=event["time"],
                playback_speed=binding["speed"],skeleton_sha256=hashlib.sha256(binary).hexdigest(),
                skeleton_bundle=src), energy=dict(initial=board["blacksteel_energy.init_stack_cnt"],
                drain_period=board["dec_energy.interval"],change=board["dec_energy.dec_count"]),
                native_evidence="runs/2026-11-19-device-timeline/native.json",
                projectile=dict(speed=gun["speed"], size=gun["box"],attack_scale=gun["scale"],
                                factor_per_energy_stack=gun["multiplier"],source_at_hit=True),
                selector_components=names,key_update_count=gun["key_steps"],cast_updates=gun["duration_ticks"],
                cooldown_updates=gun["cooldown_ticks"], operator_bodies=bodies, native_collision_and_hatred=native,
                mechanism_reference="https://prts.wiki/w/作战机制#碰撞体积与位置识别",
                priority_reference="https://prts.wiki/w/作战机制#索敌的概念",
                native_addresses=dict(owner_position="0x2ac4508 -> 0x2ac4524 -> 0x2a79b94",
                    first_poll="0x2b15ae0 -> 0x2b221bc -> 0x2ac44c0",
                    no_bounds_marker="0x2a1be58 GetComponent<CircleColliderOverlapFixed>, 0x2a1becc -> 0x2a1bfd0",
                    overlap="0x2a1c024 Physics2D.OverlapCircleNonAlloc",
                    attack_entry="0x2b15aec -> 0x2b1644c",cast_duration="0x2ff4e34 -> 0x2ff4e40 -> 0x2ff3db8",
                    ignore_for_sp="0x316b9e8 -> 0x2b7cc08 -> 0x292dd64 -> 0x292d96c",
                    move_after_cast="0x2b169c4 -> 0x2b169e0", move_enter_animation="0x2b157fc",
                    ready_before_selector="0x2b22180 -> 0x2b22188 -> 0x2b2218c -> 0x2b22194"),
                scope="同版模板、烘焙、基础炮弹及静态索敌绑定。实际开火帧仍取决于炮手的接敌前轨迹。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path)
    dest = parser.parse_args().out
    result = json.dumps(verify(),indent=2,ensure_ascii=False)+"\n"
    if dest:
        dest.write_text(result,encoding="utf8")
    else:
        print(result)
