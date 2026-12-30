from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from tools.eval_seeds import read_json
from tools.placement_prior import BattleMap, load_profile, load_tables, ROLES, MAP_FEATURES, SITE_FEATURES, tags
from tools.predict_prior import predict
from tools.train_prior import train
from tools.extract_prior_dataset import extract, label_sites, parse_site
from tools.caster_damage_benchmark import Configuration, loadout, scenario, sample_seeds, target_tables, window_damage
from arkengine.caster_stage import run_caster_stage


class PriorTests(unittest.TestCase):
    def test_verified_video_site_uses_topology_without_fabricating_timing_or_a_win(self):
        path = Path(__file__).resolve().parents[1]/"mechanics/historical_placements.json"
        data = extract([], placement_lists=[path, path])
        self.assertEqual((data["sources"], data["maps"], len(data["historical_placements"])), ([], [], 1))
        group, = data["placements"]
        row, = [r for r in group["candidates"] if r["label"]]
        self.assertEqual((row["row"], row["col"]), (5, 3))
        self.assertIn("RIGHT", row["directions"])
        self.assertEqual(group["geometry"], "authored_base_routes")
        self.assertEqual(row["features"][SITE_FEATURES.index("skill_range_elite_boss_frames")], -1)
        self.assertEqual(sum(r["training"] for r in group["candidates"]), 7)
        self.assertEqual(parse_site("AA1", "left"), (26, 0, "LEFT"))
        with TemporaryDirectory() as tmp:
            modified = Path(tmp)/"list.json"
            item = read_json(path)["placements"][0]
            modified.write_text(json.dumps([dict(item, tile="A999")]), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "无法合法投影"):
                extract([], placement_lists=[modified])
            modified.write_text(json.dumps([dict(item, verified=False)]), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "尚未核实"):
                extract([], placement_lists=[modified])

    def test_morpheus_review_covers_every_applicable_role_and_actual_summon_tiles(self):
        model = read_json(Path(__file__).resolve().parents[1]/"mechanics/prior_model.json")
        result = predict("crisis_v2_04-01", model)
        for choices in result["candidates"].values():
            self.assertEqual(len(choices), len({r["operator_id"] for r in choices}))
        damage = result["candidates"]["主核输出"]
        pressure = result["candidates"]["真伤或法穿"]
        from tools.axis_capabilities import available
        live = result["executable_candidates"]
        self.assertTrue(live["主核输出"])
        for candidates in live.values():
            self.assertEqual(len(candidates), len({p["operator_id"] for p in candidates}))
            for p in candidates:
                self.assertTrue(p["executor_available"] and p["sites"])
                self.assertTrue(available("crisis_v2_04-01", p["operator_id"], p["skill"]))
        self.assertFalse(next(p for p in damage if p["name"] == "烛煌")["executor_available"])
        self.assertTrue(available("crisis_v2_04-01", "char_4152_morphs", 3))
        self.assertFalse(available("crisis_v2_05-01", "char_4152_morphs", 3))
        self.assertTrue(available("crisis_v2_05-01", "char_450_necras", 2))
        self.assertFalse(available("crisis_v2_04-01", "char_450_necras", 2))
        self.assertEqual([(c["name"], c["skill"]) for c in damage],
                         [("莫菲丝", 3), ("逻各斯", 3), ("烛煌", 2)])
        self.assertEqual([(c["name"], c["skill"]) for c in pressure],
                         [("莫菲丝", 3), ("阿米娅", 3), ("圣聆初雪", 3)])
        self.assertTrue(all(c["score"] == c["damage30"] and c["damage_method"] == "stage" for c in damage+pressure))
        self.assertTrue(all(c["benchmark_resistance"] == 75 for c in pressure))
        tables = load_tables("V080")
        roles = {r for skill in (1, 2, 3) for r, flag in zip(ROLES, tags(load_profile(tables, dict(operator="莫菲丝",skill=skill))))
                 if flag}
        missing = {r for r in roles if all(p["name"] != "莫菲丝" for p in result["candidates"][r])}
        self.assertEqual({r["role"] for r in result["case_review"]}, missing)
        for case in result["case_review"]:
            self.assertGreater(case["rank"], 3)
            self.assertTrue(case["routes"])
            self.assertEqual(case["ranked"], result["candidates"][case["role"]])
        for row in result["heatmaps"]:
            if row["role"] == "召唤物阻挡" and row["name"] == "莫菲丝":
                self.assertTrue(all(s["summonable_tiles"] for s in row["sites"]))

    def test_blaze_s1_requires_ring_contact_and_does_not_gain_global_or_control_roles(self):
        table = target_tables("V079", 1000, 50)
        card = loadout(table, Configuration("char_1040_blaze2",1,"uniequip_002_blaze2","PRI-X"))
        flags = tags(card)
        self.assertFalse(flags[ROLES.index("群体减速或控场")])
        self.assertFalse(flags[ROLES.index("全图或长手")])
        standards, start, duration = scenario(card, sample_seeds(64)[0])
        for place, total, bursts in [({},44144.3842,2), (dict(row=2,col=6,direction="LEFT"),7785.,0)]:
            request = dict(standards, actions=[dict(standards["actions"][0], **place)])
            table.begin_scene()
            replay = run_caster_stage(table,request)
            self.assertAlmostEqual(window_damage(replay,start,duration,request["end_frame"])[1], total, places=2)
            self.assertEqual(sum(e["kind"]=="burn_burst" and e["frame"]>=start for e in replay["events"]),bursts)
        scene = BattleMap("main_00-04")
        sites = scene.sites(load_tables("V079"),dict(operator="烛煌",skill=1),.5)
        self.assertTrue(sites and all("skill_projection_condition" in s for s in sites))

    def test_another_phases_good_site_is_neither_a_hit_nor_a_training_negative(self):
        rows = [dict(row=0, col=i, directions=["DOWN","UP"]) for i in range(3)]
        actual = {(0, 0, "UP")}
        negatives = label_sites(rows, actual, actual | {(0, 1, "DOWN")})
        self.assertEqual([(r["label"], r["training"]) for r in rows], [(1, True), (0, False), (0, False)])
        self.assertEqual(negatives, [rows[2]])

    def test_directional_normal_and_symmetric_skill(self):
        scene = BattleMap("main_00-04")
        tables = load_tables("V079")
        eyja = scene.sites(tables, dict(operator="艾雅法拉",skill=3),.5)
        lin = scene.sites(tables, dict(operator="林",skill=3),.5)
        self.assertTrue(any(len(r["directions"])<4 for r in eyja))
        self.assertTrue(all(len(r["directions"])==4 for r in lin))
        self.assertTrue(all(len(r["features"])==len(SITE_FEATURES) for r in eyja+lin))
        self.assertFalse({"row","col","direction","operator_id","stage_id"}.intersection(SITE_FEATURES+MAP_FEATURES))
        drones=scene.sites(tables,dict(operator="澄闪",skill=3),.5)
        self.assertEqual(len({tuple(r["features"][4:12]) for r in drones}),1)
        self.assertGreater(len({r["features"][2] for r in drones}),1)

    def test_read_official_overrides_and_distinguish_inflicting_sleep(self):
        m=BattleMap("crisis_v2_04-01")
        self.assertEqual(m.enemies["enemy_1332_cbterm_b"]["attributes"]["maxHp"]["m_value"],20000)
        for slot in (1,2,3):
            c=load_profile(load_tables("V080"),dict(operator="莫菲丝",skill=slot))
            self.assertEqual(tags(c)[ROLES.index("沉睡打断")],slot==2)
        self.assertTrue(tags(load_profile(load_tables("V079"),dict(operator="阿米娅",skill=3)))[1])

    def test_holdout_scores_every_legal_placement_on_unseen_layout(self):
        maps=[dict(stage=s,map_key=s,features=[float(i)]*len(MAP_FEATURES),labels=[i]*len(ROLES)) for i,s in enumerate("ab")]
        gs=[dict(stage=m["stage"],map_key=m["map_key"],candidates=[
            dict(features=[float(j)]*len(SITE_FEATURES),label=int(j==6),training=j in (0,6)) for j in range(7)]) for m in maps]
        data=dict(maps=maps,placements=gs,roles=list(ROLES),map_features=list(MAP_FEATURES),
                  placement_features=list(SITE_FEATURES),sources=["a","b"])
        model=train(data,"python")
        self.assertEqual(model["maps"],2)
        self.assertEqual({f["map_key"] for f in model["cv"]["folds"]},{"a","b"})
        self.assertEqual(model["training_sites"],4)
        single=deepcopy(data)
        single["placements"]=single["placements"][:1]
        with self.assertRaisesRegex(ValueError,"至少需要两张"):
            train(single,"python")
