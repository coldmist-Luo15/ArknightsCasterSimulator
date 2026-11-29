import unittest

from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.damage import ordinary_arts_hit
from arkengine.enemy_elements import EnemyElements, run_enemy_elements
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables


class LogosCurseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()
        cls.logos = resolve_caster_loadout(cls.tables, "逻各斯", 2, "Y")

    @staticmethod
    def damage(attack, res):
        return ordinary_arts_hit(attack_raw=attack*ONE, resistance_raw=res*ONE,
                                 hp_raw=10000*ONE).damage_raw

    def test_first_hit_other_casters_and_expiration_order(self):
        def hit(frame, phase, source, **params):
            return dict(frame=frame, phase=phase, source=source, kind="ordinary_arts_hit",
                        attack_q32=100*ONE, **params)

        scene = dict(frame=10, end_frame=211, kind="enemy_elements",
                     enemy=dict(enemy_level="NORMAL", hp_q32=10000*ONE, base_arts_resistance_q32=40*ONE),
                     source_loadouts={"术师":dict(operator="艾雅法拉", skill=2, module=None),
                                      "伊芙":dict(operator="伊芙利特", skill=2, module="D")},
                     hits=[hit(10, "after_receiver", "术师"),
                           hit(10, "after_receiver", self.logos["operator_id"]),
                           hit(10, "after_receiver", "术师"),
                           dict(frame=20, phase="after_receiver", source="伊芙", kind="ifrit_delta_hit",
                                ability="ordinary_attack", actual_attack_q32=100*ONE,
                                arts_resistance_before_fire_q32=40*ONE, resistance_scale_q32=ONE//2),
                           hit(60, "after_receiver", self.logos["operator_id"]),
                           hit(211, "before_receiver", "术师"), hit(211, "after_receiver", "术师")])
        result = run_enemy_elements(self.tables, self.logos, scene)
        actual = [(e["packet_index"], e["damage_q32"]) for e in result["events"]
                  if e["kind"] in ("ordinary_hit","arts_hp")]
        normal, boosted = self.damage(100,40), self.damage(265,30)
        self.assertEqual(actual, list(enumerate([normal, boosted, boosted, self.damage(265,15),
                                                boosted, boosted, normal])))
        self.assertNotIn("logos_curse", result["receiver"])

    def test_target_local_magic_filter_and_pre_mitigation_addition(self):
        def target():
            return EnemyElements(self.tables,enemy_level="NORMAL",hp_q32=20000*ONE)
        first, second = target(), target()
        def attack(state, frame, *, kind="arts", source=None):
            return state.receive_ordinary(frame, source="caster", source_card=source, damage_type=kind,
                                          attack_q32=100*ONE, mitigation_q32=40*ONE)["damage_q32"]
        first.tick(0)
        self.assertEqual(attack(first,0,source=self.logos),self.damage(265,30))
        self.assertEqual(first.snapshot()["logos_curse"]["remaining_q32"],5*ONE)
        self.assertEqual(first.snapshot()["arts_resistance_add_q32"],-10*ONE)
        self.assertEqual(attack(second,0),self.damage(100,40))
        self.assertEqual(attack(first,0,kind="physical"),60*ONE)
        elemental = first.apply_elemental_hp(0,100*ONE)
        self.assertEqual(elemental["damage_q32"],self.damage(100,0))
        self.assertEqual(attack(first,0,source=self.logos),self.damage(265,30))
        high_res = first.receive_ordinary(0, source="ally", damage_type="arts", attack_q32=100*ONE,
                                          mitigation_q32=150*ONE, output_scale_q32=2*ONE)
        self.assertEqual(high_res["damage_q32"],2*self.damage(265,140))

    def test_receiver_tick_before_and_after_application(self):
        for before in (True,False):
            enemy = EnemyElements(self.tables,enemy_level="NORMAL",hp_q32=20000*ONE)
            if not before:
                enemy.tick(0)
            enemy.receive_ordinary(0,source="caster",source_card=self.logos,damage_type="arts",
                                   attack_q32=100*ONE,mitigation_q32=0)
            if before:
                enemy.tick(0)
            for frame in range(1,150+int(not before)):
                enemy.tick(frame)
            self.assertEqual(enemy.snapshot()["logos_curse"]["remaining_q32"],5*ONE-150*enemy.step)
            enemy.tick(150+int(not before))
            self.assertNotIn("logos_curse",enemy.snapshot())

    def test_unlocked_and_potential_rows(self):
        unit = self.tables.read("excel/character_table.json")["char_4133_logos"]
        rows = unit["talents"][1]["candidates"]
        for elite, potential, expected in ((1,6,0), (2,1,150), (2,2,150), (2,3,165), (2,6,165)):
            with self.subTest(elite=elite, potential=potential):
                card = dict(self.logos, elite=elite, potential=potential, base_talents=rows)
                enemy = EnemyElements(self.tables,enemy_level="NORMAL",hp_q32=10000*ONE)
                hit = enemy.receive_ordinary(0, source="logos", source_card=card, damage_type="arts",
                                             attack_q32=100*ONE, mitigation_q32=40*ONE)
                self.assertEqual(hit["damage_q32"], self.damage(100+expected,30 if expected else 40))


if __name__ == "__main__":
    unittest.main()
