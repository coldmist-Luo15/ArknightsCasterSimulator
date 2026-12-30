"""Pramanix the Prerita's combat receivers on the public stage entry."""
import json
import unittest
from pathlib import Path

from arkengine.caster_stage import run_caster_stage
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables, load_opening_scene


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
SNOW = "char_1046_sbell2"


def full_stage(name):
    request = json.loads((EXAMPLES / (name + ".json")).read_bytes())
    request.pop("end_frame")
    return request


def snow_goal_case():
    tables = PinnedTables()
    request = full_stage("1-9-sbell-s2-y")
    request["squad"][0]["module"] = None
    scene = load_opening_scene(stage_id=request["stage_id"], tables=tables)
    waves = scene.level["waves"]
    waves[:] = waves[:1]
    fragments = waves[0]["fragments"]
    fragments[:] = fragments[:1]
    actions = fragments[0]["actions"]
    actions[:] = actions[:1]
    actions[0].update(count=4, interval=0.1)
    enemies = tables.read("levels/enemydata/enemy_database.json")["enemies"]
    soldiers = next(enemy for enemy in enemies if enemy["Key"] == actions[0]["key"])
    for variant in soldiers["Value"]:
        attrs = variant["enemyData"]["attributes"]
        for key, value in dict(maxHp=90000, magicResistance=95, atk=2000).items():
            attrs[key].update(m_defined=True, m_value=value)
    return tables, request


def blessing_case():
    request = full_stage("S3-6-sbell-s3-y")
    enemy = "w0-f0-a0-n0"
    request["incoming_hits"] = [
        dict(frame=619, holder=SNOW, source=enemy, incoming_after_defense=99999, modifier_cancelled=True),
        dict(frame=620, holder=SNOW, source=enemy, incoming_after_defense=100),
        dict(frame=621, holder=SNOW, source=enemy, incoming_after_defense=99999),
        dict(frame=750, holder=SNOW, source=enemy, incoming_after_defense=99999),
    ]
    return request, enemy


class SnowStageTests(unittest.TestCase):
    def test_explicit_level_89_uses_its_panel_in_stage(self):
        request = json.loads((EXAMPLES / "S3-6-sbell-s3-y.json").read_bytes())
        request["squad"][0]["level"] = 89

        result = run_caster_stage(PinnedTables(), request)

        self.assertEqual(result["through_frame"], 640)
        self.assertEqual(result["hp_q32"], 2054 * ONE)
        button, = [event for event in result["events"] if event["kind"] == "skill_button"]
        self.assertEqual((button["frame"], button["sp"]), (605, 50))

    def test_three_block_slots_break_and_release_to_original_exit(self):
        tables, request = snow_goal_case()
        result = run_caster_stage(tables, request)
        log = result["events"]
        blocks = [e for e in log if e["kind"] == "register_block"]
        self.assertEqual([(e["frame"], e["used"]) for e in blocks], [(2938, 1), (2941, 2), (2944, 3)])
        broken, = [e for e in log if e["kind"] == "frozen_goal_destroyed"]
        self.assertEqual(broken["frame"], 2958)
        released = {e["target"] for e in log if e["kind"] == "release_block" and e["frame"] == broken["frame"]}
        self.assertEqual(released, {e["target"] for e in blocks})
        exits = [e for e in log if e["kind"] == "enemy_escaped"]
        self.assertNotIn(exits[0]["target"], released)
        self.assertEqual({e["target"] for e in exits[1:]}, released)
        self.assertEqual((result["stop"], result["through_frame"], result["remaining_life"]),
                         ("stage_victory_projected", 3043, 4))

    def test_blessing_cold_competing_consumer_and_second_lethal_hit(self):
        request, enemy = blessing_case()
        result = run_caster_stage(PinnedTables(), request)
        log = result["events"]
        cold, = [e for e in log if e["kind"] == "snow_cold"]
        self.assertEqual((cold["enemy"], cold["frame"], cold["expiry_frame"]), (enemy, 620, 680))
        rescue, = [e for e in log if e["kind"] == "blessing_consumed"]
        self.assertEqual((rescue["frame"], rescue["targets"]), (621, [enemy]))
        hostile, = [e for e in log if e["kind"] == "blessing_enemy_frozen"]
        friendly, = [e for e in log if e["kind"] == "blessing_self_frozen"]
        self.assertLess(friendly["expiry_frame"], hostile["expiry_frame"])
        self.assertEqual([e["frame"] for e in log if e["kind"] == "operator_defeated"], [750])
        self.assertFalse(result["blessing_available"])
        self.assertEqual(result["hp_q32"], 0)
        self.assertEqual((result["stop"], result["through_frame"]), ("stage_defeat", 1327))
