"""Verify two 1.1-tile splash hits against the natural first slug pair on S3-6."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from arkengine.fixed import ONE
from arkengine.opening_replay import run_opening
from arkengine.opening_scene import PinnedTables


def verify():
    tables = PinnedTables()
    cases = []
    for key, potential, elite, level, second_impact, first_hp in [
            ("char_009_12fce",6,0,30,775,1044),("char_121_lava",1,1,55,775,908),
            ("char_121_lava",6,1,55,769,908)]:
        unit = dict(operator_id=key,potential=potential,elite=elite,level=level,skill=1 if elite else None,
                    skill_level=7 if elite else None,module=None,module_level=None)
        request = dict(stage_id="sub_03-3-1",squad=[unit],
            actions=[dict(frame=618,row=5,col=7,direction="RIGHT",operator_id=key)],
            clock=dict(fragment_start_frame=490,cost_input_order="cost_before_input",spawn_schedule="native_wave"),
            end_frame=785,movement=dict(first_born_tick_delay_frames=1),track_attack_range=True,
            track_ordinary_attack=True,track_damage=True)
        replay = run_opening(request,tables=tables)
        first, repeat = replay["volley_damage"],replay["caster_repeat"]
        assert replay["code"] == "S3-6" and not replay["movement"]["unresolved_profiles"]
        assert first["status"] == "conditional_direct_splash_damage" and repeat["stop"] == "second_impact"
        assert {s["impact_frame"] for s in repeat["damage"]["scenarios"]} == {second_impact}
        names = {"w0-f0-a0-n0","w0-f0-a0-n1"}
        for branch in first["scenarios"]:
            assert branch["impact_frame"] == 688 and {h["instance"] for h in branch["hits"]} == names
            assert len(branch["hits"]) == 2 and all(h["guaranteed"] for h in branch["hits"])
            assert all(abs(h["hp_upper_after_q32"]/ONE-first_hp)<.0001 for h in branch["hits"])
        if key == "char_009_12fce":
            assert all(s["priority"]["target"]=="w0-f0-a0-n0" for s in repeat["casts"])
            assert all(rows[-1]["hp_lower_q32"]==rows[-1]["hp_upper_q32"] and
                       abs(rows[-1]["hp_upper_q32"]/ONE-538)<.0001 for rows in repeat["hp_intervals"].values())
        first_scenario = first["scenarios"][0]
        cases.append(dict(request=request,delivery=replay["ordinary_projectiles"]["status"],
            radius=first["radius"],attack_q32=first["attack_q32"],first_start=first_scenario["start_frame"],
            first_frame=first_scenario["impact_frame"],first_receivers=first_scenario["hits"],
            second_start=repeat["first_ready_frame"],second_frame=second_impact,
            second_primary_candidates=sorted({c["target"] for c in repeat["casts"]}),
            hp_history=repeat["hp_intervals"]))
    return dict(stage="S3-6",sources=["https://prts.wiki/w/12F","https://prts.wiki/w/炎熔",
                                      "https://prts.wiki/w/作战机制"],cases=cases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path)
    path = parser.parse_args().output
    payload = json.dumps(verify(),ensure_ascii=False,indent=2)+"\n"
    if path:
        path.write_text(payload,encoding="utf-8")
    else:
        sys.stdout.write(payload)
