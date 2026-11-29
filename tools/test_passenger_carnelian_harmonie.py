"""从正式入口运行六个技能的满配常规模组，直到关卡结算。"""
import json
from pathlib import Path
import unittest

from arkengine.caster_stage import run_caster_stage
from arkengine.opening_scene import PinnedTables


EXAMPLES=Path(__file__).resolve().parents[1]/"examples"
PASSENGER="char_472_pasngr"
CARNELIAN="char_426_billro"
HARMONIE="char_297_hamoni"


def example(name):
    request=json.loads((EXAMPLES/name).read_bytes())
    request.pop("end_frame",None)
    return request


def stage_request(uid,slot,module):
    if uid==PASSENGER and slot==3:
        q=example("1-9-passenger-s3-y.json")
    elif uid==HARMONIE:
        q=example("S3-6-harmonie-s2-x.json")
        q["squad"].append(dict(operator="芬",skill=1))
        q["actions"].extend([dict(kind="deploy",operator_id="char_123_fang",row=1,col=4,direction="RIGHT",frame=1620),
                             dict(kind="withdraw",operator_id="char_123_fang",frame=1672)])
    else:
        q=example("1-9-nightmare-s1-y.json")
        q.pop("incoming_hits")
        place,_,button=q["actions"]
        presses=(2200,4300,6400) if uid==PASSENGER else (1600,3500,5400)
        q["actions"]=[dict(place,operator_id=uid,frame=1000),
                      *(dict(button,operator_id=uid,frame=f) for f in presses)]
        q["squad"]=q["squad"][:1]
    q["squad"][0]=dict(operator=uid,skill=slot,module=module,module_level=3)
    return q


class ContinuousSkillTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables=PinnedTables()

    def test_six_skills_with_all_regular_modules_finish(self):
        for uid,slots,modules in ((PASSENGER,(2,3),"XY"),(CARNELIAN,(1,2,3),"XY"),(HARMONIE,(2,),"X")):
            for slot in slots:
                for module in modules:
                    with self.subTest(operator=uid,skill=slot,module=module):
                        result=run_caster_stage(self.tables,stage_request(uid,slot,module))
                        events=result["events"]
                        self.assertTrue(any(e["kind"]=="cast_commit" for e in events))
                        if uid==PASSENGER and slot==2:
                            hits=[e for e in events if e["kind"]=="chain_impact" and e["skill_attack"]]
                        elif uid==PASSENGER:
                            hits=[e for e in events if e["kind"]=="storm_hit"]
                            self.assertEqual(8,sum(e["kind"] in ("empty_storm_pulse","storm_pulse") for e in events))
                        elif uid==CARNELIAN:
                            hits=[e for e in events if e["kind"]=="area_target_hit"]
                        else:
                            self.assertTrue(any(e["kind"]=="water_damage" for e in events))
                            self.assertTrue(any(e["kind"]=="register_block" for e in events))
                            hits=[e for e in events if e["kind"]=="projectile_hit"]
                        self.assertTrue(hits)
                        self.assertLess(hits[-1]["frame"],result["through_frame"])
                        self.assertEqual(result["stop"],"stage_victory_projected" if result["remaining_life"] else "stage_defeat")

    def test_withdraw_and_redeploy_on_the_same_wave_clock(self):
        for uid,slot,module,hit in ((PASSENGER,3,"Y","storm_hit"),(CARNELIAN,2,"Y","area_target_hit"),(HARMONIE,2,"X","water_damage")):
            with self.subTest(operator=uid):
                q=stage_request(uid,slot,module)
                place=q["actions"][0]
                q["clock"]["fragment_start_frame"]+=3300
                q["actions"]=[place,dict(kind="withdraw",operator_id=uid,frame=place["frame"]+60),
                              *(dict(a,frame=a["frame"]+3300) for a in q["actions"])]
                result=run_caster_stage(self.tables,q)
                frames=[e["frame"] for e in result["events"] if e["kind"]=="deployed" and e["operator_id"]==uid]
                self.assertEqual(frames,[place["frame"],place["frame"]+3300])
                self.assertTrue(any(e["kind"]==hit and e["frame"]>frames[-1] for e in result["events"]))
                self.assertIn(result["stop"],("stage_victory_projected","stage_defeat"))


if __name__=="__main__":
    unittest.main()
