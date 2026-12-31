"""面板的独立地图、真实帧输入、逐局种子与统计口径。"""
import csv
from copy import deepcopy
import json
from pathlib import Path
import re
from shutil import copyfile
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from arkengine import model_data
from arkengine.action_timeline import SIGNALS, resolved_actions, validate_when
from arkengine.caster_stage import run_caster_stage
from tools.axis_batch import (Runner, actual_request, export_report, prepare_request,
                              run_batch, sample_pairs, summarize)
from tools.axis_document import MORPH, load_document, save_document
from tools.axis_library import import_stage
from tools.axis_map import list_stages, read_document, read_map, stage_reference, write_map, write_toolkit
from tools.axis_native import NativeMap, SHARED, native_tables

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "mechanics"
EXAMPLE = ROOT / "examples/axis-arclight.json"
ARCLIGHT = MODELS / "stages-arclight-V079.zip"
IRIS = "char_338_iris"
BIRD = "w0-f2-a0-n0"


def normal():
    return read_document(ROOT / "examples/0-4-iris-haze-s2.json")


def quick(*actions):
    data = read_document(EXAMPLE)
    return dict(data, actions=data["actions"][:2] + list(actions))


def withdraw(frame, tests, **opts):
    return dict(frame=frame, kind="withdraw", operator_id=MORPH, when=dict(all=tests, **opts))


def battle(request, through):
    b = SHARED[request["stage_id"]](native_tables(request), request)
    b.advance(through)
    return b


class RandomAndSummaryTests(unittest.TestCase):
    def test_draw_on_start_and_deduplicate_pairs(self):
        request = dict(battle_random_seed=10, map_random_seed=77)
        with patch("tools.axis_batch.secrets.randbits", side_effect=[1,2,1,2,1,3,4,5,9,8]) as draw:
            self.assertEqual(sample_pairs(request, count=2), [(1,2), (1,3)])
            self.assertEqual(sample_pairs(request), [(4,5)])
            self.assertEqual(sample_pairs(request, "fixed_map", 2), [(9,77), (8,77)])
            self.assertEqual(sample_pairs(request, "original"), [(10,77)])
            self.assertEqual(sample_pairs(request, "pool", pool={"pairs":[[5,6],[7,8]]}), [(5,6),(7,8)])
            self.assertEqual(draw.call_count, 10)
        self.assertEqual(sample_pairs(request, count=4, base=8), sample_pairs(request, count=4, base=8))
        for bad in ([], [[0,0],[0,0]], [[0,1<<31]], [[True,1]]):
            with self.assertRaises(ValueError):
                sample_pairs(request, "pool", pool=bad)

    def test_aggregate_first_only_including_win_and_csv(self):
        def leak(uid, frame, hp):
            return dict(enemy="enemy_id", name="示例", instance=uid, frame=frame,
                        hp=hp, hp_ratio=hp/100, route=1, time="00:03.000")
        def record(i, outcome, *leaks):
            return dict(index=i, outcome=outcome, leaks=leaks, first_leak=leaks[0] if leaks else None,
                        battle_random_seed=10+i, map_random_seed=12, key_enemy_hp_ratio=None)
        rows = [record(3, "loss", leak("x",110,30), leak("y",110,18)),
                record(1, "win", leak("x",90,70)), record(2,"unsettled",leak("y",80,20)),
                record(4, "win"), record(5,"error")]
        s = summarize(rows, 9)
        self.assertEqual([s[k] for k in ("pass_count","loss_count","unsettled_count","error_count")],[2,1,1,1])
        self.assertTrue(s["early_stopped"])
        self.assertEqual((s["pass_rate"],s["first_leak_count"],s["no_leak_count"]), (.4,3,1))
        self.assertEqual([g["count"] for g in s["first_leaks"]], [2,1])
        g = s["first_leaks"][0]
        self.assertEqual((g["instance"], g["example"],g["mean_hp"],g["mean_hp_ratio"]),("x",1,50,.5))
        self.assertEqual(g["outcomes"],dict(win=1,loss=1))
        self.assertEqual((s["first_leaks_by_enemy"][0]["count"],s["first_leaks_by_enemy"][0]["example"]),(3,2))
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "结果.csv"
            export_report(path, dict(s, mode="conditional"))
            with path.open(encoding="utf-8-sig", newline="") as stream:
                table = list(csv.DictReader(stream))
            self.assertEqual((len(table),table[0]["首漏帧"],table[2]["漏敌数"]),(5,"90","2"))
            export_report(path.with_suffix(".json"), dict(s, mode="conditional"))
            self.assertEqual(read_document(path.with_suffix(".json"))["first_leaks"], s["first_leaks"])

    def test_mode_is_a_copy_and_ignores_preview_cutoff(self):
        d = read_document(EXAMPLE)
        d["end_frame"] = 60
        self.assertNotIn("end_frame", prepare_request(d))
        self.assertEqual(prepare_request(d, full=False)["end_frame"],60)
        self.assertEqual(sum("when" in a for a in prepare_request(d, "fixed")["actions"]),0)
        self.assertEqual(sum("when" in a for a in d["actions"]),4)
        with self.assertRaises(ValueError):
            prepare_request(read_document(ROOT/"tools/panel_assets/example.json"))


class TimelineTests(unittest.TestCase):
    def test_validation_catches_ambiguous_impossible_or_missing_signals(self):
        test = dict(type="kills", value=1)
        good = withdraw(699, [test], start=600, end=698, fallback="frame")
        validate_when(good)
        for updates in (dict(all=[]),dict(any=[test]),dict(delay=-1),dict(delay=True),dict(end=699),
                        dict(all=[dict(type="not_a_rule")]),dict(all=[dict(type="enemy_killed")]),
                        dict(all=[dict(type="withdrawn",actor=MORPH)],delay=0),
                        dict(all=[dict(type="operator_hp", actor=MORPH, value=101)])):
            with self.subTest(updates=updates), self.assertRaises(ValueError):
                validate_when(dict(good, when=dict(good["when"], **updates)))
        with self.assertRaisesRegex(ValueError,"至少延迟 1"):
            validate_when(dict(good,kind="deploy",when=dict(all=[test],delay=0)), ordinary=True)

    def test_specific_kill_same_tick_and_checkpoint_resume(self):
        rule = withdraw(750, [dict(type="enemy_killed", target=BIRD),dict(type="kills", value=1),
                              dict(type="enemy_kills",enemy="enemy_1325_cbgpro", value=1),
                              dict(type="deployed", actor=MORPH)], start=620,end=630,delay=0)
        data = quick(rule)
        pristine = deepcopy(data)
        b = battle(data, 629)
        self.assertEqual(b.timeline.report()[0]["status"], "waiting")
        branch = b.snapshot().restore(b.tables)
        b.advance(650)
        self.assertIn(MORPH,branch.operators)
        branch.advance(650)
        self.assertIs(branch.timeline.queue, branch.actions)
        record, = b.timeline.report()
        self.assertEqual((record["observed"],record["frame"],record["matched"]), (630,630,[0,1,2,3]))
        self.assertNotIn(MORPH,b.operators)
        self.assertEqual(b.events, branch.events)
        fixed = prepare_request(data, "fixed")
        fixed["actions"][-1]["frame"]=630
        self.assertEqual(b.events,battle(fixed,650).events)
        self.assertEqual(data,pristine)

    def test_event_vs_latched_timeout_and_order(self):
        tests = [dict(type="enemy_killed",target=BIRD)]
        late = withdraw(716,tests,start=631,end=637)
        backup = withdraw(680,tests,start=631,end=660,fallback="frame")
        latched = withdraw(690,[dict(type="dead",target=BIRD)],start=640,delay=40)
        follow = dict(frame=720,kind="skill",operator_id=MORPH,when=dict(start=670,any=[
            dict(type="withdrawn",actor=MORPH), dict(type="kills",value=100)]))
        # 同帧兜底行和命中行按原轴顺序输入，第二次撤退会被拒绝。
        data=quick(backup,latched,late,follow)
        b=battle(data,701)
        records=b.timeline.report()
        self.assertEqual([r["status"] for r in records],["fallback","triggered","skipped","triggered"])
        self.assertEqual([r["frame"] for r in records],[680,680,None,681])
        indexed = resolved_actions(data["actions"],records,701)
        self.assertEqual([i for i,a in indexed],[0,1,2,3,5])
        receipts = NativeMap._receipts(indexed,b.events,701)
        self.assertEqual(receipts[2],"已执行")
        self.assertTrue(receipts[3].startswith("拒绝"))
        self.assertTrue(receipts[5].startswith("拒绝"))
        self.assertEqual(records[3]["matched"], [0])

    def test_actual_frames_read_all_selectable_signals_without_probing_future(self):
        # 观察数据来自本局状态。不调用玩家试按，不通过扔骰子判断条件。
        b = battle(quick(withdraw(2000,[dict(type="life",value=0)])), 630)
        t = b.timeline
        key = "w0-f1-a3-n0"
        tests = {
            "operator_hp": dict(actor=MORPH,value=100), "deployed":dict(actor=MORPH),
            "deployed_once":dict(actor=MORPH), "deployments":dict(actor=MORPH,value=1),
            "deployment_is":dict(actor=MORPH,value=1), "deployed_frames":dict(actor=MORPH,value=1),
            "absent":dict(actor="char_213_mostma"), "dp":dict(value=0),
            "enemy_hp":dict(target=key,value=100), "enemy_at":dict(target=key,row=2,col=3),
            "enemy_hp_above":dict(target=key,value=1),
            "group_kills_below":dict(targets=[key],value=1),
            "life":dict(value=1), "summon_at":dict(actor=MORPH,row=6,col=10),
            "enemy_killed":dict(target=BIRD), "dead":dict(target=BIRD),
            "kills":dict(value=1),"enemy_kills":dict(enemy="enemy_1325_cbgpro",value=1),"hud_count":dict(value=1)}
        for name, args in tests.items():
            self.assertTrue(t._matches(b,630,dict(type=name,**args)), name)
        for name in ("deployable","sp_ready","sp_full","blocked","enemy_spawn","targeted","released","withdrawn","defeated"):
            self.assertFalse(t._matches(b,630,dict(type=name,actor=MORPH,target=BIRD,row=4,col=10)), name)
        with self.assertRaisesRegex(ValueError,"普通图的眩晕计时"):
            validate_when(withdraw(700,[dict(type="not_stunned",actor=MORPH)]))
        self.assertFalse(t._matches(b,630,dict(type="deployment_is",actor=MORPH,value=2)))
        for name in ("additional_chant", "familiar_upgrade_ready"):
            self.assertFalse(t._matches(b,630,dict(type=name,actor="char_4141_marcil")))
        self.assertFalse(t._matches(b,630,dict(type="enemy_in_base_range",target=BIRD),owner=MORPH))
        self.assertEqual(set(SIGNALS)-tests.keys(),
                         {"deployable","sp_ready","sp_full","blocked","enemy_spawn","targeted","released","withdrawn","defeated",
                          "deploy_reserve", "deploy_rejected", "group_kills", "carp_exposed", "not_stunned",
                          "additional_chant", "familiar_upgrade_ready", "enemy_in_base_range", "enemies_in_base_range"})

    def test_ordinary_conditional_and_resolved_manual_run_agree(self):
        d=normal()
        d["actions"].append(dict(kind="withdraw",operator_id=IRIS,frame=4100,
                                 when={"start":510,"delay":0,"all":[{"type":"kills","value":1}]}))
        row=Runner(d).run(1,(17,51))
        self.assertNotEqual(row["outcome"],"error",row.get("reason"))
        rec,=row["axis_decisions"]
        self.assertEqual((rec["observed"],rec["frame"],rec["receipt"]),(562,562,"已执行"))
        resolved=actual_request(d,row)
        self.assertNotIn("when",resolved["actions"][1])
        self.assertEqual(resolved["actions"][1]["frame"],562)
        fixed=Runner(resolved).run(1,(17,51))
        self.assertEqual((row["outcome"],row["through_frame"],row["leaks"]),
                         (fixed["outcome"],fixed["through_frame"],fixed["leaks"]))
        self.assertEqual(row["first_leak"]["frame"],961)
        self.assertTrue(0 < row["first_leak"]["hp_ratio"] <= 1)

    def test_specialist_failure_is_visible(self):
        d=read_document(ROOT/"examples/1-9-eyja-s3.json")
        self.assertEqual(sample_pairs(d, "original"), [(d["eyja_deployment_seed"],0)])
        row=Runner(prepare_request(d)).run(1,(17,51))
        self.assertEqual(row["first_leak"]["name"],"猎狗")
        self.assertTrue(0 < row["first_leak"]["hp"] <= row["first_leak"]["max_hp"])
        d["actions"][-1]["when"]=dict(all=[dict(type="dp",value=5)])
        observed,=run_caster_stage(native_tables(d),d)["axis_decisions"]
        self.assertEqual((observed["observed"],observed["frame"]),(492,493))
        # 林 S1 的普通图应收到条件按键，显式选择的专项取证仍不带时钟。
        d=read_document(ROOT/"examples/1-9-lin-s1-x.json")
        d["actions"][-1]["when"]=dict(all=[dict(type="dp",value=5)])
        result=run_caster_stage(native_tables(d),d)
        rec,=result["axis_decisions"]
        self.assertEqual((rec["observed"],rec["frame"]),(540,541))
        self.assertEqual([(e["kind"],e["frame"]) for e in result["events"]
                          if e["kind"] in ("skill_pressed","skill_commit")],
                         [("skill_pressed",541),("skill_commit",551)])
        d=read_document(ROOT/"examples/S3-6-aphris-s2.json")
        d["actions"][-1]["when"]=dict(all=[dict(type="dp",value=5)])
        with self.assertRaisesRegex(ValueError,"专项执行器"):
            run_caster_stage(native_tables(d),d)

    def test_escape_is_not_a_kill(self):
        fields = [dict(type="kills",value=1),dict(type="hud_count",value=1)]
        d=quick()
        d["actions"]=[withdraw(900,[test],start=0,delay=0) for test in fields]
        b=battle(d,900)
        kill,hud=b.timeline.report()
        self.assertEqual(b._terminal,"stage_defeat")
        self.assertEqual(kill["status"],"waiting")
        self.assertEqual(hud["frame"],b.exits[0]["frame"])
        self.assertFalse(b.timeline.dead)

    def test_typo_in_target_rejected_at_import(self):
        with self.assertRaisesRegex(ValueError,"第 3 条操作.*找不到敌人"):
            load_document(quick(withdraw(700,[dict(type="dead",target="w0-f99-a1-n0")])))

    def test_spawn_trigger_deploy_and_withdraw_at_observed_frame(self):
        d=quick()
        place=d["actions"][0]
        d["actions"]=[dict(place,frame=450,when={"start":360,"delay":0,"all":[
            dict(type="deployable",actor=MORPH,row=4,col=10)]}),
            withdraw(500,[dict(type="enemy_spawn",target="w0-f2-a0-n1")],start=361,delay=1)]
        b=battle(d,468)
        self.assertEqual([r["frame"] for r in b.timeline.report()],[360,464])
        self.assertEqual([(e["frame"],e["kind"]) for e in b.events if e["kind"] in ("deploy","withdraw")
                          and e.get("operator_id")==MORPH],[(360,"deploy"),(464,"withdraw")])

    def test_target_and_release_are_two_different_observations(self):
        d=read_document(EXAMPLE)
        other="char_1046_sbell2"
        signals=[dict(type="sp_ready",actor=MORPH),dict(type="blocked",target=BIRD),
                 dict(type="targeted",actor=other),dict(type="released",actor=other)]
        d["actions"]=d["actions"][:5]+[withdraw(5000,[t],start=350,delay=4000) for t in signals]
        b=battle(d,2730)
        self.assertEqual([r["observed"] for r in b.timeline.report()],[570,594,2701,2718])
        self.assertEqual(len(resolved_actions(d["actions"],b.timeline.report(),2730)),5)

    def test_recal_shared_geometry_and_actor_state(self):
        fixture=ROOT/"tools/fixtures/recal/seed-replay.json"
        d=read_document(fixture)
        uid=d["actions"][0]["operator_id"]
        d["actions"]=d["actions"][:1]+[dict(operator_id=uid,kind="withdraw",frame=650,
            when=dict(start=362,delay=1,all=[dict(type="deployed",actor=uid)]))]
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"全息.arkmap"
            write_map(path,MODELS/"stages-V079.zip",d)
            view=load_document(read_map(path),path).view(365)
        self.assertEqual((view.decisions[0]["frame"],view.receipts[1]),(363,"已执行"))

    def test_ordinary_deploy_delivered_before_sync(self):
        d=normal()
        d["actions"][0].update(frame=600,when=dict(start=509,delay=1,all=[dict(type="dp",value=1)]))
        row=Runner(d).run(1,(17,51))
        rec,=row["axis_decisions"]
        self.assertEqual((rec["observed"],rec["frame"],rec["receipt"]),(509,510,"已执行"))
        self.assertEqual((row["outcome"],row["through_frame"]),("win",4810))

    def test_support_withdraw_and_bench_card_are_observable(self):
        data=normal()
        # 无模组短 ID 也走真实攻击。条件撤退及未部署时的候选卡须仍可观察。
        ally="char_2013_cerber"
        data["squad"]=data["squad"][:1]+[dict(operator_id=ally,skill=3)]
        data["actions"]=[data["actions"][0],dict(data["actions"][1],operator_id=ally),
                         dict(frame=1100,kind="withdraw",operator_id=ally),
                         dict(frame=1300,kind="withdraw",operator_id=IRIS,
                              when=dict(start=1050,end=1150,all=[dict(type="withdrawn",actor=ally)]))]
        view=load_document(data).view(1152)
        self.assertEqual(view.receipts,{k:"已执行" for k in range(4)})
        self.assertEqual(view.decisions[0]["frame"],1101)
        self.assertFalse(view.pieces)
        data["actions"][2]["when"]=dict(start=1050,delay=0,all=[dict(type="dp",value=1)])
        screen=load_document(data).view(1152)
        self.assertEqual(screen.receipts,{k:"已执行" for k in range(4)})
        self.assertEqual([d["frame"] for d in screen.decisions],[1050,1051])
        # 12F 在术师装载范围之外，仅用于核对站位卡的帧初撤退限制。
        support=deepcopy(data)
        support["squad"][-1]=dict(operator_id="char_009_12fce",skill=None)
        for a in support["actions"][1:3]:
            a["operator_id"]="char_009_12fce"
        support["actions"][-1]["when"]["all"][0]["actor"]="char_009_12fce"
        with self.assertRaisesRegex(ValueError,"帧初撤退"):
            run_caster_stage(native_tables(support),support)
        data["actions"]=[data["actions"][0],dict(frame=1300,kind="withdraw",operator_id=IRIS,
            when=dict(start=1030,all=[dict(type="deployable",actor=ally,row=2,col=5)]))]
        view=load_document(data).view(1030,(2,5))
        self.assertIn(ally,[c.uid for c in view.choices])
        self.assertEqual(view.decisions[0]["frame"],1031)

    def test_second_deployment_requires_a_real_second_receipt(self):
        data=normal()
        first,other=data["actions"][:2]
        back=dict(first,frame=3100,when=dict(start=1100,delay=1,all=[
            dict(type="deployable",actor=IRIS,row=first["row"],col=first["col"]),
            dict(type="deployments",actor=IRIS,value=1)]))
        leave=dict(kind="withdraw",operator_id=IRIS,frame=3200,when=dict(start=500,delay=1,all=[
            dict(type="deployments",actor=IRIS,value=2), dict(type="deployed",actor=IRIS)]))
        request=dict(data,actions=[first,other,dict(frame=1100,kind="withdraw",operator_id=IRIS),back,leave])
        view=load_document(request).view(3400)
        self.assertEqual(view.receipts.get(3),"已执行")
        self.assertEqual(view.receipts.get(4),"已执行")
        self.assertGreater(view.decisions[0]["frame"],3000)
        self.assertEqual(view.decisions[1]["frame"],view.decisions[0]["frame"]+1)
        self.assertFalse(load_document(dict(data,actions=[first,other,leave])).view(3400).decisions[0].get("frame"))

    def test_deployment_history_survives_withdraw_without_counting_a_bench_card(self):
        data=normal()
        other=data["actions"][1]["operator_id"]
        first=data["actions"][0]
        for signal, actor, expected in (("deployed",IRIS,None),("deployed_once",IRIS,1101),
                                        ("deployed_once",other,None)):
            later=dict(data["actions"][1],frame=1101,when=dict(start=1100,end=1100,delay=1,all=[
                dict(type=signal,actor=actor),dict(type="deployable",actor=other,row=2,col=5)]))
            d=dict(data,actions=[first,dict(frame=1030,kind="withdraw",operator_id=IRIS),later])
            view=load_document(d).view(1110)
            self.assertEqual(view.decisions[0].get("frame"),expected)
            self.assertEqual(view.receipts.get(2)=="已执行",expected is not None)

    def test_conditional_second_chant_button_updates_future_events(self):
        d=read_document(EXAMPLE)
        uid="char_4141_marcil"
        stop = dict(frame=7141,kind="chant_stop",operator_id=uid,
                    when=dict(start=7099,delay=1,all=[dict(type="deployed",actor=uid)]))
        d["actions"]=d["actions"][:30]+[stop]
        b=battle(d,7100)
        self.assertEqual(b.operators[uid].handler.chant["cast_frame"],7100)
        fixed=resolved_actions(d["actions"],b.timeline.report(),7100)
        b.advance(7250)
        b2=battle(dict(d,actions=[a for _,a in fixed]),7250)
        self.assertEqual([e for e in b.events if e["kind"]!="chant_start"],
                         [e for e in b2.events if e["kind"]!="chant_start"])
        self.assertTrue(any(e["kind"]=="marcil_blast" and e["frame"]==7113 for e in b.events))


class StandaloneMapTests(unittest.TestCase):
    def test_ai_kit_and_static_reference(self):
        with TemporaryDirectory() as tmp:
            kit=Path(tmp)/"制图资料.zip"
            write_toolkit(kit,ROOT)
            with ZipFile(kit) as z:
                self.assertIsNone(z.testzip())
                self.assertIn("示例地图.arkmap",z.namelist())
                self.assertEqual(z.read("axis_map.py"),(ROOT/"tools/axis_map.py").read_bytes())
        doc=stage_reference(ARCLIGHT,"crisis_v2_04-01")
        self.assertEqual((doc["rows"],doc["cols"]),(8,12))
        matches=[b for b in doc["spawn_batches"] if "w0-f8-a2-n0" in b["targets"]]
        self.assertEqual((len(matches),matches[0]["route"]),(1,25))
        self.assertIn([4,10],doc["base_buildable"]["RANGED"])
        with self.assertRaisesRegex(ValueError,"静态制图参考"):
            load_document(doc)

    def test_arkmap_round_trip_and_load_without_builtin_stages(self):
        d=normal()
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            copyfile(MODELS/"models-V079.zip",root/"models-V079.zip")
            source=root/"独立地图.arkmap"
            write_map(source,MODELS/"stages-V079.zip",d)
            with patch.object(model_data,"MODEL_DIR",root), patch.dict("os.environ",{"ARKNIGHTS_STAGE_DATA":""}):
                folder=root/"关卡库"
                dest,data,board=import_stage(source,folder)
                self.assertEqual(import_stage(source,folder)[0],dest)
                self.assertEqual(board.pack,dest)
                self.assertEqual(read_map(dest),d)
                data["battle_random_seed"]=9
                save_document(dest,data,dest)
                self.assertNotEqual(read_map(dest),read_map(source))
                self.assertNotEqual(import_stage(source,folder)[0],dest)
                self.assertEqual(load_document(read_map(dest),dest).view(510).frame,510)
                self.assertEqual(Runner(data,dest).run(1,(17,51))["outcome"],"win")

    def test_stage_override_is_local_to_one_open_map(self):
        # 临时地形表用不同初始费用区分两个同 ID 的数据源，检查多窗口预览隔离。
        from hashlib import sha256
        request={"stage_id":"main_00-04"}
        with TemporaryDirectory() as tmp:
            original=load_document(request)
            packed=Path(tmp)/"map.zip"
            path=Path(tmp)/"override.arkmap"
            with ZipFile(MODELS/"stages-V079.zip") as source, ZipFile(packed,"w") as out:
                index=json.loads(source.read("index.json"))
                member=index["stages"][request["stage_id"]]
                data=json.loads(source.read(member))
                data["options"]["initialCost"]=24
                raw=json.dumps(data).encode("utf-8")
                index["tables"][member].update(sha256=sha256(raw).hexdigest(),bytes=len(raw))
                for name in source.namelist():
                    if name not in (member,"index.json"):
                        out.writestr(name,source.read(name))
                out.writestr(member,raw)
                out.writestr("index.json",json.dumps(index))
            write_map(path,packed,request)
            custom=load_document(read_map(path),path)
            self.assertEqual(custom.view(0).bar["dp"],24)
            self.assertEqual(original.view(0).bar["dp"],10)
            self.assertEqual(load_document(request).view(0).bar["dp"],10)

    def test_mismatched_or_non_data_file_rejected(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            path=root/"map.arkmap"
            with self.assertRaisesRegex(ValueError,"没有"):
                write_map(path,ARCLIGHT,normal())
            write_map(path,ARCLIGHT,read_document(EXAMPLE))
            with ZipFile(path,"a") as z:
                z.writestr("../file.json","{}")
            with self.assertRaisesRegex(ValueError,"路径"):
                read_map(path)
            self.assertFalse((root/"file.json").exists())
        self.assertIn("level_recalrune_01-03",list_stages(MODELS/"stages-V079.zip"))
        self.assertNotIn("crisis_v2_04-01",list_stages(MODELS/"stages-V079.zip"))
        self.assertEqual(list_stages(ARCLIGHT),["crisis_v2_04-01"])

    def test_prompt_is_executable_and_pool_can_stop(self):
        text=(ROOT/"prompts/生成调轴地图.md").read_text(encoding="utf-8")
        data=json.loads(re.search(r"\x60{3}json\n(.*?)\n\x60{3}",text,re.S)[1])
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"AI制图.arkmap"
            write_map(path,MODELS/"stages-V079.zip",data)
            request=read_map(path)
            pairs=[(17,51),(18,52),(19,53)]
            stop=Event()
            report=run_batch(request,path,pairs,1,progress=lambda row:stop.set(),cancel=stop)
            self.assertTrue(report["early_stopped"])
            self.assertEqual((report["evaluated_seeds"],report["pass_count"]),(1,1))
            self.assertEqual(report["runs"][0]["axis_decisions"][0]["frame"],2466)
            self.assertEqual(sample_pairs(data,"pool",pool=report),pairs)

    def test_example_in_two_workers_counts_first_leaks_and_confirmed_wins(self):
        d=read_document(EXAMPLE)
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"sample.arkmap"
            write_map(path,ARCLIGHT,d)
            pairs=sample_pairs(d,"original")+[(1509451304,1043392947)]
            report=run_batch(dict(d,end_frame=180),path,pairs,2)
        self.assertEqual([r["index"] for r in report["runs"]],[1,2])
        self.assertEqual((report["pass_count"],report["loss_count"],report["error_count"]),(1,1,0))
        self.assertEqual(report["runs"][0]["through_frame"],13798)
        self.assertEqual(report["runs"][0]["rejected"],[])
        leak=report["runs"][1]["first_leak"]
        self.assertEqual((leak["frame"],leak["instance"]),(4838,"w0-f6-a1-n0"))
        self.assertAlmostEqual(leak["hp"],1603.97149,places=4)
        self.assertEqual(report["first_leaks"][0]["example"],2)
        self.assertEqual([d["status"] for d in report["runs"][0]["axis_decisions"]],
                         ["triggered","triggered","triggered","fallback"])


if __name__=="__main__":
    unittest.main()
