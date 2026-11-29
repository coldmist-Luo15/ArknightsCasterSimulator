"""Check ordinary stage completion and the verified V079 scheduler/rank branches."""
from copy import deepcopy
import hashlib
from zipfile import ZipFile
from types import SimpleNamespace
import unittest

from arkengine.battle_outcome import ordinary_battle_outcome
from arkengine.health_bounds import ordinary_life_points
from tools.v079_instructions import check_sites
from tools.verify_mystic_rounding import LIB, DIGEST, ROOT


class BattleOutcomeTests(unittest.TestCase):
    def setUp(self):
        self.scene = SimpleNamespace(stage=dict(stageType="ACTIVITY", difficulty="NORMAL"),
            level=dict(options=dict(maxPlayTime=-1, maxLifePoint=3),
                       waves=[dict(fragments=[dict(actions=[dict(dontBlockWave=False)])], postDelay=0)]),
            enemies={"enemy": dict(notCountInTotal=dict(m_value=False))})
        self.schedule = dict(waves=[dict(wave_index=0, fragments_complete_frame=5)], pending=None,
            events=[dict(kind="spawn", wave_index=0, fragment_index=0, action_index=0,
                         instance_id="a", enemy_key="enemy")])
        self.case = dict(finishes=[dict(instance="a", first_possible_frame=9, finished_by_frame=10,
                                        scheduler_killed_by_frame=10)], exits=[], unresolved=[])
        self.life = dict(initial=3, through_frame=12, life_min=3, life_max=3, events=[])

    def run_case(self, *cases):
        return ordinary_battle_outcome(self.scene, self.schedule, cases or [self.case], self.life, 1/30)

    def test_final_wave_delay_and_death_window(self):
        report = self.run_case()
        self.assertEqual(report["last_wave_and_targets_ready_frames"], [10,11])
        self.assertEqual(report["last_enemy_recycle_projection"]["frames"], [38,40])
        self.assertEqual(report["last_enemy_recycle_projection"]["fixed_wait_ticks"], 30)
        self.assertEqual(report["finish_game_projection"]["frames"], [38,41])
        self.assertFalse(report["finish_game_projection"]["within_combat_horizon"])
        self.assertEqual((report["status"], report["projected_stars"]), ("victory_projected", [3]))
        self.assertIsNone(report["finish_game_frame"])
        self.life["through_frame"] = 41
        self.assertTrue(self.run_case()["finish_game_projection"]["within_combat_horizon"])
        self.life["through_frame"] = 10
        self.assertEqual(self.run_case()["reason"], "final_wave_delay")
        self.life["through_frame"] = 9
        self.assertEqual(self.run_case()["confirmed_processed_by_scenario"], [0])

    def test_all_scenarios_must_close_the_same_scheduled_instances(self):
        other = deepcopy(self.case)
        other["finishes"][0]["instance"] = "b"
        self.assertEqual(self.run_case(self.case, other)["reason"], "target_lifecycle_incomplete")
        self.schedule["pending"] = dict(reason="unmodelled_action")
        self.assertEqual(self.run_case()["reason"], "wave_schedule_incomplete")

    def test_exit_counts_as_finished_and_preserves_life_uncertainty(self):
        self.case.update(finishes=[], exits=[dict(instance="a",frame=10,scheduler_release_window=[9,10])])
        self.life.update(life_min=2)
        self.assertEqual(self.run_case()["projected_stars"], [2,3])
        self.life.update(life_max=2)
        self.assertEqual(self.run_case()["projected_stars"], [2])
        self.life.update(life_min=0)
        self.assertEqual(self.run_case()["reason"], "defeat_possible")
        self.life.update(life_max=0)
        self.assertEqual(self.run_case()["status"], "defeat")

    def test_zero_life_precedes_incomplete_wave_schedule(self):
        self.schedule["pending"] = dict(reason="waiting_for_enemy")
        paths = [dict(through_frame=6500, unresolved=[], exit_coverage=True,
                      exits=[dict(frame=5926,life_loss_min=loss,life_loss_max=loss)])
                 for loss in (3, 2)]
        self.life = ordinary_life_points(3, paths, 6500)
        report = self.run_case(*paths)
        self.assertEqual((report["reason"], report["initial_life"], report["life_bounds_at_horizon"]),
                         ("defeat_possible", 3, [0,1]))
        self.assertEqual(report["first_possible_defeat_frame"], 5926)
        self.assertIsNone(report["all_scenarios_defeated_by_frame"])
        self.life = ordinary_life_points(3, paths[:1], 6500)
        report = self.run_case(paths[0])
        self.assertEqual((report["status"], report["through_frame"], report["all_scenarios_defeated_by_frame"]),
                         ("defeat", 5926, 5926))
        self.assertIsNone(report["finish_game_frame"])

    def test_nonblocking_target_still_required_at_final_gate(self):
        self.scene.level["waves"][0]["fragments"][0]["actions"][0]["dontBlockWave"] = True
        self.assertEqual(self.run_case()["last_wave_and_targets_ready_frames"], [9,10])
        self.case["finishes"] = []
        self.assertEqual(self.run_case()["status"], "unresolved")

    def test_source_final_list_recycle_option_and_normal_rank(self):
        image = LIB.read_bytes()
        self.assertEqual(hashlib.sha256(image).hexdigest(), DIGEST)
        check_sites(image, {
            "destroy_or_recycle_final_list": {0x29b8154:"bl #0x5baf7a8", 0x29b8158:"tbnz w0, #0, #0x29b8170",
                0x29b815c:"ldr x0, [x19, #0xc8]", 0x29b816c:"bl #0x75196dc",
                0x29b8d94:"ldr x0, [x19, #0xc8]", 0x29b8db8:"b #0x75196dc"},
            "final_poll_default_mode": {0x29b7d10:"ldr x8, [x19, #0xc8]", 0x29b7d18:"ldr w8, [x8, #0x18]",
                0x29b7d8c:"bl #0x2cfa870", 0x29ba680:"bl #0x26956c4", 0x29ba8b8:"bl #0x29bb17c",
                0x29bb29c:"bl #0x29c2eb4", 0x29bb2b8:"mov w1, #1", 0x29bb2c8:"bl #0x2677df4"},
            "normal_victory_rank": {0x2cf9290:"bl #0x267344c", 0x2cf92b0:"bl #0x2672988",
                0x2cf92d4:"bl #0x26727c8", 0x2cf9310:"bl #0x2623748", 0x2cf9340:"cmp w20, w21",
                0x2cf9344:"mov w8, #2", 0x2cf9348:"cinc w0, w8, ge"},
            "life_zero_finishes_loss": {0x2cfbb20:"mov w1, #2", 0x2cfbb24:"mov w2, wzr",
                0x2cfbb34:"b #0x2677df4"},
            "v079_recycle_default_and_config_load": {0x5baf808:"ldrb w0, [x8, #0x32]",
                0x5bb0328:"mov w10, #0x1010101", 0x5bb0358:"stur w10, [x0, #0x31]",
                0x5bb005c:"bl #0x6723e04", 0x5bb0068:"str x1, [x0, #0x10]!"},
            "enemy_recycle_timer": {0x2affb64:"ldr s0, [x19, #0x4d8]", 0x2b12110:"mov w9, #0x3f800000",
                0x2b12118:"str w9, [x19, #0x4d8]", 0x2b0a18c:"mov w8, #0x3f800000",
                0x2b0a19c:"str w8, [x19, #0x4d8]", 0x27578f0:"b #0x2cf68a0",
                0x2cf693c:"bl #0x275986c", 0x2cf6944:"cmp w20, #1", 0x2cf696c:"b #0x2757a6c",
                0x2757b10:"b #0x26d7130", 0x26d71e4:"b #0x2697cac", 0x2697d14:"bl #0x49cdf9c",
                0x2697d34:"b #0x2697a2c", 0x2697ac8:"bl #0x2697b04", 0x2697b00:"b #0x2688634",
                0x2697dec:"bl #0x2695428", 0x2697e24:"bl #0x49ce250", 0x2b10248:"b #0x268c2fc"},
            "fixed_recycle_pass": {0x268873c:"bl #0x26971a0", 0x2697250:"bl #0x2696da0",
                0x267e270:"bl #0x29328c0", 0x267e44c:"bl #0x2696c48", 0x267e4d8:"bl #0x2932b48",
                0x2696d44:"bl #0x2696da0", 0x2695c00:"fdiv s9, s9, s8",
                0x2695c50:"add w8, w8, #1", 0x2695c54:"cmp w8, w9", 0x2695c5c:"b.lt #0x2695cc8"},
            "ordinary_unity_fixed_wait_and_final_poll": {0x26886f8:"bl #0x266a444",
                0x26886fc:"tbz w0, #0, #0x2688768", 0x2688778:"bl #0x9b42918",
                0x2695bd0:"bl #0x26746b8", 0x2695cec:"str x1, [x19, #0x18]!",
                0x269641c:"b.eq #0x2696430", 0x269642c:"b #0x2696454",
                0x269644c:"blr x9", 0x2696450:"tbz w0, #0, #0x2696490", 0x2696490:"mov w0, wzr",
                0x29b7d1c:"cmp w8, #0", 0x29ba8a4:"bl #0x2696afc", 0x29ba8b8:"bl #0x29bb17c",
                0x29bb2a0:"tbz w0, #0, #0x29bb344", 0x2677f5c:"b #0x2cf5f2c"},
        }, {0x2688000:0x10000, 0x29b8000:0x10000, 0x2b08000:0x10000, 0x2cf8000:0x30000})

    def test_v079_installed_and_hot_config_keep_native_recycle_default(self):
        from UnityPy import load
        from UnityPy.enums.BundleFile import CompressionFlags
        from UnityPy.helpers import CompressionHelper
        from unittest.mock import patch
        import json
        from tools.vendor.lz4ak import decompress_lz4ak

        root = ROOT / "runs/2026-11-18-core-cn2791"
        key = "anon/a42ae1e97aac2952c83832c971ba1e63.bin"
        with ZipFile(root / "client.apk") as apk, ZipFile(root / "hot-update/anon_a42ae1e97aac2952c83832c971ba1e63.dat") as hot:
            raw = hot.read(key)
            self.assertEqual(raw, apk.read("assets/AB/Android/"+key))
        self.assertEqual(hashlib.sha256(raw).hexdigest(), "b8dee0ccfe9b0a8771368e78f222e21692889cf9aa8f40e89c256cb805e4dee4")
        with patch.dict(CompressionHelper.DECOMPRESSION_MAP, {CompressionFlags.LZHAM:decompress_lz4ak}):
            config = load(raw).container["dyn/config/config.json"].read().m_Script
        self.assertNotIn("useRecycleToFinishScheduler", json.loads(config))
