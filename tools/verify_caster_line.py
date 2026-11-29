"""Check owner-range spell reselect, two ordinary blasts and a ranged caster's hatred sort on S3-6."""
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
    def replay(key, *, frame=618, row=6, col=4, direction="RIGHT", end=841, ranged=False):
        unit = dict(operator_id=key,level=30 if ranged else 1,elite=0,potential=6,
                    skill=None if ranged else 1,skill_level=None if ranged else 1,module=None,module_level=None)
        request = dict(stage_id="sub_03-3-1",squad=[unit],actions=[dict(operator_id=key,frame=frame,row=row,col=col,direction=direction)],
                       clock=dict(fragment_start_frame=490,cost_input_order="cost_before_input",spawn_schedule="native_wave"),
                       movement=dict(first_born_tick_delay_frames=1),end_frame=end,track_attack_range=True,
                       track_ordinary_attack=True,track_damage=not ranged)
        result = run_opening(request,tables=tables)
        assert result["code"] == "S3-6" and not result["movement"]["unresolved_profiles"]
        return request,result
    first, second = "w0-f0-a0-n0","w0-f0-a0-n1"
    examples = []
    for key,damage,charge in (("char_4051_akkord",388,979),("char_489_serum",466,None),("char_446_aroma",456,918)):
        request,result = replay(key)
        assert result["ordinary_attack"].get("first_automatic_charge_frame") == charge
        assert result["volley_damage"]["status"] == "conditional_direct_line_damage"
        follow = result["caster_repeat"]
        assert follow["stop"] == "second_impact" and follow["first_ready_frame"] == 758
        for payload,frame,expected in ((result["volley_damage"],692,{first:1550-damage}),
                                      (follow["damage"],779,{first:1550-2*damage,second:1550-damage})):
            for branch in payload["scenarios"]:
                assert branch["impact_frame"] == frame and {h["instance"] for h in branch["hits"]} == expected.keys()
                for hit in branch["hits"]:
                    assert hit["guaranteed"] and hit["hp_lower_after_q32"] == hit["hp_upper_after_q32"]
                    assert abs(hit["hp_lower_after_q32"]/ONE-expected[hit["instance"]]) < .0001
        examples.append(dict(request=request,first_impact=692,second_impact=779,first_automatic_charge_frame=charge,
                             hp_intervals=follow["hp_intervals"]))
    for deployment,cast,impact,trigger,receivers in ((752,784,805,first,[second]),(820,852,873,second,[])):
        request,result = replay("char_489_serum",frame=deployment,row=5,col=7,direction="UP",end=900)
        payload = result["volley_damage"]
        for branch in payload["scenarios"]:
            assert (branch["target"],branch["start_frame"],branch["impact_frame"]) == (trigger,cast,impact)
            assert [h["instance"] for h in branch["hits"]] == receivers and all(h["guaranteed"] for h in branch["hits"])
            assert branch["resistance_cases"][0]["frames"][0]["hp_upper_after_q32"] == 1550*ONE
        examples.append(dict(request=request,admission_target=trigger,start=cast,impact=impact,
                             damage_receivers=payload["scenarios"][0]["hits"]))
    for key,why in (("char_134_ifrit","caster_outgoing_modifiers_unreviewed"),("char_4229_aphris","unreviewed_ordinary_ability")):
        _,result = replay(key)
        assert result["volley_damage"]["reason"] == why
    request,result = replay("char_501_durin",frame=726,row=5,col=7,ranged=True)
    for cast in result["ordinary_attack"]["scenarios"]:
        assert cast["start_frame"] == 758 and cast["priority"]["target"] == first
        assert cast["priority"]["filter"] == "HATRED_DES" and cast["stop"] == "first_projectile_released"
    return dict(stage="S3-6",ordinary_blasts=examples,ranged_priority=dict(request=request,casts=result["ordinary_attack"]["scenarios"]),
                references=["https://prts.wiki/w/协律","https://prts.wiki/w/伊芙利特","https://prts.wiki/w/谬因"])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path)
    path=parser.parse_args().output
    payload=json.dumps(verify(),ensure_ascii=False,indent=2)+"\n"
    if path:
        path.write_text(payload,encoding="utf-8")
    else:
        sys.stdout.write(payload)
