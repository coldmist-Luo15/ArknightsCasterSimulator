"""H5-1 V079 rune admission and drone/device field regressions."""
import unittest
from types import SimpleNamespace

from arkengine.damage import ordinary_arts_hit
from arkengine.caster_stage import run_caster_stage
from arkengine.deployment import ManualDeploymentProtection
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables, load_opening_scene
from arkengine.recal_battle import Operator, RecalBattle
from arkengine.recal_device import DEFENDER, FROST, DeviceCombat, RecalFields
from arkengine.recal_enemy_attacks import EnemyAttacks
from arkengine.recal_scene import DEVICE, STAGE_ID


RUNES = ("base", "token_build_b", "enemy_speed_b", "enemy_silenceImmue_a",
         "emppnt_level_up_2", "airforce_frost_2", "airforce_lazerd_2", "char_respawntime_2",
         "tyokai_fightback_3", "enemy_attri_atk_2", "defdrn_up_2", "emppnt_more_2",
         "global_squadnum_2", "char_exclude_tavasn_3")


class RecalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()

    def scene(self, ids):
        return load_opening_scene(tables=self.tables, stage_id=STAGE_ID, recal_rune_ids=ids)

    def field(self, scene):
        battle = SimpleNamespace(scene=scene, tables=self.tables, rows=8, cols=12, frame=0, dp=40,
                                 dt=self.tables.fixed_timestep(), live={}, operators={}, log=lambda *a, **k: None)
        return battle, RecalFields(battle)

    def actor(self, battle, uid, row, col):
        place = dict(row=row, col=col, direction="RIGHT", frame=battle.frame)
        a = SimpleNamespace(uid=uid, key=uid, alive=True, row=row, col=col, place=place,
                            deployed_frame=battle.frame)
        battle.operators[a.key] = a
        if uid == DEVICE:
            a.handler = DeviceCombat(battle, a)
        return a

    def enemy(self, battle, key, col):
        data = battle.scene.enemies[key]
        enemy = SimpleNamespace(key=key, id=key, row=3, col=col, alive=True, radius=.1,
            cursor=SimpleNamespace(hidden=False), attr=lambda k: data["attributes"][k]["m_value"])
        battle.live[enemy.id] = enemy
        return enemy

    def test_manual_deployment_changes_actual_hostile_selection_and_damage(self):
        card={"panel_attributes":{"magicResistance":0,"def":0}}
        older=Operator("older",card,{"row":3,"col":2,"frame":20},100*ONE,10,"older")
        newest=Operator("newest",card,{"row":3,"col":3,"frame":100},100*ONE,10,"newest",
                        deployment_protection=ManualDeploymentProtection(100))
        enemy=SimpleNamespace(id="caster",row=3,col=4)
        events=[]
        battle=SimpleNamespace(frame=129,dt=self.tables.fixed_timestep(),
                               operators={a.key:a for a in (older,newest)},logos=None,
                               log=lambda kind,**data:events.append(kind))
        hostile=EnemyAttacks(battle)
        hostile._body=lambda actor:(.1,(0,0,0))
        profile={"kind":"spell","radius":2.,"limit":1}
        self.assertEqual(hostile._targets(enemy,profile),[older])
        self.assertEqual(RecalBattle.hurt(battle,enemy,newest,10*ONE,"arts","artillery_hit"),0)
        self.assertEqual(newest.hp,100*ONE)
        self.assertEqual(events,["manual_deployment_damage_blocked"])

        battle.frame=130
        self.assertEqual(hostile._targets(enemy,profile),[newest])
        expected=ordinary_arts_hit(attack_raw=10*ONE,resistance_raw=0,hp_raw=100*ONE)
        self.assertEqual(RecalBattle.hurt(battle,enemy,newest,10*ONE,"arts","enemy_spell_hit"),expected.damage_raw)
        self.assertEqual(newest.hp,expected.hp_after_raw)

    def test_selected_options_and_no_table_mutation(self):
        slow = self.scene(RUNES + ("global_costrecovery_2",))
        normal = self.scene(RUNES)
        self.assertEqual((slow.stage["code"], slow.recal.score, normal.recal.score), ("H5-1", 24, 22))
        for s, interval in ((slow, 2), (normal, 1)):
            self.assertEqual(s.recal.enabled_groups, {"emppntHidden", "emppntMore"})
            self.assertEqual((s.level["options"]["costIncreaseTime"], s.recal.squad_limit), (interval, 7))
            actions, _ = self.tables.admit_combat_actions(s.level)
            rows = [s.level["waves"][w]["fragments"][f]["actions"][i] for w, f, i in actions]
            self.assertEqual(sum(r["count"] for r in rows if r["actionType"] == "SPAWN"), 64)
            self.assertEqual(s.enemies["enemy_1112_emppnt_2"]["attributes"]["maxHp"]["m_value"], 96000)
            card = s.recal.token_cards[DEVICE]
            self.assertEqual((card["initial_count"], card["slots"], card["panel"]["maxHp"]), (0, 0, 4900))
            self.assertEqual(card["buildable"], ("RANGED",))
            self.assertEqual(s.recal.prepare_panel("a", "CASTER", {"cost": 19}), {"cost": 19})
            self.assertEqual(s.recal.prepare_panel("b", "SNIPER", {"cost": 12}), {"cost": 36})
        with self.assertRaises(ValueError):
            self.scene(RUNES + ("enemy_speed_a",))
        with self.assertRaises(ValueError):
            self.scene(RUNES[1:])

    def test_jammer_frost_defense_and_damage(self):
        b, fields = self.field(self.scene(RUNES))
        host = self.actor(b, "char_180_amgoat", 3, 1)
        jammer = self.actor(b, DEVICE, 3, 2)
        frost = self.enemy(b, FROST, 3.5)
        defense = self.enemy(b, DEFENDER, 4)
        sponsor = self.enemy(b, "enemy_1105_tyokai_2", 4.5)
        ground = self.enemy(b, "enemy_1037_lunsbr", 4.5)
        fields.physics()
        self.assertEqual(fields.attack_speed_multiplier(host), 1)
        fields.physics()
        self.assertEqual(fields.attack_speed_multiplier(host), .5)
        self.assertEqual(fields.movement_multiplier(frost), .5)
        self.assertEqual(fields.movement_multiplier(ground), 1)
        self.assertFalse(fields.silenced(frost))
        self.assertTrue(fields.silenced(defense))
        self.assertFalse(fields.disarmed(frost))
        self.assertTrue(fields.disarmed(sponsor))
        self.assertEqual(fields.defense_bonus(ground), 0)
        self.assertEqual(fields.damage_multiplier(host, frost, "arts"), 1)
        host.col = 0
        self.assertAlmostEqual(fields.damage_multiplier(host, frost, "arts"), .3)
        self.assertEqual(fields.damage_multiplier(host, frost, "pure"), 1)
        self.assertAlmostEqual(fields.reflected_attack(sponsor, "arts") / ONE, 1020, places=3)
        self.assertEqual(fields.reflected_attack(sponsor, "pure"), 0)
        jammer.alive = False
        self.assertEqual(fields.defense_bonus(ground), 1800)
        self.assertEqual(fields.defense_bonus(defense), 0)
        frost.alive = False
        self.assertEqual(fields.attack_speed_multiplier(host), 1)

    def test_alternative_device_and_immunity(self):
        swap = {"token_build_b": "token_build_a", "enemy_silenceImmue_a": "enemy_silenceImmue_b"}
        b, fields = self.field(self.scene(tuple(swap.get(k, k) for k in RUNES)))
        self.assertIn("MELEE", b.scene.recal.token_cards[DEVICE]["buildable"])
        op = self.actor(b, "char_180_amgoat", 3, 2)
        jammer = self.actor(b, DEVICE, 3, 1)
        frost = self.enemy(b, FROST, 3)
        laser = self.enemy(b, "enemy_1041_lazerd", 3)
        fields.physics()
        fields.physics()
        self.assertTrue(fields.silenced(frost))
        self.assertFalse(fields.disarmed(laser))
        self.assertTrue(fields.silenced(laser))
        self.assertEqual(fields.attack_speed_multiplier(op), 1)
        for f in range(1, 92):
            b.frame = f
            jammer.handler.objects()
        self.assertEqual(b.dp, 34)
        jammer.handler.close()
        for _ in range(100):
            jammer.handler.objects()
        self.assertEqual(b.dp, 34)

    def test_snow_s3_cadence_under_frost_on_the_stage_entry(self):
        snow = "char_1046_sbell2"
        result = run_caster_stage(self.tables, dict(
            scene_model="caster_combat", stage_id=STAGE_ID, recal_rune_ids=list(RUNES),
            squad=[dict(operator_id=snow, skill=3, module="Y")],
            actions=[dict(frame=361, operator_id=snow, row=4, col=4, direction="RIGHT"),
                     dict(frame=704, operator_id=snow, kind="skill")], end_frame=1020,
        ))
        hits = sorted({event["frame"] for event in result["events"] if event["kind"] == "sbell_area_arts"})
        self.assertEqual([right - left for left, right in zip(hits, hits[1:])], [94, 94, 94])

    def test_eyja_and_logos_repeat_attacks_under_frost(self):
        for uid, module, start_kind, release_kind, frames in (
            ("char_180_amgoat", "Y", "eyja_ordinary_attack", "eyja_ordinary_projectile",
             [(393, 414), (478, 499), (563, 584), (648, 669)]),
            ("char_4133_logos", "D", "logos_attack_start", "logos_projectile_release",
             [(393, 409), (490, 506), (587, 603), (684, 700)]),
        ):
            with self.subTest(uid=uid):
                result = run_caster_stage(self.tables, dict(
                    stage_id=STAGE_ID, recal_rune_ids=list(RUNES), battle_random_seed=2131151312,
                    map_random_seed=628499475, squad=[dict(operator_id=uid, skill=3, module=module)],
                    actions=[dict(frame=361, operator_id=uid, row=4, col=4, direction="RIGHT")], end_frame=700))
                starts = [e for e in result["events"] if e["kind"] == start_kind]
                self.assertEqual([(e["frame"], e["release_frame"]) for e in starts], frames)
                self.assertEqual([e["frame"] for e in result["events"] if e["kind"] == release_kind],
                                 [release for _, release in frames])
                if uid == "char_180_amgoat":
                    talent, = [e for e in result["events"] if e["kind"] == "eyja_deployment_talent"]
                    self.assertEqual(talent["attack_speed"], 15)
                else:
                    self.assertEqual([e["action"] for e in starts], ["Attack", "Attack_2"] * 2)

    def test_frost_drone_death_retimes_eyjas_running_cooldown(self):
        snow, logos, eyja = "char_1046_sbell2", "char_4133_logos", "char_180_amgoat"
        result = run_caster_stage(self.tables, dict(
            stage_id=STAGE_ID, recal_rune_ids=list(RUNES), battle_random_seed=2131151312, map_random_seed=628499475,
            squad=[dict(operator_id=snow, skill=3, module="Y"), dict(operator_id=logos, skill=2, module="D"),
                   dict(operator_id=eyja, skill=3, module="X")],
            actions=[dict(frame=361, operator_id=snow, row=4, col=4, direction="RIGHT"),
                     dict(frame=704, operator_id=snow, kind="skill"),
                     dict(frame=936, operator_id=logos, row=5, col=6, direction="RIGHT"),
                     dict(frame=1238, operator_id=logos, kind="skill"),
                     dict(frame=1540, operator_id=eyja, row=3, col=8, direction="UP")], end_frame=1670))
        drone = "w0-f0-a1-n0"
        self.assertEqual([e["frame"] for e in result["events"] if e["kind"] == "enemy_killed" and e["target"] == drone],
                         [1628])
        self.assertEqual([(e["frame"], e["target"]) for e in result["events"] if e["kind"] == "eyja_ordinary_attack"],
                         [(1572, drone), (1649, "w0-f0-a9-n0")])
        self.assertEqual([e["frame"] for e in result["events"] if e["kind"] == "eyja_ordinary_projectile"], [1593, 1670])

    def test_other_recal_map_and_ordinary_id_with_runes_report_the_selected_mode(self):
        with self.assertRaisesRegex(ValueError, "level_recalrune_02-03 尚未接入整局"):
            run_caster_stage(self.tables, dict(stage_id="level_recalrune_02-03", recal_rune_ids=[]))
        with self.assertRaisesRegex(ValueError, "hard_05-01 与全息词条不匹配"):
            run_caster_stage(self.tables, dict(stage_id="hard_05-01", recal_rune_ids=list(RUNES)))


if __name__ == "__main__":
    unittest.main()
