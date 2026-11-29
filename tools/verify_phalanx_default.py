"""Replay all V079 phalanx casters while an enemy is inside their default attack range."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from arkengine.opening_scene import PinnedTables
from arkengine.opening_replay import run_opening


def verify():
    tables = PinnedTables()
    units = tables.read("excel/character_table.json")
    base = dict(stage_id="sub_03-3-1",end_frame=785,movement=dict(first_born_tick_delay_frames=1),
                clock=dict(fragment_start_frame=490,cost_input_order="cost_before_input",spawn_schedule="native_wave"),
                track_attack_range=True,track_ordinary_attack=True,track_damage=True)
    loadouts = {"char_344_beewax":"uniequip_002_beewax","char_388_mint":None,"char_426_billro":"uniequip_002_billro",
                "char_4080_lin":"uniequip_003_lin","char_1046_sbell2":"uniequip_002_sbell2"}
    assert set(loadouts)=={k for k,u in units.items() if k.startswith("char_") and
                           u["subProfessionId"]=="phalanx" and not u["isNotObtainable"]}
    rows = []
    for key,module in loadouts.items():
        unit = dict(operator_id=key,elite=2,level=units[key]["phases"][2]["maxLevel"],potential=6,skill=1,
                    skill_level=10,module=module,module_level=3 if module else None)
        action = dict(frame=618,row=5,col=7,direction="RIGHT",operator_id=key)
        request = dict(base,squad=[unit],actions=[action])
        report = run_opening(request,tables=tables)
        attack = report["ordinary_attack"]
        contact = report["attack_range"]["first_contact"]
        assert contact is not None and contact["frame"]<attack["through_frame"]==785
        assert report["volley_damage"]["status"]=="no_ordinary_attack" and attack["ordinary_attack_count"]==0
        assert attack["disarm"]["flag"]==("DISARMED" if key=="char_1046_sbell2" else "FORCE_DISARMED")
        enhanced = key in ("char_344_beewax","char_426_billro")
        assert attack["ordinary_trait_modifiers"]==dict(defense_ratio_added=2.15 if enhanced else 2,
                                                        resistance_added=25 if enhanced else 20)
        rows.append(dict(unit=unit,action=action,contact=contact,default=attack))
    auto = dict(request,squad=[dict(unit,skill=2)])
    assert run_opening(auto,tables=tables)["ordinary_attack"]["reason"]=="automatic_skill_changes_phalanx_mode"
    switched = dict(request,track_skill_points=True,
                    actions=[action,dict(frame=770,kind="skill",operator_id=unit["operator_id"])])
    last = run_opening(switched,tables=tables)
    if (last.get("stop") or {}).get("reason")=="skill_configuration_unresolved":
        assert last["ordinary_attack"]["through_frame"] == 769
    return dict(request_common=base,cases=rows,automatic_skill=auto["squad"][0],
                automatic_boundary="automatic_skill_changes_phalanx_mode",button_probe=last.get("stop"),
                mechanics_reference="https://prts.wiki/w/薄绿")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path)
    args = parser.parse_args()
    data = json.dumps(verify(),ensure_ascii=False,indent=2)+"\n"
    if args.output:
        args.output.write_text(data,encoding="utf-8")
    else:
        sys.stdout.write(data)
