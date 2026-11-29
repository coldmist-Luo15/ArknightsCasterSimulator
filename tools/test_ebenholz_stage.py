import json
import unittest
from pathlib import Path

from arkengine.caster_stage import run_caster_stage
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables, load_opening_scene


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
EBEN = "char_4046_ebnhlz"


class CasterFrameStage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()

    def test_4_2_storage_release_and_stage_end(self):
        for module, frame, extra in (("X", 1072, 5), ("Y", 1071, 4), ("D", 1072, 4), (None, 1072, 4)):
            with self.subTest(module=module):
                request = json.loads((EXAMPLES / "4-2-ebenholz-s3-x.json").read_bytes())
                request["squad"][0]["module"] = module
                report = run_caster_stage(self.tables, request)
                volley = next(e for e in report["events"] if e["kind"] == "volley_released" and e["mode"] == "S3")
                self.assertEqual((volley["frame"], volley["enemy_level"], volley["main_fired"], volley["extra_fired"]),
                                 (frame, "ELITE", 1, extra))
                self.assertIn("skill_natural_end", {e["kind"] for e in report["events"]})
                self.assertEqual((report["through_frame"], report["remaining_life"]), (1803, 0))

    def test_in_flight_immunity_and_release_cancellation(self):
        request = json.loads((EXAMPLES / "4-2-ebenholz-s3-x.json").read_bytes())
        request.pop("scene_model")
        target = "w0-f0-a3-n0"
        def run(flag, start, end):
            span = dict(target=target, flag=flag, start_frame=start, end_frame=end)
            result = run_caster_stage(self.tables, dict(request, end_frame=1110, enemy_target_flags=[span]))
            self.assertEqual(result["through_frame"], 1110)
            return [e for e in result["events"] if e.get("target") == target]
        immune = run("INVINCIBLE", 1073, 1095)
        self.assertEqual(sum(e["kind"] == "projectile_impact" and e["frame"] == 1075 for e in immune), 6)
        self.assertFalse(any(e["kind"] == "arts_damage" and e["frame"] == 1075 for e in immune))
        hidden = run("TARGET_FREE", 1069, 1073)
        shots = [(e["frame"], e["extra_fired"]) for e in hidden if e["kind"] == "volley_released"]
        self.assertEqual(shots, [(1084, 5)])

    def test_delta_burst_continues_through_recovery_and_stage_end(self):
        request = json.loads((EXAMPLES / "4-2-ebenholz-s3-x.json").read_bytes())
        request["squad"][0]["module"] = "D"
        tables = PinnedTables()
        level = load_opening_scene(stage_id=request["stage_id"], tables=tables).level
        elite = level["waves"][0]["fragments"][0]["actions"][3]["key"]
        enemies = tables.read("levels/enemydata/enemy_database.json")["enemies"]
        for row in next(e["Value"] for e in enemies if e["Key"] == elite):
            row["enemyData"]["attributes"]["maxHp"].update(m_defined=True, m_value=90000)
        result = run_caster_stage(tables, request)
        self.assertEqual([(e["frame"], e["kind"]) for e in result["events"] if e["kind"] in ("burst_start", "burst_end")],
                         [(1075, "burst_start"), (1526, "burst_end")])
        self.assertEqual(sum(e["kind"] == "elemental_hp" for e in result["events"]), 15)
        self.assertEqual((result["through_frame"], result["remaining_life"]), (1803, 0))

    def test_lin_s2_keeps_broken_ally_barrier_on_exit_and_reentry(self):
        request = json.loads((EXAMPLES / "1-9-lin-s2-y.json").read_bytes())
        request.update(stage_id="sub_03-3-1", end_frame=1460)
        request["squad"][1] = dict(operator=EBEN, skill=3, module="D")
        request["clock"]["fragment_start_frame"] = 490
        request["actions"][0].update(row=2, col=3)
        request["actions"][1].update(operator_id=EBEN, frame=1200, row=3, col=3)
        request["actions"][2]["frame"] = 1300
        for frame, row, col in ((1350, 1, 0), (1390, 3, 3)):
            request["actions"].append(dict(kind="move_ally", operator_id=EBEN, frame=frame, row=row, col=col))
        request["incoming_hits"] = [
            dict(holder=EBEN, frame=f, source="test_packet", damage_type="PURE", attack=350) for f in (1360, 1400)]
        report = run_caster_stage(self.tables, request)
        hits = [e for e in report["events"] if e.get("source") == "test_packet"]
        self.assertEqual([(e["absorbed_q32"] // ONE, e["hp_loss_q32"] // ONE) for e in hits],
                         [(200, 150), (0, 350)])
        self.assertEqual(report["through_frame"], 1460)
