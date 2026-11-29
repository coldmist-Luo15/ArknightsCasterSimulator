"""Formal-stage regressions for Aphris S2 turns and S3 relay segments (CN V079)."""
import json
import unittest
from pathlib import Path

from arkengine.caster_stage import run_caster_stage
from arkengine.opening_scene import PinnedTables, load_opening_scene


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
HOST = "char_4229_aphris"


def request(name):
    return json.loads((EXAMPLES / (name + ".json")).read_bytes())


def events(result, kind):
    return [record for record in result["events"] if record["kind"] == kind]


class AphrisStageTests(unittest.TestCase):
    def test_allied_turns_follow_facing_independent_of_class(self):
        tables = PinnedTables()
        traces = []
        for name, unit in (("安赛尔", "char_212_ansel"), ("克洛丝", "char_124_kroos"),
                           ("阿消", "char_277_sqrrel"), ("苏苏洛", "char_298_susuro")):
            battle = request("S3-6-aphris-lin")
            battle["squad"][1] = dict(operator=name, skill=1, module=None)
            battle["actions"][1]["operator_id"] = unit
            battle["actions"].extend([
                dict(kind="move_ally", operator_id=unit, frame=1339, row=2, col=4, direction="LEFT"),
                dict(kind="move_ally", operator_id=unit, frame=1350, row=2, col=3, direction="LEFT"),
            ])
            result = run_caster_stage(tables, battle)
            changes = [(change["frame"], tuple(change["cells"][-1])) for change in result["beam_changes"]]
            self.assertEqual(changes, [(1235, (2, 0)), (1340, (0, 3)), (1355, (2, 0))])
            self.assertEqual(len(result["pulse_targets"]), 16)
            self.assertEqual(result["through_frame"], battle["end_frame"])
            traces.append((result["beam_changes"], result["pulse_targets"], result["hits"]))
        self.assertTrue(all(trace == traces[0] for trace in traces[1:]))

    def test_three_relays_from_deployment_to_stage_end(self):
        battle = request("S3-6-aphris-three-relays")
        result = run_caster_stage(PinnedTables(), battle)
        full = next(p for p in events(result, "relay_path") if p["frame"] == 970)
        self.assertEqual(full["relays"], ["straight", "bend", "second_bend"])
        self.assertEqual((max(full["bend_counts"]), max(full["extension_counts"])), (2, 3))
        spells = events(result, "beam_spell")
        self.assertEqual((len(spells), spells[-1]["remaining_ammo"]), (20, 0))
        first = events(result, "beam_impact")[0]
        self.assertEqual((spells[0]["frame"], first["frame"], first["extension_count"]), (1276, 1280, 3))
        end = events(result, "restore_default_mode")[0]["frame"]
        self.assertEqual({e["relay"] for e in events(result, "relay_withdraw") if e["frame"] == end},
                         {"straight", "bend", "second_bend"})
        self.assertGreater(events(result, "ordinary_beam_impact")[-1]["frame"], end)
        self.assertEqual((result["through_frame"], result["stop"], result["remaining_life"]), (3877, "stage_defeat", 0))

    def test_in_flight_segment_reads_current_extension_on_impact(self):
        for withdraw, extent, extra, ticks in ((False, 3, 1, 25), (True, 0, 0, 13)):
            with self.subTest(withdraw=withdraw):
                tables = PinnedTables()
                enemies = tables.read("levels/enemydata/enemy_database.json")["enemies"]
                slime = next(row for row in enemies if row["Key"] == "enemy_1007_slime_3")
                for row in slime["Value"]:
                    row["enemyData"]["attributes"]["maxHp"].update(m_defined=True, m_value=90000)
                battle = request("S3-6-aphris-three-relays")
                battle["end_frame"] = 1300
                if withdraw:
                    battle["actions"].append(dict(kind="relay_withdraw", relay="bend", frame=1278))
                result = run_caster_stage(tables, battle)
                self.assertEqual(events(result, "beam_spell")[0]["frame"], 1276)
                hit, = events(result, "beam_impact")
                self.assertEqual((hit["frame"], hit["extension_count"]), (1280, extent))
                extra_hits = events(result, "relay_extra_impact")
                self.assertEqual(len(extra_hits), extra)
                if extra:
                    self.assertEqual(extra_hits[0]["hp_before_q32"], hit["hp_after_q32"])
                effect, = events(result, "apply_sluggish")
                self.assertEqual((effect["target"], effect["duration_ticks"]), (hit["target"], ticks))
                self.assertEqual(result["through_frame"], 1300)

    def test_owner_death_releases_relays_and_stage_continues(self):
        battle = request("S3-6-aphris-three-relays")
        battle["incoming_hits"] = [dict(frame=1220, holder=HOST, source="controlled_enemy", incoming_after_defense=100000)]
        result = run_caster_stage(PinnedTables(), battle)
        self.assertEqual(events(result, "operator_defeated")[0]["frame"], 1220)
        self.assertEqual({e["relay"] for e in events(result, "relay_withdraw") if e["frame"] == 1220},
                         {"straight", "bend", "second_bend"})
        self.assertFalse(events(result, "beam_spell"))
        self.assertEqual(result["stop"], "stage_defeat")
        self.assertGreater(result["through_frame"], 1220)

    def test_redeployment_uses_new_direction_cost_and_skill_clock(self):
        battle = request("S3-6-aphris-three-relays")
        battle["clock"]["fragment_start_frame"] = 4000
        battle["end_frame"] = 3250
        place, _, button = battle["actions"][:3]
        battle["actions"] = [place, dict(kind="withdraw", operator_id=HOST, frame=700),
                             dict(place, frame=701), dict(place, frame=2700, direction="UP"),
                             dict(button, frame=2970)]
        result = run_caster_stage(PinnedTables(), battle)
        self.assertEqual([(e["frame"], e["paid"]) for e in events(result, "deploy")], [(620, 24), (2700, 36)])
        self.assertEqual(events(result, "deploy_rejected")[0]["reason"], "redeploy_cooldown")
        self.assertEqual(events(result, "relay_path")[-1]["cells"], [(6, 3), (7, 3)])
        self.assertEqual(events(result, "mode_switch")[0]["frame"], 3061)
        self.assertEqual(result["through_frame"], 3250)

    def test_last_kill_runs_to_victory(self):
        battle = request("S3-6-aphris-three-relays")
        tables = PinnedTables()
        level = load_opening_scene(stage_id=battle["stage_id"], tables=tables).level
        level["waves"][:] = level["waves"][:1]
        fragments = level["waves"][0]["fragments"]
        fragments[:] = fragments[:1]
        actions = fragments[0]["actions"]
        actions[:] = actions[:1]
        actions[0]["count"] = 1
        result = run_caster_stage(tables, battle)
        self.assertEqual(events(result, "beam_impact")[0]["frame"], 1280)
        self.assertEqual((result["through_frame"], result["stop"], result["remaining_life"]),
                         (1311, "stage_victory_projected", 3))
