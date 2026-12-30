"""Load, trigger and settle Morpheus through the public CN V080 stage entry."""
import json
from copy import deepcopy
from pathlib import Path
import unittest

from arkengine.caster_catalog import MORPHEUS, resolve_caster_loadout
from arkengine.caster_stage import run_caster_stage
from arkengine.elemental_casters import _board
from arkengine.fixed import ONE
from arkengine.opening_scene import load_opening_scene
from arkengine.v080_tables import V080Tables


KALTON = "token_10073_morphs_ghost#"


def scenario(slot):
    buttons = (750, 930, 1350, 1800, 2250, 2670) if slot == 1 else (850, 3200)
    return dict(stage_id="main_04-02", squad=[dict(operator="莫菲丝", skill=slot)],
                clock=dict(fragment_start_frame=490, cost_input_order="cost_before_input", spawn_schedule="native_wave"),
                movement=dict(first_born_tick_delay_frames=1), battle_random_seed=0,
                actions=[dict(operator_id=MORPHEUS, frame=370, row=2, col=2, direction="RIGHT"),
                         *(dict(operator_id=MORPHEUS, frame=f, kind="skill") for f in buttons)])


def events(report, kind):
    return [e for e in report["events"] if e["kind"] == kind]


def first_volley(positions, seed=0):
    # Keep unblocked 4-2 Sarkaz swordsmen at known distances for a single S3 volley.
    tables = V080Tables()
    request = scenario(3)
    request.update(squad=[dict(operator_id=MORPHEUS, skill=3)],
                   actions=request["actions"][:2], end_frame=950, enemy_target_flags=[], battle_random_seed=seed)
    level = load_opening_scene(stage_id=request["stage_id"], tables=tables).level
    wave = level["waves"][0]
    fragment = wave["fragments"][0]
    route, action = level["routes"][0], fragment["actions"][0]
    level["waves"], wave["fragments"] = [wave], [fragment]
    level["routes"], fragment["actions"] = [], []
    for i, (row, col) in enumerate(positions):
        path = deepcopy(route)
        path["startPosition"] = dict(row=row, col=col)
        path["checkpoints"].insert(0, dict(route["checkpoints"][0], type="WAIT_FOR_SECONDS", time=12,
                                           position=dict(row=0,col=0)))
        level["routes"].append(path)
        fragment["actions"].append(dict(action, key="enemy_1010_demon", routeIndex=i, count=1, preDelay=13))
        request["enemy_target_flags"].append(dict(target=f"w0-f0-a{i}-n0", flag="BLOCK_FREE", start_frame=0, end_frame=950))
    return run_caster_stage(tables, request)


class MorpheusStage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = V080Tables()

    def test_ordinary_70_seconds_from_the_successful_withdrawal(self):
        q = json.loads((Path(__file__).resolve().parents[1] / "examples/1-9-morphs-s3.json").read_bytes())
        first = q["actions"][0]
        card = resolve_caster_loadout(self.tables, MORPHEUS, 3)
        self.assertEqual(card["panel_attributes"]["respawnTime"], 70)
        for withdraw, deploy, accepted in ((400, 2499, False), (400, 2500, False),
                                           (400, 2501, True), (400, 2502, True),
                                           (401, 2501, False), (401, 2502, True),
                                           (402, 2502, False), (402, 2503, True)):
            with self.subTest(withdraw=withdraw, deploy=deploy):
                actions = [first, dict(kind="withdraw", operator_id=MORPHEUS, frame=withdraw), dict(first, frame=deploy)]
                r = run_caster_stage(self.tables, dict(q, actions=actions))
                self.assertEqual([e["frame"] for e in events(r, "withdraw")], [withdraw])
                self.assertEqual([e["frame"] for e in events(r, "deployed")], [365, deploy] if accepted else [365])
                self.assertEqual([(e["frame"], e["reason"]) for e in events(r, "deploy_rejected")],
                                 [] if accepted else [(deploy, "redeploy_cooldown")])
                self.assertEqual(r["stop"], "stage_defeat")
                self.assertGreater(r["through_frame"], deploy)

    def test_talents_and_loadouts(self):
        default = resolve_caster_loadout(self.tables, "莫菲斯", 3)
        self.assertEqual((default["elite"], default["level"], default["potential"], default["skill_level"],
                          default["module"], default["module_level"], default["panel_attributes"]["atk"]),
                         (2, 90, 6, 10, "uniequip_002_morphs", 3, 822))
        self.assertIsNone(resolve_caster_loadout(self.tables, MORPHEUS, 3, "无模组")["module"])
        self.assertIsNone(resolve_caster_loadout(self.tables, MORPHEUS, 3, elite=2, level=59)["module"])
        for elite, slot, cap, max_rank in ((0, 1, 2, 4), (1, 2, 3, 7), (2, 3, 4, 10)):
            card = resolve_caster_loadout(self.tables, MORPHEUS, slot, elite=elite, potential=1)
            self.assertEqual(card["skill_level"], max_rank)
            self.assertEqual(_board(card, 0, "1")["max_token_cnt"], cap)
            self.assertAlmostEqual(_board(card, 0, "1")["spawn_prob"], (.40, .50, .60)[elite])
            self.assertEqual(bool(_board(card, 1, "2")), elite == 2)
        for level, per_stack in ((1, .8), (2, .9), (3, 1.)):
            card = resolve_caster_loadout(self.tables, MORPHEUS, 3, "SOC-X", module_level=level, potential=1)
            self.assertAlmostEqual(_board(card, 1, "2")["pen_per_stack"], per_stack)

    def test_three_skills_continue_through_settlement(self):
        kinds = {1: ("morphs_s1_hit", "morphs_token_hit", "kalton_crash_tick"),
                 2: ("morphs_sleep", "nightmare_start", "nightmare_end", "kalton_stacked"),
                 3: ("morphs_s3_direct", "morphs_s3_splash", "kalton_guard", "kalton_crash_tick")}
        for slot, expected in kinds.items():
            with self.subTest(skill=slot):
                r = run_caster_stage(self.tables, scenario(slot))
                self.assertIn("V080", r["source"]["version_label"])
                self.assertEqual((r["module"], r["module_level"]), ("uniequip_002_morphs", 3))
                self.assertTrue(all(events(r, name) for name in (*expected, "kalton_spawn", "kalton_hit", "morphs_skill_effect")))
                self.assertEqual((r["stop"], r["remaining_life"]), ("stage_defeat", 0))
                self.assertGreater(r["through_frame"], events(r, "morphs_skill_end")[0]["frame"])
                for kind in ("morphs_skill_start", "morphs_skill_effect", "morphs_skill_end", "skill_rejected"):
                    self.assertTrue(all(e["operator_id"] == MORPHEUS for e in events(r, kind)))
                if slot == 1:
                    self.assertTrue(any(e["stacks"] > 0 for e in events(r, "morphs_s1_charge")))
                if slot == 2:
                    starts = events(r, "morphs_attack_start")
                    self.assertEqual([e["frame"] for e in starts if e["mode"] == 0][:3], [663, 711, 759])
                    self.assertEqual([e["frame"] for e in starts if e["mode"] == 2 and 1839 <= e["frame"] <= 1866],
                                     [1839, 1866])
                    self.assertEqual([e["frame"] for e in events(r, "kalton_hit")
                                      if e["source"] == KALTON+"3" and 2070 <= e["frame"] <= 2130],
                                     [2070, 2100, 2130])
                    target = "w0-f0-a3-n0"
                    attack = next(e for e in events(r, "morphs_attack_start") if target in e["targets"])
                    sleep = next(e for e in events(r, "morphs_sleep") if e["target"] == target)
                    dream = next(e for e in events(r, "nightmare_start") if e["target"] == target)
                    spawn = next(e for e in events(r, "kalton_spawn") if e["reason"] == "nightmare")
                    self.assertEqual((attack["frame"], attack["outside_blockers"][target]), (1644, KALTON+"3"))
                    self.assertEqual((sleep["frame"], sleep["source"], dream["frame"]), (1658, MORPHEUS, 1659))
                    self.assertEqual((spawn["frame"], dream["preferred"], spawn["position"]), (1662, (1,1), (1,1)))
                if slot == 3:
                    self.assertEqual([e["frame"] for e in events(r, "morphs_attack_start")
                                      if e["mode"] == 3 and 1647 <= e["frame"] <= 1695], [1647, 1695])
                    self.assertTrue(any(e["penetration_stacks"] > 0 for e in events(r, "morphs_s3_direct")))
                    opening = [e for e in events(r, "kalton_spawn") if e["reason"] == "s3_start"][:4]
                    self.assertEqual([(e["position"], e["tile_rule"]) for e in opening],
                                     [((1,3), "enemy_tile"), ((1,4), "nearest_enemy"),
                                      ((1,2), "nearest_enemy"), ((3,3), "nearest_enemy")])
                    self.assertTrue(any(e["source"] == MORPHEUS and e["trigger"] == "layer_lost"
                                        and e["rebirth"] and e["preferred"] is None for e in events(r, "kalton_summon_roll")))
                    guards = {(e["frame"], e["servant"]) for e in events(r, "kalton_guard")}
                    self.assertTrue(any((e["frame"], e["servant"]) in guards for e in events(r, "kalton_crash")))

    def test_global_sleep_wake_and_extra_tile(self):
        target = "w0-f0-a1-n0"
        # One frame of walking determines whether the stopped enemy is still on the red box.
        for frame, preferred, position, rule in ((1065, (1,0), (3,2), "random_tile"),
                                                  (1066, (1,1), (1,1), "queued_tile")):
            with self.subTest(sleep_frame=frame):
                r = scenario(2)
                r["actions"] = r["actions"][:2]
                r.update(end_frame=1120, enemy_target_flags=[
                    dict(target=target, flag="SLEEPING", start_frame=frame, end_frame=1100)],
                    ally_arts_hits=[dict(frame=1072, source="队友", target=target, attack=1200, can_hit_sleeping=True)])
                report = run_caster_stage(self.tables, r)
                dream, = events(report, "nightmare_start")
                spawn, = (e for e in events(report, "kalton_spawn") if e["reason"] == "nightmare")
                self.assertEqual((dream["preferred"], spawn["preferred"], spawn["position"], spawn["tile_rule"]),
                                 (preferred, preferred, position, rule))
                wake, = events(report, "nightmare_end")
                blast, = events(report, "nightmare_burst_hit")
                self.assertEqual((wake["reason"], wake["frame"], blast["frame"], blast["target"], report["through_frame"]),
                                 ("damage_threshold", 1072, 1073, target, 1120))

    def test_two_outside_kaltons_relay_the_owner_attack(self):
        r = scenario(2)
        r["actions"] = r["actions"][:2]
        r["actions"][0]["col"] = 5  # Facing right; both summons will be to her left.
        seed, target = "w0-f0-a1-n0", "w0-f0-a3-n0"
        r.update(end_frame=1900, enemy_target_flags=[
            dict(target=seed, flag="SLEEPING", start_frame=1126, end_frame=1161)])
        report = run_caster_stage(self.tables, r)
        spawns = [e for e in events(report, "kalton_spawn") if e["reason"] == "nightmare"]
        first, second = spawns[:2]
        self.assertEqual([(e["position"], e["tile_rule"]) for e in (first, second)],
                         [((1,2), "queued_tile"), ((1,1), "queued_tile")])
        self.assertEqual([e["preferred"] for e in events(report, "nightmare_start")[:2]], [(1,2), (1,1)])
        outside = [e for e in events(report, "morphs_attack_start") if target in e["outside_blockers"]]
        holders = [e["outside_blockers"][target] for e in outside]
        self.assertEqual((holders[0], holders[-1]), (first["servant"], second["servant"]))
        hits = [e["frame"] for e in events(report, "morphs_hit") if e["target"] == target]
        self.assertGreater(hits[0], outside[0]["frame"])
        self.assertGreater(hits[-1], outside[-1]["frame"])
        sleep = next(e for e in events(report, "morphs_sleep") if e["target"] == target)
        self.assertEqual((sleep["source"], sleep["frame"], second["frame"]), (first["servant"], 1685, 1689))
        self.assertEqual(report["through_frame"], 1900)

    def test_independent_s3_rolls_on_death_and_loss_of_one_layer(self):
        r = scenario(3)
        r["actions"] = r["actions"][:2]
        hits = [(876+i, i+1) for i in range(5)] + [(907,12), (908,12), (909,8), (910,8), (911,13)]
        r.update(battle_random_seed=4, end_frame=1000, incoming_hits=[
            dict(frame=f, holder=KALTON+str(n), source="敌方", damage_type="PHYSICAL", incoming_after_defense=9999)
            for f,n in hits])
        report = run_caster_stage(self.tables, r)
        rolls = events(report, "kalton_summon_roll")
        enemy = {e["frame"]: e for e in rolls if e["source"] == "敌方"}
        self.assertEqual(set(enemy), {f for f,n in hits})
        for e in enemy.values():
            self.assertAlmostEqual(e["rebirth_probability"], .68)
            self.assertEqual(e["extra_probability"], .25)
        self.assertEqual({(e["rebirth"], e["extra"]) for e in enemy.values() if e["trigger"] == "defeated"},
                         {(False,False), (False,True), (True,False), (True,True)})
        own = [e for e in rolls if e["source"] == MORPHEUS]
        self.assertTrue(all(e["rebirth_probability"] == 1 and e["rebirth"] for e in own))
        self.assertEqual({e["extra"] for e in own}, {False, True})
        for lost, death in ((907,908), (909,910)):
            self.assertEqual(enemy[lost]["servant"], enemy[death]["servant"])
            self.assertEqual((enemy[lost]["trigger"], enemy[lost]["preferred"]), ("layer_lost", None))
            self.assertEqual(enemy[death]["trigger"], "defeated")
            self.assertIsNotNone(enemy[death]["preferred"])
        self.assertEqual([e["hp_q32"] for e in events(report, "kalton_guard")], [1800*ONE, 1800*ONE])
        self.assertFalse(enemy[907]["rebirth"])
        self.assertTrue(enemy[909]["rebirth"])
        self.assertFalse(any(e["frame"] in (903, 906) for e in rolls))  # Gaining a layer causes no roll.
        spawns = {e["frame"]: e for e in events(report, "kalton_spawn")}
        self.assertEqual((spawns[882]["reason"], spawns[882]["position"]), ("s3_extra", enemy[877]["preferred"]))
        self.assertEqual((spawns[900]["reason"], spawns[900]["preferred"]), ("s3_extra", None))
        self.assertEqual(report["through_frame"], 1000)

    def test_s3_cross_splash_per_projectile(self):
        for positions, splash_count in ((((1,3),), 0), (((1,3),(1,4)), 1), (((1,2),(3,5)), 0)):
            with self.subTest(positions=positions):
                result = first_volley(positions)
                primaries = [e["primary"] for e in events(result, "morphs_s3_impact")]
                self.assertEqual(len(set(primaries)), len(positions))
                direct = events(result, "morphs_s3_direct")
                splash = events(result, "morphs_s3_splash")
                for key in primaries:
                    main_hit, = (e for e in direct if e["target"] == key)
                    other_hits = [e for e in splash if e["target"] == key]
                    self.assertAlmostEqual(main_hit["attack_q32"]/ONE, 4915.56, places=2)
                    self.assertEqual(len(other_hits), splash_count)
                    if other_hits:
                        self.assertAlmostEqual(other_hits[0]["attack_q32"]/ONE, 2244.06, places=2)
                        self.assertAlmostEqual((main_hit["damage_q32"]+other_hits[0]["damage_q32"])/ONE, 3579.81, places=2)
                self.assertEqual(result["through_frame"], 950)

    def test_crash_target_flight_ticks_and_overlapping_hits(self):
        # The wait now really holds all three recipients at their initial tiles.
        result = first_volley(((1,3),(1,4),(2,3)), seed=3)
        collateral, other, single_dot = (f"w0-f0-a{i}-n0" for i in range(3))
        primaries = [e["primary"] for e in events(result, "morphs_s3_impact")]
        self.assertCountEqual(primaries, [single_dot, other])
        splash = [e for e in events(result, "morphs_s3_splash") if e["target"] == collateral]
        self.assertEqual(len(splash), 2)
        self.assertAlmostEqual(sum(e["attack_q32"] for e in splash)/ONE, 4488.12, places=2)
        launches = {e["servant"]: e for e in events(result, "kalton_crash")}
        impacts = events(result, "kalton_crash_impact")
        self.assertCountEqual(launches.keys(), [e["servant"] for e in impacts])
        for hit in impacts:
            launch = launches[hit["servant"]]
            self.assertEqual(launch["target"], hit["target"])
            self.assertGreater(hit["frame"], launch["frame"])
            self.assertEqual(hit["expires"] - hit["frame"], 16)
        first, second = [e for e in impacts if e["target"] == collateral]
        self.assertEqual((first["frame"], second["frame"], second["active_expires"], second["instances"]),
                         (919, 932, 935, 2))
        ticks = events(result, "kalton_crash_tick")
        def tick_frames(target):
            return [e["frame"] for e in ticks if e["target"] == target]
        self.assertEqual(tick_frames(single_dot), [925, 928, 931, 934, 937])
        self.assertEqual(tick_frames(collateral), [922, 925, 928, 931, 934, 937, 940, 943, 946])
        self.assertEqual([e["penetration_stacks"] for e in ticks if e["target"] == single_dot], list(range(5)))
        self.assertTrue(all(e["source"] == MORPHEUS and e["damage_q32"] > 0 for e in ticks))
        self.assertEqual(result["through_frame"], 950)

    def test_crash_hits_one_or_three_frames_apart(self):
        cases = (
            (((1,3),(1,4),(2,3)), 5, 1, [921,922], [924,927,930,933,936]),
            (((1,3),(2,3),(2,4)), 13, 2, [922,925], [925,928,931,934,937,940]),
            (((1,3),(1,4),(2,3)), 19, 2, [913,925], [916,919,922,925,928,931,934,937,940]),
        )
        for positions, seed, index, arrivals, ticks in cases:
            with self.subTest(arrivals=arrivals):
                result = first_volley(positions, seed)
                target = f"w0-f0-a{index}-n0"
                impacts = [e for e in events(result, "kalton_crash_impact") if e["target"] == target]
                self.assertEqual([e["frame"] for e in impacts], arrivals)
                self.assertEqual(impacts[1]["active_expires"], arrivals[0] + 16)
                self.assertEqual(impacts[1]["expires"], arrivals[1] + 16)
                self.assertEqual([e["frame"] for e in events(result, "kalton_crash_tick") if e["target"] == target], ticks)
                self.assertEqual(result["through_frame"], 950)

    def test_damage_transfer_overlap_and_withdraw(self):
        r = scenario(3)
        r["squad"].append(dict(operator_id="char_123_fang", skill=1))
        r["actions"] = r["actions"][:2] + [
            dict(operator_id="char_123_fang", frame=905, row=1, col=3, direction="RIGHT"),
            dict(operator_id=MORPHEUS, kind="servant_withdraw", frame=912, row=3, col=5),
            dict(operator_id=MORPHEUS, kind="withdraw", frame=1000)]
        r.update(end_frame=1110, incoming_hits=[dict(frame=f, holder=MORPHEUS, source="敌方", damage_type=t,
                 incoming_after_defense=a) for f,t,a in ((878,"MAGICAL",500),(879,"PHYSICAL",100),(880,"REAL",75))])
        report = run_caster_stage(self.tables, r)
        self.assertEqual([e["frame"] for e in events(report, "morphs_transfer")], [878,879])
        self.assertEqual([round(e["damage_q32"]/ONE) for e in events(report, "incoming_hit")], [50,10,75])
        self.assertTrue(any(e["frame"] == 905 and e["reason"] == "overlap" and e["stacked"]
                            for e in events(report, "kalton_leave")))
        self.assertTrue(any(e["frame"] == 912 and e["reason"] == "manual" for e in events(report, "kalton_leave")))
        self.assertTrue(any(e["frame"] == 1000 and e["reason"] == "host_left" for e in events(report, "kalton_leave")))
        rolls = events(report, "kalton_summon_roll")
        self.assertEqual([e["layer"] for e in rolls if e["frame"] == 905 and e["trigger"] == "overlap"], [1, 2])
        self.assertFalse(any(e["frame"] in (912, 1000) for e in rolls))
        self.assertEqual(report["through_frame"], 1110)

    def test_second_stage_finishes_after_second_skill(self):
        path = Path(__file__).resolve().parents[1] / "examples/1-9-morphs-s3.json"
        result = run_caster_stage(self.tables, json.loads(path.read_bytes()))
        self.assertEqual(len(events(result, "morphs_skill_end")), 2)
        self.assertEqual((result["through_frame"], result["remaining_life"], result["battle_outcome"]["projected_stars"]),
                         (6186, 3, [2]))
        self.assertGreater(result["through_frame"], events(result, "morphs_skill_end")[-1]["frame"])


if __name__ == "__main__":
    unittest.main()
