"""圣聆初雪的普通图实时输入、编队伤害和路线恢复。"""

import unittest

from arkengine.action_timeline import resolved_actions
from arkengine.caster_squad_stage import OrdinaryCasterSquad
from arkengine.caster_stage import run_caster_stage
from arkengine.fear_navigation import GroundFearNavigation
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables
from arkengine.phalanx_skills import SNOW
from tools.axis_native import NativeMap
from tools.placement_prior import load_tables
from tools.test_axis_coverage import stage_request
from tools.test_sbell_stage import blessing_case, full_stage, snow_goal_case


def snow(slot, manual=True):
    return "sbell2", slot, manual, (7, 11, "DOWN"), "uniequip_002_sbell2"


def event_frames(result, kind):
    return [e["frame"] for e in result["events"] if e["kind"] == kind]


def receipts(q, r):
    actions = resolved_actions(q["actions"], r["axis_decisions"], r["through_frame"])
    return NativeMap._receipts(actions, r["events"], r["through_frame"])


class SnowTeamTests(unittest.TestCase):
    def test_morpheus_and_snow_cast_then_push_and_freeze(self):
        q = stage_request([("morphs", 3, True, (3, 2, "UP"), "uniequip_002_morphs"), snow(1)], 3380)
        r = run_caster_stage(load_tables("V080"), q)
        self.assertEqual(receipts(q, r), dict.fromkeys(range(4), "已执行"))
        self.assertEqual(event_frames(r, "skill_pressed"), [932])
        self.assertIn(956, event_frames(r, "snow_push_impulse"))
        self.assertGreater(len(event_frames(r, "snow_push_motion")), 2)
        self.assertEqual(len(event_frames(r, "snow_forward")), 5)
        self.assertTrue(event_frames(r, "morphs_s3_direct"))
        self.assertTrue(event_frames(r, "snow_frozen"))
        self.assertTrue(
            any(
                e["kind"] == "snow_entry_arts" and e["source"] == SNOW and e["damage_q32"] > 0
                for e in r["events"]
            )
        )

    def test_freeze_blue_box_and_release_all_three_to_their_original_exit(self):
        tables, q = snow_goal_case()
        a = q["actions"][0]
        a["when"] = dict(
            start=364, delay=1, all=[dict(type="deployable", actor=SNOW, row=a["row"], col=a["col"])]
        )
        r = run_caster_stage(tables, q)
        self.assertEqual(event_frames(r, "frozen_goal_created"), [1851])
        self.assertEqual(event_frames(r, "register_block"), [2938, 2941, 2944])
        self.assertEqual(event_frames(r, "frozen_goal_destroyed"), [2958])
        self.assertEqual(event_frames(r, "release_block"), [2958] * 3)
        blocked = {e["target"] for e in r["events"] if e["kind"] == "register_block"}
        exits = [e["instance"] for e in r["escapes"]]
        self.assertNotIn(exits[0], blocked)
        self.assertEqual(set(exits[1:]), blocked)
        self.assertEqual((r["through_frame"], r["remaining_life"]), (3043, 4))
        self.assertTrue(event_frames(r, "snow_periodic_arts"))
        self.assertFalse(event_frames(r, "skill_pressed"))

    def test_allied_damage_uses_freeze_reduction_exactly_until_expiry(self):
        key = "w0-f0-a2-n0"
        q = stage_request([snow(2, False)], 790)
        q["incoming_hits"] = [
            dict(frame=f, holder=SNOW, source=key, incoming_after_defense=10) for f in (720, 725)
        ]
        q["ally_arts_hits"] = [
            dict(frame=f, source="support", target=key, attack=100) for f in (718, 728, 784, 785)
        ]
        r = run_caster_stage(load_tables("V079"), q)
        (frozen,) = [e for e in r["events"] if e["kind"] == "snow_frozen"]
        self.assertEqual((frozen["frame"], frozen["expiry_frame"]), (725, 785))
        self.assertEqual(
            [round(e["damage_q32"] / ONE, 4) for e in r["events"] if e["kind"] == "ally_arts_impact"],
            [80, 95, 95, 80],
        )

    def test_second_skill_can_be_discarded_then_recovers_and_triggers_again(self):
        q = stage_request([snow(2, False)], 3550)
        q["clock"]["fragment_start_frame"] = 1550
        q["actions"].append(
            dict(
                frame=2000,
                operator_id=SNOW,
                kind="skill",
                when=dict(start=1825, delay=0, all=[dict(type="not_stunned", actor=SNOW)]),
            )
        )
        r = run_caster_stage(load_tables("V079"), q)
        self.assertEqual(receipts(q, r)[1], "已执行")
        self.assertIn(1825, event_frames(r, "mode_end"))
        self.assertEqual(len(event_frames(r, "automatic_trigger")), 2)

    def test_lethal_blessing_saved_once_and_second_hit_really_removes_the_owner(self):
        q, enemy = blessing_case()
        q["actions"][1]["when"] = dict(start=605, delay=0, all=[dict(type="sp_ready", actor=SNOW)])
        r = run_caster_stage(PinnedTables(), q)
        self.assertEqual(event_frames(r, "blessing_consumed"), [621])
        self.assertEqual(event_frames(r, "operator_defeated"), [750])
        self.assertIn(620, event_frames(r, "snow_cold"))
        self.assertEqual(next(e["targets"] for e in r["events"] if e["kind"] == "blessing_consumed"), [enemy])
        self.assertEqual((r["stop"], r["through_frame"]), ("stage_defeat", 1327))

    def test_same_s3_impact_as_specialist_and_no_duplicate_damage(self):
        q = full_stage("S3-6-sbell-s3-y")
        q["end_frame"] = 640
        fixed = run_caster_stage(PinnedTables(), q)
        original = next(e for e in fixed["events"] if e["kind"] == "area_arts_damage")
        q["actions"][1].update(
            frame=1234, when=dict(start=605, delay=0, all=[dict(type="sp_ready", actor=SNOW)])
        )
        r = run_caster_stage(PinnedTables(), q)
        self.assertEqual(event_frames(r, "mode_switch"), [616])
        (hit,) = [e for e in r["events"] if e["kind"] == "sbell_area_arts"]
        self.assertEqual(hit["frame"], original["frame"])
        self.assertEqual(hit["damage_q32"], original["hits"][hit["target"]]["damage_q32"])
        self.assertGreater(hit["damage_q32"], 5000 * ONE)

    def test_attraction_survives_withdrawal_but_caster_does_not_continue_attacking(self):
        q = stage_request([snow(3)], 1400)
        q["actions"][1]["when"]["start"] = 990
        q["actions"].append(dict(frame=1008, kind="withdraw", operator_id=SNOW))
        r = run_caster_stage(load_tables("V079"), q)
        self.assertEqual(event_frames(r, "mode_switch"), [1001])
        self.assertEqual(event_frames(r, "withdraw"), [1008])
        self.assertEqual(event_frames(r, "snow_attraction_ended"), [1303, 1303])
        self.assertFalse(event_frames(r, "sbell_area_arts"))

    def test_displacement_during_wait_advances_only_the_clock_and_skips_hidden_travel(self):
        t = load_tables("V079")
        q = stage_request([snow(3)], 1420)
        q["squad"][0].update(elite=2, level=90, potential=6, module_level=3, skill_level=10)
        w = OrdinaryCasterSquad(t, q, {}).world
        key = next(k for k, a in w.births.items() if a["route_index"] == 0)
        walk = w.start_walk(t, key, 180, 0)
        nav = GroundFearNavigation(w.scene, static_terrain=True)
        self.assertEqual(walk.checkpoint["elapsed"], 17)
        for frame in range(181, 451):
            move = dict(navigation=nav)
            if frame <= 252 or 417 <= frame <= 447:
                move["temporary_goal"] = (5, 11)
            walk = w.step_walk(t, walk, key, frame, 0, displacement=move)
            if frame == 252:
                self.assertGreater(walk.position[0], 4.9)
                self.assertEqual(walk.checkpoint["elapsed"], 89)
            if frame == 254:
                self.assertIsNone(walk.checkpoint)
            if 416 <= frame <= 447:
                self.assertNotIn(key, w.active[frame])
                self.assertEqual(w.positions[frame][key], w.positions[416][key])
        self.assertEqual(w.positions[448][key], (6.0, 2.0))
        self.assertIn(key, w.active[450])
