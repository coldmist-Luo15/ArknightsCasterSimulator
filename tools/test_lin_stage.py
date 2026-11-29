import json
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
from arkengine.caster_stage import run_caster_stage
from arkengine.caster_model import run_caster
from arkengine.fixed import ONE
from arkengine.lin_interactions import LIN
from arkengine.opening_scene import PinnedTables


class LinOrdinaryStage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables=PinnedTables()

    def run_sample(self,suffix):
        sample=Path(__file__).resolve().parents[1]/"examples"/f"1-9-lin-{suffix}.json"
        return run_caster_stage(self.tables,json.loads(sample.read_text(encoding="utf8")))

    def test_s3_block_priority_and_attachment_order_change_shatter(self):
        lin=dict(template="lin_t_1")
        complete=dict(template="damage_block[all]")
        equal=dict(complete,on_event_priority=1000)
        for attached,breaks in (([complete,lin],True),([equal,lin],False),([lin,equal],True)):
            hit=dict(kind="barrier_hit",frame=9,skill_active=True,barrier_active=True,ignore_block=False,
                     incoming_after_defense=1000,attached_block_buffs=attached)
            replay=run_caster(self.tables,dict(loadout=dict(operator="林",skill=3,module="X"),events=[hit]))
            result=replay["events"][0]["result"]
            self.assertEqual((result["breaks"],result["hp_loss_q32"],result["absorbed_q32"]),
                             (breaks,0,600*ONE if breaks else 0))

    def test_s3_damage_resistance_and_barrier_share_default_priority(self):
        lin = dict(template="lin_t_1_s_3")
        resistance = dict(template="damage_resistance", resistance=.5)
        for damage_type, attached, breaks, loss in (
                ("MAGICAL", [resistance, lin], False, 0),
                ("PHYSICAL", [lin, resistance], True, 200),
                ("PURE", [resistance, lin], True, 400)):
            with self.subTest(damage_type=damage_type, attached=attached):
                hit = dict(kind="barrier_hit", frame=9, skill_active=True, barrier_active=True,
                           ignore_block=False, incoming_after_defense=1000, damage_type=damage_type,
                           attached_block_buffs=attached)
                replay = run_caster(self.tables, dict(loadout=dict(operator="林", skill=3, module="X"),
                                                      events=[hit]))
                result = replay["events"][0]["result"]
                self.assertEqual((result["breaks"], result["hp_loss_q32"]), (breaks, loss * ONE))

    def test_s1_nonlethal_and_sluggish_expiry(self):
        path=Path(__file__).resolve().parents[1]/"examples/1-9-lin-s1-x.json"
        request=json.loads(path.read_bytes())
        result=run_caster_stage(self.tables,dict(request,end_frame=700))
        self.assertEqual((result["stop"],result["through_frame"]),("horizon",700))
        damage,follow_up=(e for e in result["events"] if e["kind"]=="area_arts_damage")
        target="w0-f0-a0-n0"
        self.assertEqual((damage["frame"],damage["hits"][target]["hp_after_q32"]),(564,8589987329))
        self.assertEqual((follow_up["frame"],follow_up["hits"][target]["hp_after_q32"]),(654,0))
        first,last,resumed=(e for e in result["events"] if e["kind"]=="sluggish_motion")
        self.assertEqual([(r["frame"],r["sluggish_active"]) for r in (first,last,resumed)],
                         [(565,True),(595,True),(596,False)])
        self.assertLess(resumed["position"][0],last["position"][0])

    def test_s1_hits_an_ordinary_airborne_target_and_retimes_its_route(self):
        from tools.test_phalanx_deployment import FlyingWaveTables

        path=Path(__file__).resolve().parents[1]/"examples/1-9-lin-s1-x.json"
        request=json.loads(path.read_bytes())
        request.update(stage_id="sub_03-3-1",end_frame=1370)
        request["clock"]["fragment_start_frame"]=490
        request["squad"][0]["module"]="Y"
        request["actions"][0].update(row=2,col=3)
        request["actions"][1]["frame"]=1283
        result=run_caster_stage(FlyingWaveTables(),request)
        self.assertEqual((result["stop"],result["through_frame"]),("horizon",1370))
        key="w0-f0-a0-n0"
        self.assertEqual(result["spawns"][key]["enemy"],"enemy_1005_yokai")
        hit,=(e for e in result["events"] if e["kind"]=="area_arts_damage")
        self.assertEqual((hit["frame"],hit["hits"][key]["aura_stacks"]),(1307,1))
        first,last,resume=(e for e in result["events"] if e["kind"]=="sluggish_motion")
        self.assertEqual([(e["frame"],e["sluggish_active"]) for e in (first,last,resume)],
                         [(1308,True),(1338,True),(1339,False)])
        self.assertGreater(last["position"][1]-resume["position"][1],.01)

    def test_s1_slows_an_airborne_enemy_across_a_visible_wait_checkpoint(self):
        from tools.test_phalanx_deployment import FlyingWaveTables

        class WaitTables(FlyingWaveTables):
            hidden=False
            timed=None

            def read(self,relative):
                table=super().read(relative)
                if relative.endswith("level_sub_03-3-1.json"):
                    steps=table["routes"][0]["checkpoints"]
                    sample=steps[-1]
                    steps.append(dict(sample,position=dict(row=1,col=4)))
                    if self.hidden:
                        steps.append(dict(sample,type="DISAPPEAR",position=dict(row=0,col=0)))
                    if self.timed:
                        table["waves"][0]["fragments"][0]["preDelay"]=2.5
                    steps.append(dict(sample,type=self.timed or "WAIT_FOR_SECONDS",time=28.6 if self.timed else .5,
                                      position=dict(row=0,col=0)))
                    if self.hidden:
                        steps.append(dict(sample,type="APPEAR_AT_POS",position=dict(row=1,col=3)))
                return table

        path=Path(__file__).resolve().parents[1]/"examples/1-9-lin-s1-x.json"
        request=json.loads(path.read_bytes())
        request.update(stage_id="sub_03-3-1",end_frame=1460)
        request["clock"]["fragment_start_frame"]=490
        request["actions"][0].update(row=2,col=3)
        request["actions"][1]["frame"]=1283
        result=run_caster_stage(WaitTables(),request)
        self.assertEqual((result["stop"],result["through_frame"]),("horizon",1460))
        self.assertEqual([(e["frame"],e["event"],e["command"]) for e in result["events"] if e["kind"]=="enemy_checkpoint"],
                         [(1317,"checkpoint_begin","WAIT_FOR_SECONDS"),(1333,"checkpoint_reached","WAIT_FOR_SECONDS")])
        self.assertEqual([e["frame"] for e in result["events"] if e["kind"]=="area_arts_damage"],[1307,1397])

        request["actions"][1]["frame"]=1292
        result=run_caster_stage(WaitTables(),request)
        self.assertEqual((result["stop"],result["through_frame"]),("horizon",1460))
        self.assertEqual([(e["frame"],e["event"]) for e in result["events"] if e["kind"]=="enemy_checkpoint"],
                         [(1325,"checkpoint_reached")])
        self.assertEqual([e["frame"] for e in result["events"] if e["kind"]=="area_arts_damage"],[1316,1406])

        request["actions"][1]["frame"]=1283
        hidden=WaitTables()
        hidden.hidden=True
        result=run_caster_stage(hidden,request)
        self.assertEqual((result["stop"],result["through_frame"]),("horizon",1460))
        entries=[(e["frame"],e["command"]) for e in result["events"] if e.get("event")=="checkpoint_begin"]
        self.assertEqual(entries,[(1317,"DISAPPEAR"),(1318,"WAIT_FOR_SECONDS"),(1334,"APPEAR_AT_POS")])
        self.assertEqual([e["frame"] for e in result["events"] if e["kind"]=="area_arts_damage"],[1307,1397])

        for command,press,frames in (("WAIT_CURRENT_FRAGMENT_TIME",1283,[1317,1349]),
                                     ("WAIT_CURRENT_FRAGMENT_TIME",1292,[1349]),
                                     ("WAIT_CURRENT_WAVE_TIME",1283,[1317,1318])):
            with self.subTest(command=command,press=press):
                timed=WaitTables()
                timed.timed=command
                request["actions"][1]["frame"]=press
                result=run_caster_stage(timed,request)
                self.assertEqual((result["stop"],result["through_frame"]),("horizon",1460))
                self.assertEqual([e["frame"] for e in result["events"] if e.get("command")==command],frames)

    def test_s1_kill_releases_the_next_wave_and_both_waves_fight(self):
        from arkengine.opening_scene import load_opening_scene

        path=Path(__file__).resolve().parents[1]/"examples/1-9-lin-s1-x.json"
        request=json.loads(path.read_bytes())
        request.update(stage_id="sub_03-3-1",end_frame=1700)
        request["clock"]["fragment_start_frame"]=490
        request["actions"][0].update(row=2,col=3)
        request["actions"][1]["frame"]=1100
        tables=PinnedTables()
        level=load_opening_scene(tables=tables,stage_id=request["stage_id"]).level
        wave=level["waves"][0]
        action=dict(deepcopy(wave["fragments"][0]["actions"][0]),count=1)
        wave["fragments"]=[dict(preDelay=0,actions=[action])]
        following=dict(action,preDelay=0,autoPreviewRoute=False)
        level["waves"][:]=[wave,dict(wave,fragments=[dict(preDelay=0,actions=[following])])]
        result=run_caster_stage(tables,request)
        self.assertEqual((result["stop"],result["through_frame"]),("stage_victory_projected",1680))
        self.assertIsNone(result["wave_schedule_pending"])
        self.assertEqual(result["spawns"]["w1-f0-a0-n0"]["frame"],1126)
        self.assertEqual(result["scheduler_release_frames"],{"w0-f0-a0-n0":1124,"w1-f0-a0-n0":1649})

    def test_s1_continues_past_thrower_and_story_to_stage_result(self):
        path=Path(__file__).resolve().parents[1]/"examples/1-9-lin-s1-x.json"
        request=json.loads(path.read_bytes())
        request["end_frame"]=4520
        before_gate=run_caster_stage(self.tables,request)
        self.assertEqual((before_gate["stop"],before_gate["through_frame"]),("stage_victory_projected",4465))
        self.assertEqual(len(before_gate["scheduler_release_frames"]),35)
        request["clock"]["stage_played_state"]="THREE_STAR"
        for module,end in (("X",4465),("Y",4396)):
            with self.subTest(module=module):
                request["squad"][0]["module"]=module
                result=run_caster_stage(self.tables,request)
                self.assertEqual((result["stop"],result["through_frame"],result["remaining_life"]),
                                 ("stage_victory_projected",end,8))
                self.assertEqual(result["battle_outcome"]["confirmed_processed_by_scenario"],[35])
        idle=run_caster_stage(self.tables,dict(request,actions=request["actions"][:1],end_frame=1430))
        start,release,hit=(e for e in idle["events"] if e["kind"].startswith("cocktail_"))
        self.assertEqual((start["frame"],release["frame"],hit["frame"],hit["hp_loss_q32"]),
                         (1391,1414,1424,0))

    def test_s1_switches_back_and_enters_attack_mode_again(self):
        request = json.loads((Path(__file__).resolve().parents[1] / "examples/1-9-lin-s1-x.json").read_bytes())
        request["clock"]["fragment_start_frame"] = 470
        request["end_frame"] = 1190
        request["actions"].extend(dict(kind="skill", operator_id=LIN, phase="after_tick", frame=f)
                                  for f in (545, 718, 928, 929))
        result = run_caster_stage(self.tables, request)
        events = result["events"]
        self.assertEqual((result["stop"], result["through_frame"]), ("horizon", 1190))
        self.assertEqual([(e["frame"], e["mode"]) for e in events if e["kind"] == "mode_switch"],
                         [(550, 1), (778, 0), (939, 1)])
        self.assertEqual([(e["frame"],e["phase"],e["resistance_q32"]//ONE)
                          for e in events if e["kind"]=="lin_defense_update"],
                         [(365,"INPUT",40),(550,"UNITY_FIXED_RESUME",15),(551,"OBJECTS",25),
                          (778,"UNITY_FIXED_RESUME",50),(780,"OBJECTS",40),
                          (939,"UNITY_FIXED_RESUME",15),(942,"OBJECTS",25)])
        self.assertEqual([(e["frame"], e["sp"], e["outcome"]) for e in events if e["kind"] == "skill_button"],
                         [(540, 5, "toggle_applied"), (545, 5, "toggle_animation_in_progress"),
                          (718, 5, "toggle_applied"), (928, 4, "insufficient_sp"), (929, 5, "toggle_applied")])
        target = "w0-f0-a0-n0"
        self.assertEqual([(e["frame"], e["hits"][target]["hp_after_q32"])
                          for e in events if e["kind"] == "area_arts_damage"], [(986, 8589987329), (1076, 0)])

    def test_s1_continues_to_the_ordinary_victory_window_after_last_kill(self):
        from arkengine.opening_scene import load_opening_scene

        path=Path(__file__).resolve().parents[1]/"examples/1-9-lin-s1-x.json"
        request=json.loads(path.read_bytes())
        request["end_frame"]=900
        tables=PinnedTables()
        waves=load_opening_scene(tables=tables,stage_id=request["stage_id"]).level["waves"]
        waves[0]["fragments"][0]["actions"][1:]=[]
        waves[0]["fragments"][1:]=[]
        waves[1:]=[]

        result=run_caster_stage(tables,request)
        self.assertEqual((result["stop"],result["through_frame"]),("stage_victory_projected",685))
        outcome=result["battle_outcome"]
        self.assertEqual((outcome["projected_stars"],outcome["finish_game_projection"]["frames"]),([3],[683,685]))
        self.assertEqual([e["frame"] for e in result["events"] if e["kind"]=="area_arts_damage"],[564,654])

    def test_explicitly_unmodded_and_idle_lin_uses_the_formal_stage_entry(self):
        examples=Path(__file__).resolve().parents[1]/"examples"
        for slot,sample,end,points in ((1,"s1-x",700,5),(2,"s2-y",1090,30),(3,"s3-x",1380,50)):
            with self.subTest(slot=slot):
                request=json.loads((examples/f"1-9-lin-{sample}.json").read_bytes())
                request.update(squad=[dict(operator=LIN,skill=slot,module=None)],actions=request["actions"][:1],end_frame=end)
                result=run_caster_stage(self.tables,request)
                self.assertEqual((result["stop"],result["through_frame"],result["sp"]),("horizon",end,points))
                self.assertFalse(any(e["kind"] in ("skill_button","area_arts_damage") for e in result["events"]))

    def test_s3_kill_refresh_waits_for_mark_attachment(self):
        from arkengine.opening_scene import load_opening_scene

        example=Path(__file__).resolve().parents[1]/"examples/1-9-lin-s3-x.json"
        request=json.loads(example.read_bytes())
        request["squad"][0]["skill"]=3
        request["actions"][1]["frame"]=1350
        request["clock"]["fragment_start_frame"]=950
        request["end_frame"]=1380
        tables=PinnedTables()
        level=load_opening_scene(tables=tables,stage_id=request["stage_id"]).level
        level["waves"][0]["fragments"][0]["actions"][1:]=[]
        level["waves"][0]["fragments"][1:]=[]
        level["waves"][1:]=[]

        result=run_caster_stage(tables,request)
        self.assertEqual((result["stop"],result["through_frame"]),("horizon",1380))
        damage,=(e for e in result["events"] if e["kind"]=="area_arts_damage")
        refresh,=(e for e in result["events"] if e.get("reason")=="kill_refresh")
        self.assertTrue(damage["hits"]["w0-f0-a0-n0"]["killed"])
        self.assertEqual((damage["frame"],refresh["frame"]),(1370,1378))

    def test_s3_continues_through_nonmovement_command_with_live_and_dead_receivers(self):
        from arkengine.opening_scene import load_opening_scene

        path=Path(__file__).resolve().parents[1]/"examples/1-9-lin-s3-x.json"
        request=json.loads(path.read_bytes())
        request.update(stage_id="sub_03-3-1",end_frame=1600)
        request["clock"]["fragment_start_frame"]=490
        request["actions"][0].update(row=2,col=3)
        request["actions"][1]["frame"]=1280
        for hp in (500000,1600):
            with self.subTest(hp=hp):
                tables=PinnedTables()
                database=tables.read("levels/enemydata/enemy_database.json")
                walker=next(row for row in database["enemies"] if row["Key"]=="enemy_1007_slime_3")
                walker["Value"][0]["enemyData"]["attributes"]["maxHp"]["m_value"]=hp
                level=load_opening_scene(tables=tables,stage_id=request["stage_id"]).level
                wave=level["waves"][0]
                part=wave["fragments"][0]
                level["waves"][:]=[dict(wave,fragments=[dict(part,actions=[dict(part["actions"][0],count=1)])])]
                steps=level["routes"][0]["checkpoints"]
                steps.extend([dict(steps[-1],position=dict(row=1,col=3)),
                              dict(steps[-1],type="ALERT",position=dict(row=0,col=0))])

                result=run_caster_stage(tables,request)
                self.assertEqual((result["stop"],result["through_frame"]),
                                 ("stage_victory_projected",1514 if hp==500000 else 1331))
                hits=[e for e in result["events"] if e["kind"]=="area_arts_damage"]
                self.assertEqual(hits[0]["frame"],1300)
                if hp==500000:
                    self.assertTrue(any(e["frame"]>1303 for e in hits))
                else:
                    self.assertEqual(len(hits),1)

    def test_s3_lethal_hit_clears_an_attached_refresh_in_buff_order(self):
        from arkengine.lin_incoming import HighlandCrossbows
        from arkengine.opening_scene import load_opening_scene

        class DurableCrossbow(PinnedTables):
            def read(self,relative):
                table=super().read(relative)
                if relative=="levels/enemydata/enemy_database.json":
                    table=deepcopy(table)
                    for row in table["enemies"]:
                        hp={"enemy_1003_ncbow":25000,"enemy_1007_slime_3":self.walker_hp}.get(row["Key"])
                        if hp:
                            row["Value"][0]["enemyData"]["attributes"]["maxHp"]["m_value"]=hp
                return table

        request=json.loads((Path(__file__).resolve().parents[1]/"examples/1-9-lin-s3-x.json").read_bytes())
        request.update(stage_id="sub_03-3-1",end_frame=1320,battle_random_seed=17)
        request["clock"]["fragment_start_frame"]=490
        request["actions"][0].update(row=2,col=3)
        request["actions"][1]["frame"]=1280
        crossbow="w0-f0-a1-n0"
        for shots,hp,expected,absorbed in (
            ({1301:[7000]},1600,[],[600]),
            ({1302:[7000]},1600,[(1302,"kill_refresh_on_defeat"),(1303,"damage")],[600]),
            ({1302:[800,7000]},1600,[(1302,"kill_refresh_on_defeat"),(1303,"damage")],[600,600]),
            ({1303:[800],1304:[7000]},1600,[(1303,"incoming_hit"),(1304,"damage")],[600,0]),
            ({1298:[800],1302:[7000]},5000,[(1298,"incoming_hit"),(1299,"damage"),(1299,"damage"),
                                           (1302,"kill_refresh_on_defeat"),(1303,"damage")],[600,0]),
        ):
            with self.subTest(shots=shots):
                tables=DurableCrossbow()
                tables.walker_hp=hp
                level=load_opening_scene(tables=tables,stage_id=request["stage_id"]).level
                level["enemyDbRefs"].append(dict(useDb=True,id="enemy_1003_ncbow",level=0,overwrittenData=None))
                wave=level["waves"][0]
                part=wave["fragments"][0]
                walker=dict(part["actions"][0],count=1)
                archer=dict(walker,key="enemy_1003_ncbow",preDelay=5.7)
                level["waves"][:]=[dict(wave,fragments=[dict(part,actions=[walker,archer])])]

                def incoming_hits(_incoming,frame,*args,**kwargs):
                    return ((crossbow,LIN,amount*ONE) for amount in shots.get(frame,()))

                with patch.object(HighlandCrossbows,"hits",incoming_hits):
                    result=run_caster_stage(tables,request)
                self.assertEqual((result["stop"],result["through_frame"]),("horizon",1320))
                rows=result["events"]
                self.assertEqual([e["absorbed_q32"]//ONE for e in rows if e["kind"]=="crossbow_hit"],absorbed)
                self.assertEqual([(e["frame"],e.get("reason","damage")) for e in rows
                                  if e["kind"].startswith("barrier_shatter")],expected)
                death,=(e for e in rows if e["kind"]=="operator_defeated")
                for e in rows:
                    if e["kind"]=="barrier_shatter_damage" and e["frame"]>death["frame"]:
                        self.assertEqual((e["target"],e["damage_q32"]),(crossbow,4866197943071))

        idle=dict(request,actions=request["actions"][:1])
        for slot in (1,2,3):
            with self.subTest(ordinary_barrier=slot):
                idle["squad"][0]["skill"]=slot
                shots={1302:[7000]}
                with patch.object(HighlandCrossbows,"hits",incoming_hits):
                    result=run_caster_stage(tables,idle)
                rows=result["events"]
                self.assertEqual((result["stop"],result["through_frame"]),("horizon",1320))
                self.assertEqual([(e["frame"],e["kind"]) for e in rows if e["frame"]==1302 and
                                  e["kind"] in ("barrier_shatter","operator_defeated")],
                                 [(1302,"barrier_shatter"),(1302,"operator_defeated")])
                self.assertTrue(any(e["kind"]=="barrier_shatter_damage" and e["frame"]==1303 for e in rows))

    def test_s3_x_poll_precedes_the_natural_mode_end_objects_callback(self):
        from arkengine.opening_scene import load_opening_scene

        path=Path(__file__).resolve().parents[1]/"examples/1-9-lin-s3-x.json"
        request=json.loads(path.read_bytes())
        request.update(stage_id="sub_03-3-1",end_frame=2280)
        request["clock"]["fragment_start_frame"]=490
        request["actions"][0].update(row=2,col=3)
        tables=PinnedTables()
        level=load_opening_scene(tables=tables,stage_id=request["stage_id"]).level
        wave=level["waves"][0]
        part=wave["fragments"][0]
        action=dict(deepcopy(part["actions"][0]),count=1)
        # Keep the battle active throughout both module polls.
        level["waves"][:]=[dict(wave,fragments=[dict(part,actions=[action,dict(action,preDelay=80)])])]
        for button,ended,cleared in ((1351,2261,2262),(1352,2262,2265)):
            with self.subTest(button=button):
                request["actions"][1]["frame"]=button
                result=run_caster_stage(tables,request)
                rows=[e for e in result["events"] if e["kind"]=="lin_defense_update" and e["frame"]>=ended]
                self.assertEqual([(e["frame"],e["reason"],e["resistance_q32"]//ONE) for e in rows],
                                 [(ended,"mode_end",50),(cleared,"module_poll",40)])

    def test_s3_late_shatter_reads_attack_on_each_side_of_the_owner_tick(self):
        from arkengine.lin_incoming import HighlandCrossbows
        from arkengine.opening_scene import load_opening_scene

        path=Path(__file__).resolve().parents[1]/"examples/1-9-lin-s3-x.json"
        request=json.loads(path.read_bytes())
        request.update(stage_id="sub_03-3-1",end_frame=2200,battle_random_seed=17)
        request["clock"]["fragment_start_frame"]=490
        request["actions"][0].update(frame=650,row=2,col=3)
        request["actions"][1]["frame"]=1280
        tables=PinnedTables()
        enemy="enemy_1003_ncbow"
        database=tables.read("levels/enemydata/enemy_database.json")
        archer=next(row for row in database["enemies"] if row["Key"]==enemy)
        archer["Value"][0]["enemyData"]["attributes"]["maxHp"]["m_value"]=500000
        level=load_opening_scene(tables=tables,stage_id=request["stage_id"]).level
        level["enemyDbRefs"].append(dict(useDb=True,id=enemy,level=0,overwrittenData=None))
        wave=level["waves"][0]
        part=wave["fragments"][0]
        action=dict(part["actions"][0],key=enemy,count=1)
        level["waves"][:]=[dict(wave,fragments=[dict(part,actions=[action,dict(action,preDelay=10)])])]
        steps=level["routes"][0]["checkpoints"]
        steps.extend([dict(steps[-1],position=dict(row=1,col=3)),
                      dict(steps[-1],type="WAIT_FOR_SECONDS",time=65,position=dict(row=0,col=0))])
        older,younger="w0-f0-a0-n0","w0-f0-a1-n0"

        def incoming_hits(_incoming,frame,*args,**kwargs):
            if frame==2189:
                yield older,LIN,800*ONE

        with patch.object(HighlandCrossbows,"hits",incoming_hits):
            result=run_caster_stage(tables,request)
        self.assertEqual((result["stop"],result["through_frame"]),("horizon",2200))
        self.assertEqual([result["spawns"][key]["frame"] for key in (older,younger)],[582,795])
        rows=[(e["kind"],e.get("target"),e.get("damage_q32")) for e in result["events"] if e["frame"]==2190 and
              e["kind"] in ("barrier_shatter_damage","skill_mode_ended")]
        self.assertEqual(rows,[("barrier_shatter_damage",older,14598593829215),("skill_mode_ended",None,None),
                               ("barrier_shatter_damage",younger,4866197943071)])

    def test_s3_y_uses_new_range_contacts_and_drops_a_dead_receiver_in_the_same_attack(self):
        from arkengine.opening_scene import load_opening_scene

        path=Path(__file__).resolve().parents[1]/"examples/1-9-lin-s3-x.json"
        request=json.loads(path.read_bytes())
        request.update(stage_id="sub_03-3-1",end_frame=1320)
        request["squad"][0]["module"]="Y"
        request["clock"]["fragment_start_frame"]=490
        request["actions"][0].update(row=2,col=3)
        request["actions"][1]["frame"]=1280
        tables=PinnedTables()
        level=load_opening_scene(tables=tables,stage_id=request["stage_id"]).level
        wave=level["waves"][0]
        part=wave["fragments"][0]
        action=dict(deepcopy(part["actions"][0]),count=1)
        level["waves"][:]=[dict(wave,fragments=[dict(part,actions=[action,dict(action,preDelay=5.7)])])]
        result=run_caster_stage(tables,request)
        self.assertEqual((result["stop"],result["through_frame"]),("horizon",1320))
        changes=[e for e in result["events"] if e["kind"]=="lin_aura_update" and e["frame"]>=1289]
        self.assertEqual([(e["frame"],e["stacks"]) for e in changes],[(1289,0),(1290,2),(1300,1),(1300,0)])
        hit,=(e for e in result["events"] if e["kind"]=="area_arts_damage")
        self.assertEqual((hit["frame"],[v["aura_stacks"] for v in hit["hits"].values()]),(1300,[2,1]))

    def test_s3_y_removes_the_outer_range_contact_on_natural_exit(self):
        from arkengine.opening_scene import load_opening_scene

        path=Path(__file__).resolve().parents[1]/"examples/1-9-lin-s3-x.json"
        request=json.loads(path.read_bytes())
        request.update(stage_id="sub_03-3-1",end_frame=2220)
        request["squad"][0]["module"]="Y"
        request["clock"]["fragment_start_frame"]=490
        request["actions"][0].update(row=2,col=3)
        request["actions"][1]["frame"]=1280
        tables=PinnedTables()
        database=tables.read("levels/enemydata/enemy_database.json")
        walker=next(row for row in database["enemies"] if row["Key"]=="enemy_1007_slime_3")
        walker["Value"][0]["enemyData"]["attributes"]["maxHp"]["m_value"]=500000
        level=load_opening_scene(tables=tables,stage_id=request["stage_id"]).level
        wave=level["waves"][0]
        part=wave["fragments"][0]
        level["waves"][:]=[dict(wave,fragments=[dict(part,actions=[dict(part["actions"][0],count=1)])])]
        steps=level["routes"][0]["checkpoints"]
        self.assertEqual(steps[-1]["position"],dict(row=1,col=5))
        steps.append(dict(steps[-1],type="WAIT_FOR_SECONDS",time=65,position=dict(row=0,col=0)))

        result=run_caster_stage(tables,request)
        self.assertEqual((result["stop"],result["through_frame"]),("horizon",2220))
        enemy="w0-f0-a0-n0"
        self.assertGreater(result["enemy_hp_q32"][enemy],0)
        rows=[e for e in result["events"] if e["kind"]=="lin_aura_update" and e["frame"]>=1289]
        self.assertEqual([(e["frame"],e["phase"],e["members"]) for e in rows],
                         [(1290,"COROUTINES",[enemy]),(2190,"OBJECTS",[])])

    def test_s3_keeps_the_kill_mark_range_after_stop_and_hits_later_objects_on_the_refresh_frame(self):
        from arkengine.opening_scene import load_opening_scene

        path=Path(__file__).resolve().parents[1]/"examples/1-9-lin-s3-x.json"
        request=json.loads(path.read_bytes())
        request["end_frame"]=1384
        request["actions"].append(dict(request["actions"][-1],frame=1371))
        tables=PinnedTables()
        waves=load_opening_scene(tables=tables,stage_id=request["stage_id"]).level["waves"]
        actions=waves[0]["fragments"][0]["actions"]
        actions[1:]=[dict(deepcopy(actions[0]),preDelay=5.7)]
        waves[0]["fragments"][1:]=[]
        waves[1:]=[]

        result=run_caster_stage(tables,request)
        self.assertEqual((result["stop"],result["through_frame"]),("horizon",1384))
        direct,=(e for e in result["events"] if e["kind"]=="area_arts_damage")
        self.assertEqual((direct["frame"],list(direct["hits"])),(1370,["w0-f0-a0-n0"]))
        refresh,=(e for e in result["events"] if e["kind"]=="barrier_shatter")
        hit,=(e for e in result["events"] if e["kind"]=="barrier_shatter_damage")
        self.assertEqual((refresh["frame"],refresh["targets"]),(1378,["w0-f0-a1-n0"]))
        self.assertEqual((hit["frame"],hit["target"],hit["damage_q32"]),(1378,"w0-f0-a1-n0",4866197943071))

    def test_s2_ally_barrier_and_area_spell(self):
        result=self.run_sample("s2-y")
        shield=next(r for r in result["events"] if r["kind"]=="barrier_holders_snapshot")
        self.assertEqual((shield["holders"],shield["threshold"],shield["recovery_seconds"]),
                         (["char_4080_lin","char_426_billro"],200,6))
        self.assertEqual((result["through_frame"],result["defeated"]),(1090,["w0-f0-a2-n0"]))
        first,=(e for e in result["events"] if e["kind"]=="area_arts_damage")
        self.assertEqual((first["frame"],first["hits"]["w0-f0-a1-n1"]["hp_after_q32"]),(1088,2415661516278))

    def test_s2_continues_when_the_thrower_joins_after_the_first_attack(self):
        path=Path(__file__).resolve().parents[1]/"examples/1-9-lin-s2-y.json"
        request=json.loads(path.read_bytes())
        result=run_caster_stage(self.tables,dict(request,end_frame=1120))
        self.assertEqual((result["stop"],result["through_frame"]),("horizon",1120))
        self.assertEqual((result["spawns"]["w0-f0-a3-n0"]["frame"],result["spawns"]["w0-f0-a3-n0"]["enemy"]),
                         (1091,"enemy_1028_mocock"))
        attacks=[e["frame"] for e in result["events"] if e["kind"]=="area_arts_damage"]
        self.assertEqual(attacks[0],1088)
        self.assertTrue(any(f>1091 for f in attacks))

    def test_s1_y_counts_physics_callbacks_after_the_existing_attack_and_releases_finished_receivers(self):
        from arkengine.opening_scene import load_opening_scene

        path=Path(__file__).resolve().parents[1]/"examples/1-9-lin-s1-x.json"
        request=json.loads(path.read_bytes())
        request["squad"][0]["module"]="Y"
        request["end_frame"]=625
        tables=PinnedTables()
        waves=load_opening_scene(tables=tables,stage_id=request["stage_id"]).level["waves"]
        actions=waves[0]["fragments"][0]["actions"]
        actions[1:]=[dict(deepcopy(actions[0]),preDelay=5.7)]
        waves[0]["fragments"][1:]=[]
        waves[1:]=[]
        first,second="w0-f0-a0-n0","w0-f0-a1-n0"
        for button,damage_frame,counts in ((562,586,{first:1}),(563,587,{first:2}),(580,604,{first:2,second:1})):
            with self.subTest(button=button):
                request["actions"][-1]["frame"]=button
                result=run_caster_stage(tables,request)
                self.assertEqual((result["stop"],result["through_frame"]),("horizon",625))
                events=result["events"]
                hit,=(e for e in events if e["kind"]=="area_arts_damage")
                self.assertEqual(hit["frame"],damage_frame)
                self.assertEqual({k:v["aura_stacks"] for k,v in hit["hits"].items()},counts)
                cleared,=(e for e in events if e["kind"]=="lin_aura_update" and e["reason"]=="mode_switch")
                self.assertEqual((cleared["frame"],cleared["phase"],cleared["stacks"]),
                                 (button+10,"UNITY_FIXED_RESUME",0))
                rebuilt=next(e for e in events if e["kind"]=="lin_aura_update" and e["frame"]>cleared["frame"])
                self.assertEqual((rebuilt["frame"],rebuilt["phase"]),(button+11,"COROUTINES"))
                entered=next(e for e in events if e["kind"]=="lin_aura_update" and e["frame"]==586
                             and e["reason"]=="physics_callbacks")
                self.assertIn(second,entered["members"])
                self.assertEqual(events.index(entered)<events.index(hit),damage_frame>586)

    def test_s2_continues_past_first_hit_and_recasts_after_natural_end(self):
        from arkengine.opening_scene import load_opening_scene

        path=Path(__file__).resolve().parents[1]/"examples/1-9-lin-s2-y.json"
        request=json.loads(path.read_bytes())
        request["end_frame"]=3160
        request["squad"][0]["module"]="X"
        request["actions"] += [dict(request["actions"][-1],frame=f) for f in (1801,2800,2900)]
        tables=PinnedTables()
        waves=load_opening_scene(tables=tables,stage_id=request["stage_id"]).level["waves"]
        actions=waves[0]["fragments"][0]["actions"]
        actions[3:]=[dict(deepcopy(actions[2]),preDelay=93.0)]
        waves[0]["fragments"][1:]=[]
        waves[1:]=[]
        for row in tables.read("levels/enemydata/enemy_database.json")["enemies"]:
            if row["Key"] in ("enemy_1002_nsabr","enemy_1000_gopro"):
                for level in row["Value"]:
                    level["enemyData"]["attributes"]["maxHp"]["m_value"]=30000

        result=run_caster_stage(tables,request)
        self.assertEqual((result["stop"],result["through_frame"]),("horizon",3160))
        events=result["events"]
        hits=[e for e in events if e["kind"]=="area_arts_damage"]
        self.assertEqual([r["frame"] for r in hits[:3]],[1088,1115,1142])
        self.assertGreater(hits[0]["hits"]["w0-f0-a2-n0"]["hp_after_q32"],hits[1]["hits"]["w0-f0-a2-n0"]["hp_after_q32"])
        self.assertEqual([(e["frame"],e["sp"],e["outcome"]) for e in events if e["kind"]=="skill_button"],
                         [(1050,30,"cast_and_active_buff_spell"),(1801,0,"skill_busy"),
                          (2800,30,"cast_and_active_buff_spell"),(2900,0,"skill_busy")])
        self.assertEqual([e["frame"] for e in events if e["kind"]=="shared_barriers_detached"],[1812])
        self.assertEqual([e["frame"] for e in events if e["kind"]=="barrier_holders_snapshot"],[1063,2813])
        second=next(e for e in hits if e["frame"]>2800)
        self.assertEqual((second["frame"],list(second["hits"])),(2973,["w0-f0-a3-n0"]))

    def test_s2_distinct_holders_and_real_skill_exit(self):
        request=json.loads((Path(__file__).resolve().parents[1]/"examples/1-9-lin-s2-y.json").read_bytes())
        request["clock"]["fragment_start_frame"]=4000
        request["end_frame"]=3500
        request["actions"][1]["frame"]=1200
        request["actions"][2]["frame"]=2650
        request["squad"].append(dict(operator="蜜蜡",skill=1,module="X"))
        request["actions"].insert(2,dict(operator_id="char_344_beewax",frame=2550,row=2,col=5,direction="RIGHT"))
        result=run_caster_stage(self.tables,request)
        attached,detached=[e for e in result["events"] if "barrier" in e["kind"]]
        self.assertEqual((attached["frame"],attached["holders"]),(2663,[LIN,"char_426_billro","char_344_beewax"]))
        self.assertEqual((detached["frame"],detached["removed"]),(3412,["char_426_billro","char_344_beewax"]))
        self.assertEqual(result["holder_recovery_frame"],{LIN:None})

    def test_s2_ally_deployed_during_skill_gets_shield_and_loses_it_on_withdrawal(self):
        path=Path(__file__).resolve().parents[1]/"examples/1-9-lin-s2-y.json"
        request=json.loads(path.read_bytes())
        request.update(stage_id="sub_03-3-1",end_frame=1850)
        request["clock"]["fragment_start_frame"]=4500
        request["actions"][0].update(row=2,col=3)
        request["actions"][1].update(frame=1390,row=3,col=3)
        holder=request["actions"][1]["operator_id"]
        request["actions"].append(dict(kind="withdraw",operator_id=holder,frame=1440,phase="after_tick"))
        result=run_caster_stage(self.tables,request)
        self.assertEqual((result["stop"],result["through_frame"]),("horizon",1850))
        first,entry,leave,ended=(e for e in result["events"] if e["kind"] in
            ("barrier_holders_snapshot","barrier_holder_enter","ally_withdraw","shared_barriers_detached"))
        self.assertEqual((first["frame"],first["holders"]),(1063,[LIN]))
        self.assertEqual((entry["frame"],entry["holders"]),(1390,[holder]))
        self.assertEqual((leave["frame"],leave["holder"],leave["barrier_removed"]),(1440,holder,True))
        self.assertEqual((ended["frame"],ended["removed"]),(1812,[]))

    def test_s2_same_frame_holder_breaks_apply_both_buffs_in_receiver_order(self):
        from arkengine.lin_incoming import HighlandCrossbows
        from arkengine.opening_scene import load_opening_scene

        path=Path(__file__).resolve().parents[1]/"examples/1-9-lin-s2-y.json"
        request=json.loads(path.read_bytes())
        request.update(stage_id="sub_03-3-1",end_frame=1445,battle_random_seed=17)
        request["clock"]["fragment_start_frame"]=490
        request["actions"][0].update(row=2,col=3)
        request["actions"][1].update(frame=1250,row=3,col=3)
        holder=request["actions"][1]["operator_id"]
        tables=PinnedTables()
        database=tables.read("levels/enemydata/enemy_database.json")
        enemy="enemy_1003_ncbow"
        archer=next(row for row in database["enemies"] if row["Key"]==enemy)
        archer["Value"][0]["enemyData"]["attributes"]["maxHp"]["m_value"]=50000
        level=load_opening_scene(tables=tables,stage_id=request["stage_id"]).level
        level["enemyDbRefs"].append(dict(useDb=True,id=enemy,level=0,overwrittenData=None))
        wave=level["waves"][0]
        part=wave["fragments"][0]
        action=dict(part["actions"][0],key=enemy,count=2,interval=0,preDelay=5.7)
        level["waves"][:]=[dict(wave,fragments=[dict(part,actions=[action])])]
        first,second="w0-f0-a0-n0","w0-f0-a0-n1"

        def incoming_hits(_incoming,frame,*args,**kwargs):
            if frame==1260:
                yield first,holder,400*ONE
                yield second,LIN,400*ONE

        with patch.object(HighlandCrossbows,"hits",incoming_hits):
            result=run_caster_stage(tables,request)
        self.assertEqual((result["stop"],result["through_frame"]),("horizon",1445))
        shatters=[e for e in result["events"] if e["kind"]=="barrier_shatter"]
        self.assertEqual([(e["frame"],e["holder"],e["targets"]) for e in shatters],
                         [(1260,holder,[first,second]),(1260,LIN,[first,second])])
        damage=[e for e in result["events"] if e["kind"]=="barrier_shatter_damage"]
        self.assertEqual([(e["frame"],e["target"],e["damage_q32"]) for e in damage],
                         [(1261,key,5605241649278) for key in (first,first,second,second)])
        restored=[(e["frame"],e["holder"]) for e in result["events"] if e["kind"]=="barrier_restored"]
        self.assertEqual(restored,[(1440,LIN),(1440,holder)])

    def test_s2_carnelian_s2_shares_defenses_hits_and_withdrawal_with_lin(self):
        from arkengine.opening_scene import load_opening_scene
        from arkengine.phalanx_skills import CARN

        path=Path(__file__).resolve().parents[1]/"examples/1-9-lin-s2-y.json"
        request=json.loads(path.read_bytes())
        request.update(stage_id="sub_03-3-1",end_frame=1900,battle_random_seed=17)
        request["clock"]["fragment_start_frame"]=750
        request["squad"][1]["skill"]=2
        request["actions"][0].update(frame=1150,row=2,col=3,direction="RIGHT")
        request["actions"][1].update(frame=365,row=3,col=3)
        request["actions"][2]["frame"]=1570
        request["actions"].sort(key=lambda a:a["frame"])
        identity="w0-f0-a0-n0"

        def archer_wave(hp):
            tables=PinnedTables()
            enemy="enemy_1003_ncbow"
            database=tables.read("levels/enemydata/enemy_database.json")
            archer=next(row for row in database["enemies"] if row["Key"]==enemy)
            stats=archer["Value"][0]["enemyData"]["attributes"]
            stats["maxHp"]["m_value"]=hp
            stats["atk"]["m_value"]=950
            level=load_opening_scene(tables=tables,stage_id=request["stage_id"]).level
            level["enemyDbRefs"].append(dict(useDb=True,id=enemy,level=0,overwrittenData=None))
            wave=level["waves"][0]
            part=wave["fragments"][0]
            action=dict(part["actions"][0],key=enemy,count=1)
            level["waves"][:]=[dict(wave,fragments=[dict(part,actions=[action])])]
            return tables

        def activate(frame):
            return [*request["actions"],dict(kind="skill",operator_id=CARN,frame=frame,phase="after_tick")]

        tables=archer_wave(50000)
        early=dict(request,clock=dict(request["clock"],fragment_start_frame=490),end_frame=1600,
                   actions=[request["actions"][0],dict(request["actions"][1],frame=1600)])
        before_lin=run_caster_stage(tables,early)
        first_hit=next(e for e in before_lin["events"] if e["kind"]=="crossbow_hit")
        self.assertEqual((first_hit["frame"],first_hit["holder"]),(1091,CARN))
        idle=run_caster_stage(tables,request)
        active=run_caster_stage(tables,dict(request,actions=activate(1597)))
        for result,broken,loss in ((idle,False,0),(active,True,234*ONE)):
            self.assertEqual((result["stop"],result["through_frame"]),("horizon",1900))
            holders,=(e for e in result["events"] if e["kind"]=="barrier_holders_snapshot")
            self.assertEqual((holders["frame"],holders["holders"]),(1583,[LIN,CARN]))
            hit,=(e for e in result["events"] if e["kind"]=="crossbow_hit" and e["frame"]==1855)
            self.assertEqual((hit["holder"],hit["breaks"],hit["hp_loss_q32"]),(CARN,broken,loss))
            self.assertAlmostEqual(hit["defense_q32"]/ONE,516 if broken else 812.7,places=4)
        cast,=(e for e in active["events"] if e["kind"]=="ally_skill_cast")
        self.assertEqual((cast["frame"],cast["charged"]),(1597,True))
        counters=[e for e in active["events"] if e["kind"]=="barrier_shatter_damage"]
        self.assertEqual([(e["frame"],e["target"]) for e in counters],[(1856,identity)])
        self.assertTrue(any(e["frame"]==1840 and e["kind"]=="root_motion" for e in active["events"]))

        withdraw=dict(kind="withdraw",operator_id=CARN,frame=1854,phase="after_tick")
        left=run_caster_stage(tables,dict(request,actions=[*activate(1597),withdraw]))
        released,=(e for e in left["events"] if e["kind"]=="crossbow_release" and e.get("impact_frame")==1855)
        removed,=(e for e in left["events"] if e["kind"]=="ally_withdraw")
        self.assertEqual((released["frame"],removed["frame"],removed["barrier_removed"]),(1849,1854,True))
        self.assertFalse(any(e["kind"]=="crossbow_hit" and e["frame"]==1855 for e in left["events"]))
        self.assertFalse(left["carnelian_s2"]["present"])

        tables=archer_wave(7200)
        for press,kill in ((1597,1839),(1590,1841)):
            result=run_caster_stage(tables,dict(request,actions=activate(press)))
            packets=[(e["frame"],e["kind"],e["hits"][identity]["hp_after_q32"]) for e in result["events"]
                     if e["frame"]>=1839 and identity in e.get("hits",{})]
            self.assertEqual([(f,kind) for f,kind,_ in packets],[(1839,"area_arts_damage"),(kill,"ally_area_arts_damage")])
            self.assertGreater(packets[0][2],0)
            self.assertEqual((packets[1][2],result["scheduler_release_frames"][identity]),(0,kill))

    def test_crossbow_hits_drive_barrier_and_skill_point_callbacks(self):
        class CrossbowTables(PinnedTables):
            def read(self,relative):
                table=super().read(relative)
                if relative=="levels/enemydata/enemy_database.json":
                    table=deepcopy(table)
                    enemy=next(row for row in table["enemies"] if row["Key"]=="enemy_1003_ncbow")
                    data=enemy["Value"][0]["enemyData"]
                    data["attributes"]["atk"]["m_value"]=self.archer_attack
                    data["attributes"]["maxHp"]["m_value"]=18000
                if relative=="levels/obt/main/level_main_01-09.json":
                    table=deepcopy(table)
                    table["enemyDbRefs"].append(dict(useDb=True,id="enemy_1003_ncbow",level=0,overwrittenData=None))
                    actions=table["waves"][0]["fragments"][0]["actions"]
                    actions[0]["key"]="enemy_1003_ncbow"
                    for action in actions[1:]:
                        action["preDelay"]+=100
                return table

        tables=CrossbowTables()
        examples=Path(__file__).resolve().parents[1]/"examples"
        req=json.loads((examples/"1-9-lin-s1-x.json").read_bytes())
        req.update(end_frame=690,battle_random_seed=17)
        tables.archer_attack=960
        result=run_caster_stage(tables,req)
        self.assertEqual((result["stop"],result["through_frame"]),("horizon",690))
        events=result["events"]
        self.assertEqual([(e["frame"],e["breaks"]) for e in events if e["kind"]=="crossbow_hit"],
                         [(470,False),(542,False),(614,True),(686,False)])
        first_roll=next(e for e in events if e["kind"]=="lin_hit_sp")
        self.assertEqual((first_roll["frame"],first_roll["sp_before"],first_roll["sp_after"]),(470,3,5))
        self.assertEqual([(e["frame"],e["kind"]) for e in events if e["kind"].startswith("barrier_shatter")],
                         [(614,"barrier_shatter"),(615,"barrier_shatter_damage")])

        for button,expected_res,expected_loss in ((531,25,90),(532,40,0)):
            with self.subTest(s1_toggle_button=button):
                req["actions"][1]["frame"]=button
                result=run_caster_stage(tables,dict(req,end_frame=545))
                hit,=(e for e in result["events"] if e["kind"]=="crossbow_hit" and e["frame"]==542)
                self.assertEqual((hit["resistance_q32"],hit["hp_loss_q32"]),(expected_res*ONE,expected_loss*ONE))
                update,=(e for e in result["events"] if e.get("reason")=="module_poll")
                self.assertEqual((update["frame"],update["defense_q32"],update["resistance_q32"]),
                                 (542 if button==531 else 545,670*ONE,25*ONE))

        req=json.loads((examples/"1-9-lin-s3-x.json").read_bytes())
        req["battle_random_seed"]=17
        tables.archer_attack=1600
        req.update(end_frame=1450)
        req["squad"][0]["skill"]=3
        req["actions"][1]["frame"]=1350
        req["clock"]["fragment_start_frame"]=950
        result=run_caster_stage(tables,req)
        hit,=(e for e in result["events"] if e["kind"]=="crossbow_hit")
        self.assertEqual((result["stop"],hit["frame"],hit["absorbed_q32"],hit["hp_loss_q32"]),
                         ("horizon",1420,600*ONE,330*ONE))
        self.assertEqual([(1420,"barrier_shatter"),(1421,"barrier_shatter_damage")],
                         [(e["frame"],e["kind"]) for e in result["events"] if e["kind"].startswith("barrier_shatter")])

        for stop,absorbed,late_hits in ((1419,200,[]),(1420,600,[1421])):
            with self.subTest(stop=stop):
                actions=[*req["actions"],dict(kind="skill",operator_id=LIN,frame=stop,phase="after_tick")]
                result=run_caster_stage(tables,dict(req,actions=actions))
                self.assertEqual((result["stop"],result["through_frame"]),("horizon",1450))
                hit,=(e for e in result["events"] if e["kind"]=="crossbow_hit")
                self.assertEqual((hit["frame"],hit["absorbed_q32"]),(1420,absorbed*ONE))
                stopped,=(e for e in result["events"] if e.get("outcome")=="stopped")
                self.assertEqual(stopped["frame"],stop)
                self.assertEqual([e["frame"] for e in result["events"] if e["kind"]=="barrier_shatter_damage"],late_hits)

        tables.archer_attack=7000
        req=json.loads((examples/"1-9-lin-s1-x.json").read_bytes())
        req.update(end_frame=1000,battle_random_seed=17)
        for slot in (1,2,3):
            with self.subTest(defeated_owner_slot=slot):
                req["squad"][0]["skill"]=slot
                result=run_caster_stage(tables,req)
                self.assertEqual((result["stop"],result["through_frame"]),("horizon",1000))
                visible=[(e["frame"],e["kind"]) for e in result["events"]
                         if e["kind"] in ("operator_defeated","enemy_escaped")]
                self.assertEqual(visible,[(470,"operator_defeated"),(925,"enemy_escaped")])
                button,=(e for e in result["events"] if e["kind"]=="skill_button")
                self.assertEqual(button["outcome"],"operator_defeated")

    def test_s2_breaks_at_each_holder_stuns_before_late_damage_and_restores_independently(self):
        event=dict(kind="share_barrier",frame=100,end_frame=350,rows=9,cols=9,
            allies={LIN:dict(row=4,col=4,hp=2000),"left":dict(row=4,col=2,hp=2000),
                   "right":dict(row=4,col=6,hp=2000),"outsider":dict(row=2,col=2,hp=2000)},
            enemies={"left_only":dict(row=4,col=0,radius=.1,hp=4000,resistance=50),
                     "right_only":dict(row=4,col=8,radius=.1,hp=4000,resistance=50,stun_immune=True)},
            observations=[dict(frame=108,kind="incoming_hit",holder="left",damage_after_defense=200),
                dict(frame=110,kind="incoming_hit",holder="left",damage_after_defense=350,hit_id="L"),
                dict(frame=110,kind="late_enable",hit_id="L",source_attack=1000,aura_count=0),
                dict(frame=140,kind="incoming_hit",holder="right",damage_after_defense=350,hit_id="R"),
                dict(frame=141,kind="late_enable",hit_id="R",source_attack=1200,aura_count=0),
                dict(frame=150,kind="move_ally",holder="left",row=0,col=1),
                dict(frame=151,kind="incoming_hit",holder="left",damage_after_defense=150),
                dict(frame=290,kind="incoming_hit",holder="left",damage_after_defense=200),
                dict(frame=310,kind="mode_exit"),
                dict(frame=311,kind="incoming_hit",holder="left",damage_after_defense=200),
                dict(frame=312,kind="incoming_hit",holder=LIN,damage_after_defense=200)])
        request=dict(loadout=dict(operator=LIN,skill=2,module="uniequip_003_lin"),events=[event])
        result=run_caster(self.tables,request)["events"][0]["result"]
        self.assertEqual(result["holder_recovery_frame"],{LIN:None})
        self.assertEqual(result["pending_late_enable"],{})
        self.assertEqual(result["ally_hp_q32"],{LIN:2000*ONE,"left":1500*ONE,"right":1850*ONE,"outsider":2000*ONE})
        logs=result["events"]
        blasts=[e for e in logs if e["kind"]=="barrier_shatter"]
        self.assertEqual([(e["holder"],e["targets"],list(e["stun_until"])) for e in blasts],
                         [("left",["left_only"],["left_only"]),("right",["right_only"],[])])
        self.assertEqual([(e["frame"],e["holder"]) for e in logs if e["kind"]=="barrier_restored"],[(290,"left")])
        self.assertAlmostEqual(result["enemy_hp_q32"]["left_only"]/ONE,3400,places=3)
        self.assertAlmostEqual(result["enemy_hp_q32"]["right_only"]/ONE,3280,places=3)
