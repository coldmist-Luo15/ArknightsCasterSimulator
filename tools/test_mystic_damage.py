import unittest
from pathlib import Path
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine.mystic_damage import ordinary_damage_inputs
from arkengine.mystic_timing import storage_speed_trigger
from arkengine.opening_scene import PinnedTables
from arkengine.projectile_scene import enemy_hit_mount
from arkengine.damage import HP_EPSILON, ordinary_arts_hit
from arkengine.fixed import ONE, mul
from arkengine.volley_damage import _position_samples, _raw_f32, _talent_at_hit, _talent_distances, first_volley_damage


class MysticDamageInputsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()
        database = cls.tables.read("levels/enemydata/enemy_database.json")["enemies"]
        cls.enemy = next(e["Value"][0]["enemyData"] for e in database if e["Key"] == "enemy_1353_esabr_2")
        cls.card = dict(operator_id="char_4046_ebnhlz", elite=2, level=90, potential=6,
                        module="MSC-Y", module_ids=["uniequip_003_ebnhlz"], module_level=3)

    def profile(self, **changes):
        return ordinary_damage_inputs(self.tables, {**self.card, **changes}, self.enemy)

    def test_e2_max_stats(self):
        actual = self.profile()
        self.assertEqual(actual["attack_terms"], dict(level=1400, maximum_trust=150, potential=52, module=135))
        self.assertEqual(actual["attack"], 1737)
        self.assertEqual((actual["base_hp"], actual["base_res"], actual["overloaded_resistance_bonus"]), (6000, 0, 30))
        self.assertEqual((actual["stored_scale"], actual["isolated_scale"], actual["splash_scale"], actual["talent_radius"]),
                         (1.35, .22, .36, 1.1))
        self.assertTrue(actual["splash_excludes_original_target"])

    def test_lungmen_swordsman_receiver_uses_each_actual_pose(self):
        key = "enemy_1037_lunsbr"
        self.assertIsNotNone(enemy_hit_mount(self.tables, key))
        pose = self.tables.source["receiver_hit_pose"][key]
        self.assertEqual(pose["clips_by_facing"], {"Default": ["Attack", "Default", "Die", "Idle", "Run_Loop"]})
        self.assertEqual(pose["local_position"], [0.0, 1.600000023841858, 0.0])

    def test_potential_and_module_candidate_selection(self):
        for pot, mod_lv, attack, isolated, splash in ((1, 3, 1685, .2, .36), (4, 1, 1690, .15, 0),
                                                      (5, 2, 1714, .2, .25)):
            with self.subTest(potential=pot, level=mod_lv):
                row = self.profile(potential=pot, module_level=mod_lv)
                self.assertEqual((row["attack"], row["isolated_scale"], row["splash_scale"]), (attack, isolated, splash))
        no_equip = self.profile(elite=1, level=80, module=None, module_ids=[], module_level=None)
        self.assertEqual((no_equip["attack"], no_equip["stored_scale"], no_equip["isolated_scale"]), (1336, 1.2, 0))

    def test_ambiguous_build_stays_unresolved(self):
        self.assertEqual(self.profile(level=89)["attack_terms"]["level"], 1397)
        for change in (dict(potential=None), dict(module_level=None), dict(level=91),
                       dict(module="unknown"), dict(module_ids=["uniequip_004_ebnhlz"])):
            with self.subTest(change=change):
                self.assertEqual(self.profile(**change)["status"], "unresolved")

    def test_y_refresh_checks_both_storage_pools(self):
        card = dict(self.card, module_level=None)
        rule = storage_speed_trigger(self.tables, card)
        self.assertEqual(rule["event"], "ON_BUFF_TRIGGER")
        self.assertEqual(rule["trigger_interval_seconds"], 0.30000001192092896)
        self.assertTrue(rule["wait_first_trigger_interval"])
        self.assertEqual(rule["first_trigger_interval_seconds"], -1)
        self.assertTrue(rule["ordinary_charge_qualifies"] and rule["extra_charge_qualifies"])

    def test_isolated_and_splash_exclude_the_original_receiver(self):
        inputs = dict(isolated_scale=.2, splash_scale=.36, talent_radius=1.1)
        spawned = dict(main=dict(spawn_frame=0), other=dict(spawn_frame=1), future=dict(spawn_frame=20))
        sample = {8: dict(main=(0, 0), other=(0, 1)), 9: dict(main=(0, 0), other=(0, 1))}

        def check(deaths=None):
            return _talent_at_hit(inputs, "main", 9, 0, spawned, sample, deaths)

        self.assertEqual(check()["original_target_extra_scale"], 0)
        self.assertEqual(check()["splash_receivers_if_alive_and_targetable"], ["other"])
        self.assertEqual(check({"other": 8})["original_target_extra_scale"], .2)
        self.assertEqual(check({"other": 9})["original_target_extra_scale"], 0)
        sample[9]["other"] = (0, 2)
        self.assertEqual(check()["status"], "neighbor_presence_unresolved")
        sample[8]["other"] = (0, 2)
        self.assertEqual(check()["status"], "isolated")
        sample[8].pop("other")
        self.assertEqual(check()["status"], "neighbor_presence_unresolved")
        self.assertEqual(_talent_distances((0, 0), (0, 1.100005), 1.1)[1:], (False, True))

    def test_distant_hidden_body_and_unknown_route_have_distinct_effects_on_isolation(self):
        units = {key: dict(spawn_frame=0) for key in ("target", "other")}
        inputs = dict(isolated_scale=.2, splash_scale=.36, talent_radius=1.1)
        history = {0: [("free_motion_sample", dict(instance_id="target", row=0, col=0)),
                       ("checkpoint_begin", dict(instance_id="other", disappeared=True, position=dict(row=0, col=4)))],
                   2: [("range_motion_unresolved", dict(instance_id="other"))]}
        hidden = {}
        samples = _position_samples(history, {0, 1, 2}, hidden_samples=hidden)
        self.assertEqual(_talent_at_hit(inputs, "target", 1, 0, units, samples, hidden_samples=hidden)["status"], "isolated")
        self.assertEqual(_talent_at_hit(inputs, "target", 2, 0, units, samples, hidden_samples=hidden)["status"],
                         "neighbor_presence_unresolved")

    def splash_case(self, *, positions=(1, 1), other_active=1, hp=None, floors=None, keys=("main",),
                    other_disappeared=False,
                    neighbor_enemy=None):
        profile = self.profile(potential=2)
        card = dict(self.card, potential=2)
        spawned = {instance: dict(enemy="swordsman", spawn_frame=1) for instance in ("primary", "neighbor")}
        enemies = {"swordsman": self.enemy}
        if neighbor_enemy:
            spawned["neighbor"]["enemy"] = "neighbor"
            enemies["neighbor"] = neighbor_enemy
        history = {}
        for frame, distance in zip((8, 9), positions):
            neighbor = ("checkpoint_begin", dict(instance_id="neighbor", disappeared=True,
                        position=dict(row=0,col=distance))) if other_disappeared else (
                        "free_motion_sample", dict(instance_id="neighbor", row=0, col=distance, active_ticks=other_active))
            history[frame] = [("free_motion_sample", dict(instance_id="primary", row=0, col=0, active_ticks=1)), neighbor]
        shots = [dict(key=profile[key+"_projectile"], arrivals=[dict(frame=9, receiver_sample_lag=0, stop="ordinary_reach")])
                 for key in keys]
        result = first_volley_damage(self.tables, SimpleNamespace(enemies=enemies), card, spawned,
            dict(status="conditional_projectile_reach", scenarios=[
                dict(launch_frame=5, target="primary", face="front", x_sign=1, shots=shots)]), 10,
            history=history, receiver_hp_bounds=hp, receiver_hp_floors=floors)
        return result["scenarios"][0]["resistance_cases"][0]

    def test_disappeared_living_neighbor_prevents_isolation_without_taking_splash(self):
        near = self.splash_case(other_disappeared=True)
        visible = self.splash_case()
        far = self.splash_case(positions=(2,2), other_disappeared=True)
        for case, isolated, receivers in ((near,False,[]),(visible,False,["neighbor"]),(far,True,[])):
            self.assertTrue(case["receiver_lower_coverage_complete"])
            frame, = case["frames"]
            packet, = frame["attachment_packets"]
            self.assertEqual((packet["isolated"],packet["splash_receivers"]),(isolated,receivers))
            self.assertEqual({r["instance"] for r in case["receiver_updates"] if r["kind"]=="splash"},set(receivers))
        self.assertEqual(near["frames"][0]["hp_upper_after_q32"],visible["frames"][0]["hp_upper_after_q32"])
        self.assertGreater(near["frames"][0]["hp_upper_after_q32"],far["frames"][0]["hp_upper_after_q32"])

    def test_splash_uses_receiver_resistance_and_carried_hp(self):
        hp = dict(primary={0: 4000*ONE, 30: 4000*ONE}, neighbor={0: 2000*ONE, 30: 1800*ONE})
        case = self.splash_case(hp=hp, floors=hp)
        splash = [r for r in case["receiver_updates"] if r["kind"] == "splash"]
        self.assertTrue(case["receiver_lower_coverage_complete"])
        self.assertEqual([(r["instance"], r["resistance"], r["frame"], r["guaranteed_packets"]) for r in splash],
                         [("neighbor", 0, 9, 1), ("neighbor", 30, 9, 1)])
        for row, expected in zip(splash, (1393.4, 1375.38)):
            self.assertAlmostEqual(row["hp_upper_after_q32"]/ONE, expected, places=4)
            self.assertEqual(row["hp_lower_after_q32"], row["hp_upper_after_q32"])
            self.assertEqual(row["coverage"], "all_feasible_within_case")
        main, = [r for r in case["receiver_updates"] if r["kind"] == "primary"]
        self.assertEqual(main["hp_lower_after_q32"], main["hp_upper_after_q32"])
        self.assertAlmostEqual(main["hp_upper_after_q32"]/ONE, 2315, places=4)

        database = self.tables.read("levels/enemydata/enemy_database.json")["enemies"]
        for key in ("enemy_1002_nsabr", "enemy_1037_lunsbr", "enemy_1007_slime_3", "enemy_1005_yokai"):
            with self.subTest(prefab=key):
                neighbor = next(e["Value"][0]["enemyData"] for e in database if e["Key"] == key)
                case = self.splash_case(neighbor_enemy=neighbor)
                hit, = (row for row in case["receiver_updates"] if row["kind"] == "splash")
                self.assertEqual(hit["hp_lower_after_q32"], hit["hp_upper_after_q32"])
                self.assertLess(hit["hp_upper_after_q32"], neighbor["attributes"]["maxHp"]["m_value"] * ONE)

    def test_uncertain_secondary_keeps_upper_and_receives_a_conservative_floor(self):
        for opts in (dict(positions=(1, 2)), dict(other_active=0), dict(hp={})):
            with self.subTest(opts=opts):
                case = self.splash_case(**opts)
                self.assertFalse(any(r["kind"] == "splash" for r in case["receiver_updates"]))
                self.assertTrue(any(r["instance"] == "neighbor" for r in case["receiver_lower_updates"]))
        far = self.splash_case(positions=(2, 2))
        self.assertEqual([r["instance"] for r in far["receiver_lower_updates"]], ["primary"])

    def test_possible_early_primary_death_does_not_emit_all_splash_packets(self):
        hp = dict(primary={0: 3200*ONE, 30: 3200*ONE}, neighbor={0: 6000*ONE, 30: 6000*ONE})
        floors = dict(hp, primary={0: 3190*ONE, 30: 3190*ONE})
        case = self.splash_case(hp=hp, floors=floors, keys=("main", "stored", "stored"))
        self.assertLessEqual(case["frames"][0]["hp_upper_after_q32"], HP_EPSILON)
        self.assertEqual([r["guaranteed_packets"] for r in case["receiver_updates"] if r["kind"] == "splash"], [1, 1])

    def test_vesper_splash_rechecks_life_before_each_same_frame_packet(self):
        profile = self.profile(potential=2)
        primary = {0: 6000*ONE, 30: 6000*ONE}
        for neighbor_hp, expected in ((400, [False, True]), (2000, [False, False])):
            hp = dict(primary=primary, neighbor={0: neighbor_hp*ONE, 30: neighbor_hp*ONE})
            case = self.splash_case(hp=hp, floors=hp, keys=("main", "stored"))
            row, = case["frames"]
            self.assertEqual([p["key"] for p in row["attachment_packets"]],
                             [profile["stored_projectile"], profile["main_projectile"]])
            self.assertEqual([p["isolated"] for p in row["attachment_packets"]], expected)
            self.assertEqual(row["hp_lower_after_q32"], row["hp_upper_after_q32"])
        self.assertAlmostEqual(row["hp_upper_after"], 6000 - 1685 * (1 + profile["stored_scale"]), places=3)

    def test_vesper_attachment_runs_before_lethal_direct_hit(self):
        hp = dict(primary={0: 3200*ONE, 30: 3200*ONE}, neighbor={0: 6000*ONE, 30: 6000*ONE})
        case = self.splash_case(hp=hp, floors=hp, keys=("main", "stored", "stored"))
        self.assertEqual(case["not_alive_by_frame"], 9)
        self.assertEqual([p["splash_receivers"] for p in case["frames"][0]["attachment_packets"]],
                         [["neighbor"], ["neighbor"]])
        self.assertEqual([r["guaranteed_packets"] for r in case["receiver_updates"] if r["kind"] == "splash"], [2, 2])

    def test_mode_changes_observe_hit_tick_attack_and_retain_launch_charge_scale(self):
        card = dict(self.card, potential=2, skill_id="skchr_ebnhlz_3", skill_level=10)
        database = self.tables.read("levels/enemydata/enemy_database.json")["enemies"]
        elite = next(e["Value"][0]["enemyData"] for e in database if e["Key"] == "enemy_1357_erob_2")
        scene = SimpleNamespace(enemies={"elite":elite})
        profiles = {m:ordinary_damage_inputs(self.tables, card, elite, mode=m) for m in ("S3", "Default")}
        self.assertEqual(profiles["S3"]["attack_q32"], 11941082652160)
        self.assertEqual(profiles["S3"]["extra_scale"], 1.8899999856948853)
        for launch, after in (("Default","S3"),("S3","Default")):
            source = profiles[launch]
            shots = [dict(key=source["extra_projectile"], arrivals=[dict(frame=f, receiver_sample_lag=0,
                                                                         stop="ordinary_reach")]) for f in (8,9)]
            branch = dict(launch_frame=5, mode=launch, target="elite", face="front", x_sign=1, shots=shots)
            history = {7:[("free_motion_sample", dict(instance_id="elite", row=0, col=0, active_ticks=2))]}
            report = first_volley_damage(self.tables, scene, card, {"elite":dict(enemy="elite",spawn_frame=0)},
                                         dict(status="conditional_projectile_reach", scenarios=[branch]), 12,
                                         history=history, source_mode_by_impact_frame={9:after})
            case = report["scenarios"][0]["resistance_cases"][0]
            hp = source["base_hp"] * ONE
            for frame, mode in zip(case["frames"], (launch, after)):
                for scale in (source["extra_scale"], source["isolated_scale"]):
                    hp = ordinary_arts_hit(attack_raw=mul(profiles[mode]["attack_q32"], _raw_f32(scale)),
                        resistance_raw=_raw_f32(case["resistance"]), hp_raw=hp).hp_after_raw
                self.assertEqual(frame["source_attack_mode"], mode)
                self.assertEqual(frame["hp_upper_after_q32"], hp)
                self.assertEqual(frame["hp_lower_after_q32"], hp)


if __name__ == "__main__":
    unittest.main()
