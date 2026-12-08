import json
from pathlib import Path
import unittest

from arkengine.caster_stage import run_caster_stage
from arkengine.opening_scene import PinnedTables


class EyjaManualStage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables=PinnedTables()

    def sample(self,name):
        path=Path(__file__).resolve().parents[1]/"examples"/name
        return run_caster_stage(self.tables,json.loads(path.read_bytes()))

    def test_ordinary_attack_waits_for_cooldown_after_its_animation(self):
        path = Path(__file__).resolve().parents[1] / "examples/1-9-eyja-s3.json"
        request = json.loads(path.read_bytes())
        request["actions"] = request["actions"][:1]
        request["end_frame"] = 625
        events = run_caster_stage(self.tables, request)["events"]
        attacks = [e for e in events if e["kind"] == "ordinary_attack"]
        self.assertEqual([(e["frame"], e["target"]) for e in attacks],
                         [(555, "w0-f0-a0-n0"), (604, "w0-f0-a0-n0")])
        self.assertEqual([e["frame"] for e in events if e["kind"] == "projectile_release"], [576, 625])

    def test_volcano_researches_after_the_previous_projectile_kills_its_lock(self):
        result=self.sample("1-9-eyja-s3.json")
        self.assertEqual([(e["kind"],e["frame"]) for e in result["events"][2:]],[
            ("volcano_mode",493),("volcano_attack",554),("volcano_projectiles",569),("volcano_attack",570),
            ("volcano_hit",577),("volcano_spell_no_target",585)])
        self.assertEqual((result["through_frame"],result["hp_q32"]["w0-f0-a0-n0"],result["arrival_windows"]),
                         (600,0,{"w0-f0-a0-n0":(577,577)}))

    def test_volcano_keeps_trigger_input_after_second_shuffle_in_real_seven_enemy_wave(self):
        request=json.loads((Path(__file__).resolve().parents[1]/"examples/1-9-eyja-s3.json").read_bytes())
        request.update(stage_id="sub_03-3-1",end_frame=604)
        request["actions"][0].update(row=4,col=7)
        request["actions"][1]["frame"]=575
        ids=["w0-f0-"+x for x in ("a0-n0","a0-n1","a1-n0","a1-n1","a1-n2","a2-n0","a2-n1")]
        for seed,trigger,cast,final in ((27,6,[2,3,5,1,0,4],[2,3,5,1,0,6]),
                                        (74,4,[1,4,5,6,0,3],[1,4,5,6,0,3])):
            request["eyja_deployment_seed"]=seed
            result=run_caster_stage(self.tables,request)
            first,second=(e for e in result["events"] if e["kind"]=="volcano_attack")
            self.assertEqual((first["frame"],first["eligible_in_uid_order"],first["stream_draws"]),(577,ids,[1,13]))
            self.assertEqual(first["trigger_target"],ids[trigger])
            self.assertEqual(first["cast_selection"],[ids[i] for i in cast])
            self.assertEqual(first["target_set"],[ids[i] for i in final])
            emitted,=(e for e in result["events"] if e["kind"]=="volcano_projectiles")
            self.assertEqual((emitted["frame"],emitted["target_set"]),(592,first["target_set"]))
            self.assertEqual((second["frame"],second["stream_draws"],len(second["target_set"])),(593,[13,23],6))
            self.assertEqual(set(second["eligible_in_uid_order"]),set(second["target_set"]))

    def test_volcano_vertical_deployment_resolves_front_channel_mount(self):
        path = Path(__file__).resolve().parents[1] / "examples/1-9-eyja-s3.json"
        for direction, spawn_delay, expected in (
                ("DOWN", 0, [(582, "w0-f0-a0-n0"), (696, "w0-f0-a1-n0")]),
                ("UP", 300, [(665, "w0-f0-a0-n0")])):
            with self.subTest(direction=direction):
                request = json.loads(path.read_bytes())
                request["actions"][0]["direction"] = direction
                request["clock"]["fragment_start_frame"] = spawn_delay
                request["end_frame"] = 720
                result = run_caster_stage(self.tables, request)
                self.assertEqual((result["stop"], result["through_frame"]), ("horizon", 720))
                self.assertEqual([(e["frame"], e["receiver"]) for e in result["events"]
                                  if e["kind"] == "volcano_hit"], expected)

    def test_eyja_deployment_and_volcano_share_seed_with_enemy_births(self):
        request=json.loads((Path(__file__).resolve().parents[1]/"examples/1-9-eyja-s3.json").read_bytes())
        request.update(stage_id="sub_03-3-1",end_frame=597,battle_random_seed=27)
        request["actions"][0].update(row=4,col=7)
        request["actions"][1]["frame"]=575
        request["eyja_deployment_seed"]=27
        result=run_caster_stage(self.tables,request)
        first,second=[e for e in result["events"] if e["kind"]=="volcano_attack"]
        self.assertEqual((first["frame"],first["stream_draws"],first["trigger_target"]),
                         (577,[15,27],"w0-f0-a0-n1"))
        self.assertEqual((second["frame"],second["stream_draws"]),(593,[27,37]))

        request["battle_random_seed"]=request["eyja_deployment_seed"]=74
        result=run_caster_stage(self.tables,request)
        deploy,=(e for e in result["events"] if e["kind"]=="deployment")
        self.assertEqual((deploy["sp"],result["stop"],result["through_frame"]),(70,"horizon",request["end_frame"]))
        self.assertTrue(any(e["kind"]=="skill_input_rejected" and e["frame"]==575 for e in result["events"]))

    def test_volcano_expires_and_default_projectiles_damage_newly_arrived_enemy(self):
        path = Path(__file__).resolve().parents[1] / "examples/1-9-eyja-s3.json"
        request = json.loads(path.read_bytes())
        request["clock"]["fragment_start_frame"] = 620
        request["end_frame"] = 1300
        result = run_caster_stage(self.tables, request)
        self.assertEqual((result["stop"], result["through_frame"]), ("horizon", 1300))
        self.assertEqual([e["frame"] for e in result["events"] if e["kind"] == "volcano_mode_ended"], [942])
        self.assertEqual([(e["frame"], e["damage_q32"], e["hp_q32"]) for e in result["events"]
                          if e["kind"] == "ordinary_hit"],
                         [(1204, 4404402945201, 2682293093199), (1253, 4404402945201, 0)])

    def test_redeployment_rerolls_and_preserves_the_stage_clock(self):
        request=json.loads((Path(__file__).resolve().parents[1]/"examples/1-9-eyja-s3.json").read_bytes())
        place,button=request["actions"]
        place.update(row=2,col=6,frame=365)
        request["squad"][0]["module"]="Y"
        request.update(battle_random_seed=27,end_frame=3300)
        request.pop("eyja_deployment_seed")
        request["clock"]["fragment_start_frame"]=3000
        request["actions"]=[place,dict(button,kind="withdraw",frame=420),dict(place,frame=500),
                            dict(place,frame=2600),dict(button,frame=3100)]
        result=run_caster_stage(self.tables,request)
        events=result["events"]
        self.assertEqual([(e["frame"],e["sp"]) for e in events if e["kind"]=="deployment"],[(365,74),(2600,72)])
        self.assertEqual([(e["frame"],e["reason"]) for e in events if e["kind"]=="deploy_rejected"],[(500,"redeploy_cooldown")])
        self.assertEqual([e["frame"] for e in events if e["kind"]=="volcano_cast"],[3100])
        self.assertEqual(result["through_frame"],3300)

    def test_enemy_births_and_ifrit_rolls_advance_eyjas_deployment_seed(self):
        request=json.loads((Path(__file__).resolve().parents[1]/"examples/SK-3-ifrit-s2-x.json").read_bytes())
        request["end_frame"]=1690
        request["squad"].append(dict(operator="艾雅法拉",skill=2,module="X"))
        request["actions"].append(dict(kind="deploy",operator_id="char_180_amgoat",frame=1680,row=4,col=6,direction="UP"))
        result=run_caster_stage(self.tables,request)
        rolls=[(e["frame"],e["attempt"]) for e in result["events"] if e["kind"]=="rhine_circuit"]
        self.assertEqual(rolls,[(906,7),(1072,2),(1237,2),(1402,2),(1567,7)])
        deployed=next(e for e in result["events"] if e["kind"]=="deployment" and e["frame"]==1680)
        # Seven births (two draws each), five Rhine Circuit rolls and Eyja's single deployment draw.
        self.assertEqual((result["random_draws"],deployed["talent"]["sp"]),(20,15))

    def test_mixed_squad_flame_breath_at_withdrawal_and_from_deck(self):
        request=json.loads((Path(__file__).resolve().parents[1]/"examples/1-9-eyja-s3.json").read_bytes())
        place,button=request["actions"]
        place.update(row=2,col=6,frame=365)
        uid="char_210_stward"
        ally=dict(place,operator_id=uid,row=1,col=5,frame=1050)
        request["squad"].append(dict(operator="史都华德",skill=1))
        request["clock"]["fragment_start_frame"]=1300
        target="w0-f0-a0-n0"
        request.update(end_frame=1470,ally_arts_hits=[dict(operator_id=uid,frame=f,target=target,attack=50) for f in (1419,1421)])
        for module,deck_only,expected in (("Y",False,[58,50]),("X",False,[62,62]),("X",True,[62,62]),("Y",True,[50,50])):
            with self.subTest(module=module,deck_only=deck_only):
                request["squad"][0]["module"]=module
                request["actions"]=[ally] if deck_only else [place,ally,dict(button,kind="withdraw",frame=1420)]
                self.tables.begin_scene()
                result=run_caster_stage(self.tables,request)
                self.assertEqual([round(e["damage_q32"]/2**32) for e in result["events"] if e["kind"]=="ally_arts_impact"],expected)
                self.assertTrue(any(e["kind"]=="ally_deployed" and e["operator_id"]==uid for e in result["events"]))
                self.assertEqual(result["deployment"] is None,deck_only)
