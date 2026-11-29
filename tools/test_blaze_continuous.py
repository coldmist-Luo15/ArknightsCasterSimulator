import json
from pathlib import Path
import unittest

from arkengine.caster_stage import run_caster_stage
from arkengine.elemental_casters import BLAZE
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables


def scenario(slot, module):
    filename = "1-9-blaze-s2-x.json" if slot == 2 else "1-9-blaze-s3-y.json"
    request = json.loads((Path(__file__).resolve().parents[1] / "examples" / filename).read_bytes())
    request["squad"][0]["module"] = module
    return request


def events(run, kind):
    return [e for e in run["events"] if e["kind"] == kind]


def durable_soldier(tables):
    database = tables.read("levels/enemydata/enemy_database.json")["enemies"]
    soldier = next(row for row in database if row["Key"] == "enemy_1002_nsabr")
    soldier["Value"][0]["enemyData"]["attributes"]["maxHp"].update(m_defined=True, m_value=90000)


class BlazeContinuousTests(unittest.TestCase):
    def test_four_loadouts_and_redeployment_reach_stage_settlement(self):
        tables = PinnedTables()
        for slot, mod, frame, life in ((2, "X", 5362, 0), (2, "Y", 5362, 0),
                                       (3, "X", 5300, 0), (3, "Y", 5800, 4)):
            for redeploy in (False, True):
                with self.subTest(skill=slot, module=mod, redeploy=redeploy):
                    request = scenario(slot, mod)
                    shift = 2700 if redeploy else 0
                    if redeploy:
                        place, *buttons = request["actions"]
                        request["clock"]["fragment_start_frame"] += shift
                        request["actions"] = [place, dict(kind="withdraw", operator_id=BLAZE, frame=530),
                                              dict(place, frame=3200), *[dict(b, frame=b["frame"]+shift) for b in buttons]]
                    run = run_caster_stage(tables, request)
                    self.assertEqual((run["through_frame"], run["remaining_life"]), (frame+shift, life))
                    self.assertEqual(run["stop"], "stage_victory_projected" if life else "stage_defeat")
                    self.assertEqual([e["frame"] for e in events(run, "deployed")], [500, 3200] if redeploy else [500])
                    self.assertGreater(events(run, "skill_mode")[0]["frame"], 3200 if redeploy else 500)
                    self.assertTrue(events(run, "burning_tile_pulse" if slot == 2 else "skill_projectile_hit"))
                    if slot == 3:
                        self.assertTrue(events(run, "reborn_end"))
                    if slot == 3 and mod == "Y":
                        self.assertTrue(events(run, "reborn_stun"))
                        self.assertTrue(events(run, "reborn_retaliation"))

    def test_global_fire_break_reloads_and_shell_lands_after_discard(self):
        tables = PinnedTables()
        durable_soldier(tables)
        request = scenario(3, "X")
        request["actions"] = request["actions"][:2] + [dict(request["actions"][1], frame=2057)]
        request["element_hits"] = [dict(frame=2055, target="w0-f0-a0-n0", element="FIRE", amount=1000, source="ally")]
        run = run_caster_stage(tables, request)
        recovered, = events(run, "ammo_recovered")
        self.assertEqual((recovered["frame"], recovered["actual"], recovered["remaining"]), (2055, 2, 25))
        self.assertEqual(events(run, "restore_default_attack")[0]["frame"], 2059)
        self.assertEqual([e["kind"] for e in run["events"] if e["frame"] == 2062 and e["kind"].endswith("hit")],
                         ["skill_element_hit", "skill_projectile_hit"])
        self.assertEqual((run["through_frame"], run["remaining_life"]), (3936, 0))

    def test_lethal_self_cost_can_recover_or_die_while_downed(self):
        for lethal in (False, True):
            with self.subTest(lethal=lethal):
                request = scenario(2, "Y")
                hits = [(2208, 1620), (2250, 300)] + ([(2252, 99999)] if lethal else [])
                request["incoming_hits"] = [dict(frame=f, source="w0-f0-a1-n0", holder=BLAZE,
                                                 damage_type="PHYSICAL", incoming_after_defense=n) for f, n in hits]
                request["ally_heals"] = [dict(frame=2260, target=BLAZE, source="medic", amount=10000)]
                request["owner_channel_events"] = [dict(frame=2261, kind="stunned", end_frame=3500)]
                run = run_caster_stage(PinnedTables(), request)
                self.assertEqual(events(run, "burning_tiles_cleared")[0]["frame"], 2209)
                self.assertEqual(events(run, "reborn_start")[0]["barrier_q32"], 6000 * ONE)
                self.assertEqual(events(run, "reborn_barrier")[0]["remaining_q32"], 5700 * ONE)
                if lethal:
                    self.assertEqual(events(run, "operator_defeated")[0]["frame"], 2252)
                    self.assertEqual((run["through_frame"], run["remaining_life"]), (3936, 0))
                else:
                    self.assertEqual(events(run, "ally_heal")[0]["heal_q32"], 0)
                    self.assertEqual(events(run, "reborn_control_immune")[0]["frame"], 2261)
                    self.assertEqual(events(run, "reborn_sp")[0]["gained"], 8)
                    self.assertEqual(events(run, "reborn_end")[0]["frame"], 2909)
                    self.assertEqual((run["through_frame"], run["remaining_life"]), (5486, 0))

    def test_y_recovery_advances_while_bursting_enemy_is_in_range(self):
        tables = PinnedTables()
        durable_soldier(tables)
        request = scenario(2, "Y")
        request["actions"] = request["actions"][:1]
        request["clock"]["fragment_start_frame"] = 0
        request["end_frame"] = 730
        before = run_caster_stage(tables, request)
        request["element_hits"] = [dict(frame=560, target="w0-f0-a0-n0", element="FIRE", amount=1000, source="ally")]
        after = run_caster_stage(tables, request)
        self.assertEqual((before["sp"], after["sp"]), (30, 31))


if __name__ == "__main__":
    unittest.main()
