import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.axis_document import (
    Choice, DUSK, MORPH, NECRAS, SUMMONS, action_at, coord, frame_time, load_document,
    next_dp_time, write_json,
)
from tools.axis_library import import_stage, library_files
from tools.axis_roster import Roster, external_defaults, roster_catalog

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT/name).read_bytes())


class ExternalFrameTests(unittest.TestCase):
    def setUp(self):
        self.data = read("tools/panel_assets/example.json")

    def test_frame_time_rounds_to_milliseconds_and_rolls_over_minutes(self):
        expected = {0: "00:00.000", 1: "00:00.033", 29: "00:00.967", 30: "00:01.000",
                    39: "00:01.300", 40: "00:01.333", 1799: "00:59.967", 1800: "01:00.000"}
        for frame, clock in expected.items():
            with self.subTest(frame=frame):
                self.assertEqual(frame_time(frame), clock)

    def test_next_dp_counts_to_credit_and_handles_unavailable_clocks(self):
        for period, interval in ((30, "1.000"), (40, "1.333"), (60, "2.000"), (37, "1.233")):
            with self.subTest(period=period):
                board = load_document(dict(self.data, actions=[], frames=[], dp_interval_frames=period))
                self.assertEqual(next_dp_time(board.view(0).bar), f"距下费 {interval} 秒")
                self.assertEqual(next_dp_time(board.view(period-1).bar), "距下费 0.033 秒")
                after = board.view(period).bar
                self.assertEqual(after["dp"], self.data["initial_dp"] + 1)
                self.assertEqual(next_dp_time(after), f"距下费 {interval} 秒")
                self.assertEqual(next_dp_time(after, terminal=True), "已结算")
        full = load_document(dict(self.data, initial_dp=99, actions=[], frames=[]))
        self.assertEqual(next_dp_time(full.view(50).bar), "回费暂停")
        self.assertEqual(next_dp_time({"dp": 20}), "下费时间未定")

    def test_coordinates_bans_and_dp_follow_the_selected_frame(self):
        board = load_document(self.data)
        self.assertEqual(coord(0,0),"A1")
        self.assertEqual(coord(26,3),"AA4")
        self.assertEqual(board.grid[3,7].label,"蓝门")
        self.assertTrue(board.grid[0,2].banned)
        self.assertFalse(any(c.kind=="deploy" for c in board.view(0,(0,2)).choices))
        self.assertTrue(any(c.kind=="deploy" and c.uid==MORPH for c in board.view(0,(2,3)).choices))
        self.assertEqual(board.view(60,(2,3)).bar["dp"],4)
        self.assertEqual(board.view(69,(2,3)).bar["frame_in_cycle"],9)
        self.assertIn("skill",[c.kind for c in board.view(60,(2,3)).choices if c.uid==MORPH])

    def test_summon_owner_and_tile_even_with_collocated_or_missing_units(self):
        self.data["frames"] += [{"frame":50,"spawn":[{"unit":DUSK,"row":4,"col":2},
                                                       {"id":"d","unit":"freeling","row":1,"col":2}]}]
        self.data["actions"] += [
            dict(frame=60,operator_id=DUSK,kind="servant_withdraw",row=1,col=2,if_present=True),
            dict(frame=61,operator_id=DUSK,kind="servant_withdraw",row=1,col=2,if_present=True),
            dict(frame=95,operator_id=NECRAS,kind="servant_withdraw",row=3,col=6,if_present=True)]
        board=load_document(self.data)
        v=board.view(59,(1,2))
        self.assertEqual({c.name for c in v.choices if c.kind=="servant_withdraw"},{"卡尔顿","小自在"})
        self.assertFalse(any(c.kind=="servant_withdraw" for c in board.view(0,(1,2)).choices))
        self.assertEqual({c.name for c in board.view(85,(1,2)).choices if c.kind=="servant_withdraw"},
                         set(SUMMONS.values()))
        self.assertTrue(all(c.kind=="servant_withdraw" for c in v.choices if c.name in SUMMONS.values()))
        self.assertEqual([p.name for p in board.view(61).pieces if p.cell==(1,2)],["卡尔顿"])
        v=board.view(95)
        self.assertEqual([v.receipts[i] for i in (1,2,3,4,5)],
                         ["跳过 · 该格无目标","已执行","已执行","跳过 · 该格无目标","已执行"])

    def test_same_frame_causal_order_and_moving_a_selected_row(self):
        self.data["actions"]=[dict(frame=5,kind="deploy",operator_id=MORPH,row=2,col=3,direction="UP"),
                              dict(frame=5,kind="withdraw",operator_id=MORPH,row=2,col=3)]
        board=load_document(self.data)
        self.assertEqual(board.view(5,(2,3),before=0).bar["dp"],20)
        self.assertEqual(board.view(5,(2,3),before=1).bar["dp"],2)
        self.assertEqual(board.view(5,(2,3)).bar["dp"],11)
        # Moving the deploy to F20 must release the card that the old F5 input used.
        self.assertIn("deploy",[c.kind for c in board.view(20,(2,3),before=0).choices if c.uid==MORPH])

    def test_cap_clock_and_validation(self):
        self.data.update(initial_dp=99,actions=[dict(frame=100,kind="deploy",operator_id=MORPH,row=2,col=3,direction="UP")])
        v=load_document(self.data).view(105)
        self.assertEqual((v.bar["dp"],v.bar["frame_in_cycle"]),(81,5))
        self.data["map"]["banned"].append([8,3])
        with self.assertRaises(ValueError):load_document(self.data)

    def test_native_clock_in_training_map_and_recorded_phase(self):
        d=dict(self.data, actions=[], frames=[])
        board=load_document(d)
        self.assertEqual([(board.view(f).bar["dp"],board.view(f).bar["ruler_display"]) for f in (300,329,330,331)],
                         [(30,"0/30"),(30,"29/30"),(30,"30/30"),(31,"0/29")])
        self.assertEqual(next_dp_time(board.view(330).bar),"距下费 0.033 秒")
        observed=load_document(dict(d,frames=[{"frame":330,"dp_phase":30}]))
        self.assertEqual(observed.view(331).bar,board.view(331).bar)
        fixed=load_document(dict(d,clock={"cost_model":"uniform_frames"}))
        self.assertEqual(fixed.view(330).bar["dp"],31)

    def test_native_contract_cost_clocks_match_external_at_every_credit(self):
        for rune,eleventh in ((None,331),("global_costrecovery_1",440),("global_costrecovery_2",661)):
            with self.subTest(rune=rune):
                tags=["char_respawntime_p2",rune] if rune else []
                rules=dict(stage_id="crisis_v2_04-01",crisis_rune_ids=tags,actions=[])
                formal=load_document(dict(rules,squad=[dict(operator="莫菲丝",skill=3)]))
                training=load_document(dict(self.data,**rules,initial_dp=10,frames=[],end_frame=1200))
                formal.view(0)
                credits=[formal._last.clock.credit_frame(i) for i in range(1,17)]
                self.assertEqual(credits[10],eleventh)
                for f in sorted({t-delta for t in credits for delta in (0,1)}):
                    self.assertEqual(training.view(f).bar,formal.view(f).bar)

    def test_conditional_menu_tracks_operator_instances_and_departures(self):
        self.data.update(actions=[],frames=[
            {"frame":2,"spawn":[{"unit":MORPH,"id":"first","row":2,"col":3}]},
            {"frame":7,"remove":["first"]}])
        board=load_document(self.data)
        for frame,expected in ((1,[]),(2,["卡尔顿"]),(6,["卡尔顿"]),(7,[])):
            choices=board.view(frame,(1,2)).choices
            self.assertEqual([c.name for c in choices if c.kind=="servant_withdraw"],expected)

    def test_other_recovery_contracts_follow_their_native_board(self):
        q=read("tools/fixtures/recal/seed-replay.json")
        for tag,eleventh in (("global_costrecovery_2",661),("global_costrecovery_3",1321)):
            with self.subTest(tag=tag):
                tags=[*q["recal_rune_ids"],tag]
                formal=load_document(dict(q,actions=[],recal_rune_ids=tags,end_frame=eleventh))
                initial=formal.view(0).bar["dp"]
                training=load_document(dict(self.data,stage_id=q["stage_id"],recal_rune_ids=tags,initial_dp=initial,
                                            frames=[],actions=[],end_frame=eleventh))
                credits=[formal._last.clock.credit_frame(i) for i in range(1,12)]
                self.assertEqual(credits[-1],eleventh)
                for f in sorted({t-delta for t in credits for delta in (0,1)}):
                    self.assertEqual(training.view(f).bar,formal.view(f).bar)

    def test_native_clock_keeps_fractional_remainder_when_full(self):
        action=dict(frame=500,kind="deploy",operator_id=MORPH,row=2,col=3,direction="LEFT")
        d=dict(self.data,initial_dp=89,end_frame=550,frames=[],actions=[action])
        board=load_document(d)
        self.assertTrue(board.view(499).bar["stopped_at_cap"])
        self.assertEqual(board.view(500).bar["ruler_display"],"0/30")
        self.assertEqual(board.view(530).bar["ruler_display"],"30/30")
        self.assertEqual(board.view(531).bar["dp"],82)

    def test_json_roundtrip_preserves_options_and_uses_portable_native_actions(self):
        d=read("examples/1-9-morphs-s3.json")
        d["map_random_seed"]=29
        action_at(d,None,1000,(4,6),Choice(MORPH,"卡尔顿","servant_withdraw"),"UP")
        action_at(d,0,400,(2,6),Choice(MORPH,"莫菲丝","deploy"),"RIGHT")
        action_at(d,None,1100,(2,6),Choice(MORPH,"莫菲丝","withdraw"),"LEFT")
        self.assertEqual([a["frame"] for a in d["actions"]],[400,990,1000,1100,3500])
        self.assertNotIn("kind",d["actions"][0])
        self.assertNotIn("row",d["actions"][3])
        self.assertEqual(d["actions"][2],dict(kind="servant_withdraw",operator_id=MORPH,frame=1000,row=4,col=6,if_present=True))
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"轴.json"
            write_json(path,d)
            self.assertEqual(json.loads(path.read_bytes()),d)
            self.assertEqual(load_document(d).data["map_random_seed"],29)


class NativeFrameTests(unittest.TestCase):
    def test_skill_and_redeployment_gates_at_exact_frames(self):
        q=read("examples/1-9-morphs-s3.json")
        q["actions"]=[q["actions"][0],dict(frame=1020,kind="withdraw",operator_id=MORPH)]
        s=load_document(q)
        def check(f):
            v=s.view(f,(2,6))
            return {c.kind for c in v.choices if c.name=="莫菲丝"},v.locks.get("莫菲丝","")
        self.assertEqual(check(365),({"withdraw"},"开技不可用 · 技力 30/37，还差 7"))
        self.assertEqual(check(990),({"withdraw","skill"},""))
        self.assertEqual(check(3120),(set(),"部署不可用 · 再部署还需 1 帧，最早 F3121"))
        self.assertEqual(check(3121),({"deploy"},""))
        for f,present in ((364,False),(365,True),(1019,True),(1020,False)):
            self.assertEqual(any(c.name=="卡尔顿" for c in s.view(f,(4,6)).choices),present)

    def test_two_native_seeds_skip_only_the_empty_tile_and_continue(self):
        q=read("examples/1-9-morphs-s3.json")
        remove=dict(frame=1018,kind="servant_withdraw",operator_id=MORPH,row=4,col=6,if_present=True)
        actions=[*q["actions"][:2],remove,dict(remove),dict(frame=1020,kind="withdraw",operator_id=MORPH)]
        for seed,expected in ((0,"已执行"),(2,"跳过 · 该格无目标")):
            with self.subTest(seed=seed):
                board=load_document(dict(q,battle_random_seed=seed,actions=actions))
                v=board.view(1018,(4,6),before=2)
                c=next(c for c in v.choices if c.name=="卡尔顿")
                self.assertEqual(c.conditional,seed==2)
                v=board.view(1020)
                self.assertEqual((v.receipts[2],v.receipts[3],v.receipts[4]),(expected,"跳过 · 该格无目标","已执行"))
                self.assertFalse(v.pieces)
                self.assertEqual(v.bar["dp"],33)

    def test_native_necras_reads_actual_servant_position(self):
        q=read("examples/4-2-necras-s3-withdraw.json")
        q["actions"][1]["if_present"]=True
        board=load_document(q)
        v=board.view(1404,(1,3),before=1)
        self.assertTrue(any(p.name=="悲叹的仆役" and p.cell==(1,3) for p in v.pieces))
        self.assertFalse(next(c for c in v.choices if c.name=="悲叹的仆役").conditional)
        self.assertEqual(board.view(1404,(1,3)).receipts[1],"已执行")

    def test_shared_native_scene_obeys_restrictions_and_does_not_withdraw_wrong_owner(self):
        pick=dict(operator="莫菲丝",skill=3,module="SOC-X")
        q=dict(stage_id="crisis_v2_04-01",squad=[pick],crisis_rune_ids=[],actions=[
            dict(frame=660,operator_id=MORPH,row=4,col=10,direction="LEFT"),
            dict(frame=800,operator_id=DUSK,kind="servant_withdraw",row=4,col=10,if_present=True)])
        s=load_document(q)
        v=s.view(800,(4,10))
        self.assertTrue(any(p.name=="莫菲丝" and p.cell==(4,10) for p in v.pieces))
        self.assertTrue(any(p.name=="重力" and p.kind=="device" for p in v.pieces))
        self.assertEqual(v.receipts[1],"跳过 · 该格无目标")
        self.assertEqual(s.view(660,(4,10),before=0).bar["dp"]-v.bar["dp"]+
                         v.bar["natural_gains"]-s.view(660,(4,10),before=0).bar["natural_gains"],19)

    def test_arclight_summons_have_one_piece_and_the_correct_owner(self):
        for uid, skill, row, col, facing in ((NECRAS,1,5,6,"UP"), (MORPH,3,4,10,"LEFT")):
            with self.subTest(uid=uid):
                q=dict(stage_id="crisis_v2_04-01",crisis_rune_ids=[],battle_random_seed=17,map_random_seed=51,
                       squad=[dict(operator_id=uid,skill=skill)],actions=[
                           dict(frame=660,operator_id=uid,row=row,col=col,direction=facing),
                           dict(frame=871,operator_id=uid,kind="skill")])
                board=load_document(q)
                view=board.view(1180)
                tokens=[p for p in view.pieces if p.name==SUMMONS[uid]]
                self.assertTrue(tokens)
                self.assertEqual(len(tokens),len({p.key for p in tokens}))
                self.assertTrue(all(p.kind=="summon" and p.owner==uid for p in tokens))
                options=board.view(1180,tokens[0].cell).choices
                self.assertEqual([(c.uid,c.kind,c.conditional) for c in options],[(uid,"servant_withdraw",False)])

    def test_arclight_delayed_cast_receipt_uses_the_button_frame(self):
        uid="char_1046_sbell2"
        q=dict(stage_id="crisis_v2_04-01",crisis_rune_ids=[],battle_random_seed=17,map_random_seed=51,
               squad=[dict(operator_id=uid,skill=3)],actions=[
                   dict(frame=660,operator_id=uid,row=5,col=6,direction="UP"),
                   dict(frame=661,operator_id=uid,kind="skill"),
                   dict(frame=1095,operator_id=uid,kind="skill")])
        view=load_document(q).view(1095)
        self.assertTrue(view.receipts[1].startswith("拒绝"))
        self.assertEqual(view.receipts[2],"已执行")

    def test_specialist_native_dp_and_coordinates(self):
        s=load_document(read("skills/arknights-timeline/assets/0-4-request.json"))
        before=s.view(331,(3,5),before=0);after=s.view(331,(3,5))
        self.assertEqual((before.bar["dp"],after.bar["dp"],after.bar["frame_in_cycle"]),(21,2,0))
        self.assertTrue(any(p.name=="艾雅法拉" and p.cell==(3,5) for p in after.pieces))


class LibraryAndRosterTests(unittest.TestCase):
    def test_multi_import_names_collisions_and_reopen(self):
        with TemporaryDirectory() as tmp:
            base=Path(tmp)
            library=base/"关卡存放器"
            path=base/"基础.json"
            write_json(path,{"stage_id":"crisis_v2_04-01"})
            a,data,board=import_stage(path,library)
            self.assertEqual(a.read_bytes(),path.read_bytes())
            self.assertEqual(data["squad"],[])
            self.assertEqual(board.view(331).bar["dp"],21)
            self.assertEqual(import_stage(path,library)[0],a)
            write_json(path,{"format":"arkskill.panel.v1","map":{"tiles":[["high"]]}})
            b,data,board=import_stage(path,library)
            self.assertNotEqual(a,b)
            self.assertEqual(set(library_files(library)),{a,b})
            self.assertEqual(import_stage(b,library)[0],b)
            self.assertEqual(data["units"],{})
            path.write_text("{}",encoding="utf8")
            with self.assertRaises(ValueError):import_stage(path,library)
            self.assertEqual(len(library_files(library)),2)

    def test_native_roster_round_trip_and_reference_cleanup(self):
        data=read("examples/1-9-morphs-s3.json")
        data["battle_random_seed"]=34
        data["actions"].append(dict(frame=1018,kind="servant_withdraw",operator_id=MORPH,row=4,col=6,if_present=True))
        draft=Roster(data,load_document(data))
        draft.put(MORPH,dict(skill=2,module="SOC-X",module_level=2))
        uid="char_4133_logos"
        module=next(iter(roster_catalog()[uid]["modules"].values()))["id"]
        draft.put(uid,dict(skill=2,module=module),new=True)
        with self.assertRaises(ValueError):draft.put(uid,dict(skill=2,module=module),new=True)
        with self.assertRaises(ValueError):draft.put(uid,dict(skill=9))
        self.assertEqual(draft.record(MORPH)["module_level"],2)
        self.assertEqual(draft.record(uid)["operator_id"],uid)
        self.assertEqual(draft.data["actions"],data["actions"])
        draft.remove(MORPH)
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/"编队.json";write_json(p,draft.data)
            result=load_document(json.loads(p.read_bytes()))
        self.assertEqual(result.squad_ids,[uid])
        self.assertEqual(result.data["actions"],[])
        self.assertEqual(result.data["battle_random_seed"],34)
        self.assertEqual(data["squad"][0]["skill"],3)

    def test_external_remove_keeps_other_units_and_events(self):
        data=read("tools/panel_assets/example.json")
        data["frames"] += [dict(frame=65,dp=17,remove=["kalton-1","beacon"],ready=[MORPH,DUSK],
                                redeploy_ready_at={MORPH:80,DUSK:99})]
        draft=Roster(data,load_document(data))
        draft.remove(MORPH)
        e=draft.data["frames"][-1]
        self.assertEqual((e["dp"],e["ready"],e["remove"],e["redeploy_ready_at"]),(17,[DUSK],["beacon"],{DUSK:99}))
        self.assertNotIn("kalton",draft.data["units"])
        self.assertIn("servant",draft.data["units"])
        draft.put("sample",dict(name="干员甲",terrain=["high"],cost=5,redeploy_frames=60),new=True)
        draft.put("sample",dict(name="干员乙",terrain=["ground"],cost=4,redeploy_frames=50))
        self.assertIn("干员乙",[c.name for c in load_document(draft.data).view(0,(1,2)).choices])
        self.assertGreater(external_defaults(MORPH)["redeploy_frames"],0)
        self.assertEqual(draft.data["actions"],[])
