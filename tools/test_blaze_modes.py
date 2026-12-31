import json
from pathlib import Path
import unittest
from unittest.mock import patch

from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.caster_model import execute_caster_event
from arkengine.caster_stage import run_caster_stage
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables
from arkengine.continuous_ranged import prepare_continuous_ranged


class BlazeModesTests(unittest.TestCase):
    def test_moving_wave_ring_fire_fields_and_ammo_retention(self):
        tables = PinnedTables()
        scene = json.loads((Path(__file__).resolve().parents[1] / "examples/S3-6-hoolheyak-s2-x.json").read_bytes())
        uid = "char_1040_blaze2"

        def durable(*args, **kwargs):
            result = prepare_continuous_ranged(*args, **kwargs)
            for row in result[-1].stats.values():
                row["hp"] = 150000
            return result

        def replay(skill, presses, through):
            actions = [dict(scene["actions"][0], operator_id=uid)]
            actions.extend(dict(scene["actions"][1], operator_id=uid, frame=f) for f in presses)
            request = dict(scene, squad=[dict(operator=uid, skill=skill, module="X")], actions=actions,
                           end_frame=through)
            with patch("arkengine.ranged_operator_battle.prepare_continuous_ranged", side_effect=durable):
                return run_caster_stage(tables, request)

        def rows(report, kind):
            return [row for row in report["events"] if row["kind"] == kind]

        ring = replay(1, [], 1450)
        self.assertEqual([r["frame"] for r in rows(ring, "ring_attached")], [558, 1078])
        self.assertTrue(rows(ring, "ring_hit"))
        self.assertTrue(rows(ring, "ordinary_projectile_hit"))

        field = replay(2, [715], 1850)
        volleys = rows(field, "field_attack_start")
        self.assertTrue(any(len(r["targets"]) == 3 for r in volleys))
        fire = rows(field, "burning_tile_created")
        self.assertEqual((fire[0]["frame"], fire[0]["tile"]), (1045, (3, 5)))
        self.assertEqual(rows(field, "burning_tile_pulse")[0]["frame"], 1046)
        self.assertEqual(len({r["tile"] for r in fire}), len(fire))
        self.assertTrue(rows(field, "burning_tile_leave"))
        self.assertTrue(rows(field, "burn_burst"))
        self.assertEqual(rows(field, "burning_tiles_cleared")[0]["frame"], 1777)
        self.assertGreater(rows(field, "ordinary_projectile_hit")[0]["frame"], 1777)

        spent = replay(3, [1260], 1650)
        shots = rows(spent, "skill_projectile_release")
        self.assertEqual([r["ammunition"] for r in shots], list(range(24, -1, -1)))
        self.assertEqual(rows(spent, "restore_default_attack")[0]["frame"], 1531)
        self.assertEqual(rows(spent, "skill_projectile_hit")[-1]["frame"], shots[-1]["frame"] + 10)
        self.assertTrue(any(hit["target"] != shot["target"] for shot in shots
                            for hit in rows(spent, "skill_projectile_hit") if hit["frame"] == shot["frame"] + 10))
        stopped = replay(3, [1260, 1390], 1530)
        self.assertEqual(rows(stopped, "ammo_discarded")[0]["frame"], 1390)
        self.assertEqual(rows(stopped, "restore_default_attack")[0]["frame"], 1392)
        self.assertEqual(rows(stopped, "skill_projectile_hit")[-1]["frame"], 1395)

    def test_field_clock_and_burning_receiver(self):
        t = PinnedTables()
        event = dict(kind="blaze_s2_scene",frame=0,rows=7,cols=9,round_position=True,
            placement=dict(col=1,row=3,tile_z=-.2,direction="RIGHT"),
            enemy=dict(row=3,col=3,tile_z=0,prefab="enemy_1002_nsabr",level="NORMAL",hp_q32=50000*ONE,
                       arts_resistance_q32=20*ONE))
        for mod in ("X","Y"):
            card = resolve_caster_loadout(t,"烛煌",2,mod)
            fresh = execute_caster_event(t,card,event)
            rows = [(r["kind"],r["frame"]) for r in fresh["events"]]
            self.assertIn(("first_ready",391),rows)
            self.assertEqual(rows[-4:],[("projectile_release",416),("primary",417),("field_pulse",418),("field_pulse",447)])
            self.assertIsNone(fresh["receiver"]["burst"])
            broken = execute_caster_event(t,card,dict(event,initial_external_fire_q32=800*ONE))
            self.assertEqual(broken["receiver"]["burst"],"FIRE")
            self.assertGreater(broken["events"][-1]["burst_talent"]["damage_q32"],0)
            self.assertGreater(broken["source_hp_q32"],fresh["source_hp_q32"])

    def test_delayed_ammunition_and_burn_in_both_modules(self):
        t = PinnedTables()
        event = dict(kind="blaze_s3_scene",frame=0,rows=7,cols=9,placement=dict(col=1,row=3,direction="RIGHT"),
            enemy=dict(row=3,col=3,level="NORMAL",radius=.1,hp_q32=50000*ONE,arts_resistance_q32=20*ONE))
        for mod in ("X","Y"):
            card = resolve_caster_loadout(t,"烛煌",3,mod)
            fresh = execute_caster_event(t,card,event)
            release,hit = fresh["events"][-2:]
            self.assertEqual((release["frame"],release["remaining"],hit["frame"]),(313,24,323))
            self.assertIsNone(hit["elemental"])
            broken = execute_caster_event(t,card,dict(event,external_fire_before_first_attack_q32=1000*ONE))
            self.assertEqual(broken["ammunition_at_first_release"]["remaining"],24)
            self.assertGreater(broken["events"][-1]["elemental"]["damage_q32"],0)
            self.assertGreater(broken["events"][-1]["arts_damage_q32"],hit["arts_damage_q32"])


if __name__=="__main__":
    unittest.main()
