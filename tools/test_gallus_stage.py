import json
from pathlib import Path
import unittest

from arkengine.caster_catalog import GALLUS, resolve_caster_loadout
from arkengine.caster_stage import run_caster_stage
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables, load_opening_scene


def opening():
    return json.loads((Path(__file__).resolve().parents[1] / "examples/1-9-gallus.json").read_bytes())


def events(result, kind):
    return [event for event in result["events"] if event["kind"] == kind]


class GallusStageTests(unittest.TestCase):
    def test_full_potential_talent_and_in_flight_hit_across_mode_change(self):
        tables = PinnedTables()
        card = resolve_caster_loadout(tables, "GALLUS²")
        self.assertEqual((card["elite"], card["level"], card["potential"], card["skill"], card["module"]),
                         (0, 30, 6, None, None))
        self.assertEqual(card["base_talents"][0]["name"], "“来抓我啊”·VI")
        self.assertEqual((card["panel_attributes"]["cost"], card["panel_attributes"]["respawnTime"]), (3, 200))
        result = run_caster_stage(tables, opening())
        self.assertEqual(result["slots"], 0)
        self.assertEqual([(e["frame"], e["buffs"]) for e in events(result, "gallus_card_buffs")],
                         [(0, ["supmech_t[flag]"]), (450, []), (1793, ["supmech_t[flag]"])])
        self.assertEqual((result["stop"], result["through_frame"], result["remaining_life"]), ("stage_defeat", 2334, 0))
        hits = events(result, "gallus_hit")
        self.assertEqual(len(hits), 18)
        self.assertEqual((hits[0]["born"], hits[0]["frame"]), (522, 526))
        self.assertIn((1044, 1052), [(e["born"], e["frame"]) for e in hits])
        self.assertEqual(events(result, "gallus_talent_end")[0]["frame"], 1051)
        self.assertTrue(all(e["frame"] < 1051 for e in events(result, "gallus_mark")))
        self.assertEqual(events(result, "operator_defeated")[0]["frame"], 1793)

    def test_spread_then_reuse_normal_priority_when_both_enemies_are_marked(self):
        tables = PinnedTables()
        request = opening()
        request["actions"][0].update(frame=100, row=2, col=2, direction="UP")
        request["end_frame"] = 254
        level = load_opening_scene(stage_id=request["stage_id"], tables=tables).level
        level["waves"][0]["fragments"][0]["actions"][0].update(count=2, interval=0)
        marks = events(run_caster_stage(tables, request), "gallus_mark")
        self.assertEqual([(e["frame"], e["target"], e["refresh"]) for e in marks],
                         [(157, "w0-f0-a0-n0", False), (205, "w0-f0-a0-n1", False), (253, "w0-f0-a0-n0", True)])

    def test_first_hit_refresh_and_shared_resistance_after_withdrawal(self):
        tables = PinnedTables()
        request = opening()
        request["actions"][0].update(frame=100, row=2, col=2, direction="UP")
        request["actions"].append(dict(operator_id=GALLUS, kind="withdraw", frame=210))
        soldier = next(e for e in tables.read("levels/enemydata/enemy_database.json")["enemies"]
                       if e["Key"] == "enemy_1002_nsabr")
        attributes = soldier["Value"][0]["enemyData"]["attributes"]
        attributes["maxHp"].update(m_defined=True, m_value=90000)
        attributes["magicResistance"].update(m_defined=True, m_value=40)
        target = "w0-f0-a0-n0"
        request["ally_arts_hits"] = [dict(frame=f, source="ally", target=target, attack=1000) for f in (158, 206, 505, 506)]
        result = run_caster_stage(tables, request)
        self.assertEqual([e["refresh"] for e in events(result, "gallus_mark")], [False, True])
        self.assertEqual([round(e["damage_q32"] / ONE, 2) for e in events(result, "gallus_hit")], [207.2, 207.2])
        self.assertEqual([(e["frame"], round(e["damage_q32"] / ONE)) for e in events(result, "ally_arts_impact")],
                         [(158, 700), (206, 700), (505, 700), (506, 600)])
        self.assertEqual([e["frame"] for e in result["element_events"][target] if e["kind"] == "gallus_mark_expired"], [506])
        self.assertEqual((result["stop"], result["through_frame"]), ("stage_defeat", 2334))

    def test_redeployment_starts_another_talent_on_the_same_stage_clock(self):
        request = opening()
        place = request["actions"][0]
        place["frame"] = 100
        request["clock"]["fragment_start_frame"] = 5800
        request["actions"].extend([dict(operator_id=GALLUS, kind="withdraw", frame=150),
                                   dict(place, frame=300), dict(place, frame=6200)])
        result = run_caster_stage(PinnedTables(), request)
        self.assertEqual([e["frame"] for e in events(result, "gallus_deploy")], [100, 6200])
        self.assertEqual(events(result, "deploy_rejected")[0]["reason"], "redeploy_cooldown")
        self.assertTrue(any(6200 < e["frame"] < 6801 for e in events(result, "gallus_mark")))
        self.assertEqual((result["stop"], result["through_frame"], result["remaining_life"]), ("stage_defeat", 8134, 0))


if __name__ == "__main__":
    unittest.main()
