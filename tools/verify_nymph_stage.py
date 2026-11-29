"""Run both Nymph skills on native waves, including the moving primary and two simultaneous targets."""
import json
from pathlib import Path

from arkengine.caster_prefabs import caster_prefab_evidence
from arkengine.caster_prts import _records
from arkengine.caster_stage import run_caster_stage
from arkengine.opening_scene import PinnedTables
from tools.verify_nymph_flight import verify as check_flight


def verify():
    native=check_flight()
    tables=PinnedTables()
    root=Path(__file__).resolve().parents[1]
    cases={}
    for name in ("S3-6-nymph-s2-x","S2-1-nymph-s2-x","SK-3-nymph-s3-y"):
        tables.begin_scene()
        req=json.loads((root/"examples"/(name+".json")).read_bytes())
        result=run_caster_stage(tables,req)
        assert result["stop"]=="horizon" and result["through_frame"]==req["end_frame"]==result["skill_end_frame"]
        assert result["first_unblocked_recovery_tick"]==result["skill_end_frame"]+2
        events=result["events"]
        if result["skill"]==2:
            main,=(e for e in events if e["kind"]=="primary_hit")
            splash,=(e for e in events if e["kind"]=="splash_hit")
            query,=(e for e in events if e["kind"]=="splash_query")
            assert main["blast_center"]==query["center"] and splash["frame"]==main["frame"]+9
            assert splash["hp_q32"]==0
            if name.startswith("S3-6"):
                assert result["cast"]["sp_before"]==24 and result["cast"]["sp_after"]==12
                assert (main["frame"],main["target"],splash["target"])==(1636,"w0-f0-a0-n0","w0-f0-a0-n1")
            else:
                assert (main["frame"],main["target"],splash["target"])==(624,"w0-f0-a0-n0","w0-f0-a0-n0")
                assert main["hp_q32"]>0 and main["dark_buildup"]["amount_q32"]>0 and not main["fear_immune"]
                assert main["max_displacement_before_splash"]<.114
        else:
            targeted=[e for e in events if e["kind"]=="s3_attack_start" and len(e["targets"])==2]
            assert [e["frame"] for e in targeted[:2]]==[2900,3077]
            hits=[e for e in events if e["kind"]=="s3_hit" and 2910<e["frame"]<2920]
            assert [(e["frame"],e["target"]) for e in hits]==list(zip((2916,2917),targeted[0]["targets"]))
            assert hits[0]["hp_q32"]==0 and hits[1]["hp_q32"]>0
            dep=caster_prefab_evidence(tables,"char_4146_nymph",3,module_id=result["module"],module_level=3)
            main,=(c["fields"] for c in dep["character"]["components"] if c["path"]=="Modes/S3/Body/Attack"
                   and c["script"]=="RangedAttackWithExtraActions")
            branch,=json.loads(main["_actions"]["SerializedState"])
            assert branch["_conditionNode"]["_recoveryType"]=="DARK"
            assert [n["_damageType"] for n in branch["_succeedNodes"] if "_damageType" in n]==["MAGICAL","ELEMENT"]
        cases[name]=dict(request=req,replay=result)
    return dict(prts=_records()["char_4146_nymph"]["source"]["permalink"],native=native,cases=cases)


if __name__=="__main__":
    print(json.dumps(verify(),indent=2,ensure_ascii=False,allow_nan=False))
