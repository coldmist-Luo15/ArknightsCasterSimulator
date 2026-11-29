import sys
from pathlib import Path
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine.fixed import ONE
from arkengine.health_bounds import HealthBounds, ordinary_enemy_finishes, ordinary_life_points
from arkengine.opening_scene import PinnedTables, load_opening_scene


class HealthBoundTests(unittest.TestCase):
    def test_shatter_and_isolated_surviving_projectile_target(self):
        from arkengine.damage import ordinary_arts_hit
        from arkengine.lin_active import apply_joint_lin_attack
        enemy = dict(attributes={k: dict(m_defined=True, m_value=v) for k,v in
                                 (("maxHp", 100), ("magicResistance", 0))}, talentBlackboard=[])
        scene = SimpleNamespace(enemies={"enemy": enemy})
        spawned = {key: dict(enemy="enemy") for key in ("axe", "bomber")}
        base = dict(impact_frame=20, start_frame=20, source="shatter",
                    unlocated_possible_targets=[], persistent_device_targets=[])
        for status, receiver, expect in (("isolated", "bomber", None),
                                         ("isolated", "axe", "lin_shatter_and_projectile_object_order"),
                                         ("uncertain", "bomber", "lin_shatter_and_projectile_object_order")):
            hp = HealthBounds(scene, spawned)
            row = dict(frame=20, hp_upper_after_q32=80*ONE, hp_lower_after_q32=80*ONE,
                       hit_talent=dict(status=status))
            case = dict(resistance=0, frames=[row], receiver_lower_coverage_complete=True,
                        receiver_lower_updates=[dict(instance="axe", resistance=0, **row)])
            hp.apply(dict(scenarios=[dict(target="axe", resistance_cases=[case])]), release_frame=17)
            result, reason = apply_joint_lin_attack(hp, scene, spawned, {}, None, None,
                dict(shatter_attack_q32=10*ONE), dict(base, selected_if_eligible=[receiver]))
            self.assertEqual(reason, expect)
            if expect is None:
                hit = ordinary_arts_hit(attack_raw=10*ONE, resistance_raw=0, hp_raw=100*ONE)
                self.assertEqual(result["bomber"]["after_q32"], [hit.hp_after_raw]*2)
                self.assertEqual(hp.floor_at("axe",20), 80*ONE)
                aura = SimpleNamespace(sources={"bomber"})
                _, failure = apply_joint_lin_attack(hp, scene, spawned, {}, aura, None,
                    dict(shatter_attack_q32=10*ONE), dict(base, selected_if_eligible=["bomber"]))
                self.assertEqual(failure, "lin_shatter_and_projectile_object_order")

    def test_registered_cv_axe_bombardier_and_flying_aura_have_normal_finish(self):
        scene = load_opening_scene(stage_id="act28side_ex07", tables=PinnedTables())
        ids = ("enemy_1355_mrfly_2","enemy_1357_erob_2","enemy_1359_ekulsr_2")
        born = {key:dict(enemy=key, scheduler_regular_enemy=True) for key in ids}
        hp = HealthBounds(scene,born)
        for key in ids:
            hp.history[key] = hp.lower_history[key] = {20:0}
        ends = ordinary_enemy_finishes(scene,born,hp,{},20)
        self.assertEqual({r["instance"] for r in ends["finishes"]},set(ids))
        self.assertEqual(ends["confirmed_kills"],3)

    def test_sparse_splash_and_damage_that_has_not_yet_landed(self):
        enemy = dict(attributes={name: dict(m_defined=True, m_value=value) for name,value
                                 in (("maxHp", 100), ("magicResistance", 0))},
                     talentBlackboard=[dict(key="over_energy.magic_resistance", value=30)])
        bounds = HealthBounds(SimpleNamespace(enemies={"type": enemy}), {k: {"enemy":"type"} for k in ("a","b")})
        def cases(res, death, splash):
            return dict(resistance=res, not_alive_by_frame=death,
                        frames=[dict(frame=death, hp_upper_after_q32=0)],
                        receiver_updates=[dict(instance="b", frame=10, resistance=r,
                                               hp_upper_after_q32=50*ONE, coverage="all_feasible_within_case")
                                          for r in splash])
        report = dict(scenarios=[dict(target="a", launch_frame=5, resistance_cases=[
            cases(0,10,[0,30]),cases(30,12,[0])])])
        bounds.apply(report, release_frame=5)
        self.assertEqual(bounds.before(10), {})
        self.assertNotIn("b", bounds.before(13))
        self.assertEqual(bounds.dead_by(12), {})
        self.assertEqual(bounds.dead_by(13), {"a":12})
        report["scenarios"][0]["resistance_cases"][1] = cases(30,12,[0,30])
        bounds.apply(report, release_frame=5)
        self.assertEqual(bounds.before(11)["b"], {0:50*ONE,30:50*ONE})

    def test_lower_bounds_include_possible_splash_and_persist_across_releases(self):
        enemy = dict(attributes={key: dict(m_defined=True, m_value=value)
                                 for key, value in (("maxHp", 100), ("magicResistance", 0))},
                     talentBlackboard=[])
        bounds = HealthBounds(SimpleNamespace(enemies={"type": enemy}), {k: {"enemy":"type"} for k in ("a","b")})
        def branch(floor):
            return dict(resistance=0, frames=[dict(frame=12, hp_upper_after_q32=50*ONE)],
                        receiver_lower_coverage_complete=True, receiver_lower_updates=[
                            dict(instance="a", resistance=0, frame=12, hp_lower_after_q32=40*ONE),
                            dict(instance="b", resistance=0, frame=12, hp_lower_after_q32=floor*ONE)])
        report = dict(scenarios=[dict(target="a", launch_frame=5, resistance_cases=[branch(10),branch(90)])])
        bounds.apply(report, release_frame=5)
        self.assertEqual(bounds.floors_before(12)["b"], {0:100*ONE})
        self.assertEqual(bounds.floors_before(13)["b"], {0:10*ONE})
        self.assertNotIn("b", bounds.before(13))
        self.assertEqual(bounds.last_projected_impact, 12)
        bounds.apply({"scenarios":[]}, release_frame=20)
        self.assertEqual(bounds.floor_at("b", 19), 10*ONE)
        self.assertEqual(bounds.floor_at("b", 20), 0)

    def test_finish_deadline_cannot_pass_an_exit_or_an_unreviewed_spawn(self):
        enemy = dict(attributes={k:dict(m_defined=True, m_value=v)
                                 for k,v in (("maxHp",100), ("magicResistance",0))},
                     talentBlackboard=[], prefabKey=dict(m_defined=True, m_value="enemy_1353_esabr_2"),
                     skills=None, notCountInTotal=dict(m_value=False))
        scene = SimpleNamespace(enemies={"sword":enemy})
        spawned = {key:dict(enemy="sword", scheduler_regular_enemy=key!="summon") for key in ("a","b","summon")}
        bounds = HealthBounds(scene, spawned)
        for key in spawned:
            bounds.history[key] = {12:0}
            bounds.lower_history[key] = {10:0}
        self.assertEqual(ordinary_enemy_finishes(scene, spawned, bounds, {}, 11)["confirmed_kills"], 0)
        result = ordinary_enemy_finishes(scene, spawned, bounds, {"b":12}, 15)
        self.assertEqual(result["confirmed_kills"], 1)
        self.assertEqual((result["finishes"][0]["first_possible_frame"], result["finishes"][0]["finished_by_frame"]), (10,12))
        self.assertEqual({r["instance"] for r in result["unresolved"]}, {"b","summon"})

    def test_only_covered_survivors_count_as_escapes(self):
        enemy = dict(attributes={k:dict(m_defined=True, m_value=v) for k,v in (("maxHp",100), ("magicResistance",0))},
                     talentBlackboard=[], prefabKey=dict(m_defined=True, m_value="enemy_1353_esabr_2"),
                     skills=None, notCountInTotal=dict(m_value=False), lifePointReduce=dict(m_defined=True,m_value=1))
        scene = SimpleNamespace(enemies={"sword":enemy})
        spawned = {k:dict(enemy="sword", scheduler_regular_enemy=True) for k in ("killed","escapes","either")}
        hp = HealthBounds(scene, spawned)
        hp.history["killed"] = {9:0}
        hp.lower_history["killed"] = {8:0}
        hp.lower_history["either"] = {12:0}
        reached = {"killed":10, "escapes":11, "either":14}
        geometry = ordinary_enemy_finishes(scene,spawned,hp,reached,15)
        self.assertFalse(geometry["exits"])
        self.assertIsNone(ordinary_life_points(3,[geometry],15))
        case = ordinary_enemy_finishes(scene,spawned,hp,reached,15,covered_exits=True)
        self.assertEqual((case["confirmed_kills"],case["confirmed_misses"]), (1,1))
        self.assertEqual([e["scheduler_release_window"] for e in case["exits"]], [[11,11],[12,14]])
        result = ordinary_life_points(3,[case],15)
        self.assertEqual((result["life_min"],result["life_max"],result["through_frame"]), (1,2,15))
