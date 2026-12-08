import json
from pathlib import Path
import unittest

from arkengine.caster_catalog import HAZE, IRIS, resolve_caster_loadout
from arkengine.caster_model import run_caster
from arkengine.caster_stage import run_caster_stage
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables, load_opening_scene
from arkengine.replay_scope import combat_scope
from tools.caster_damage_benchmark import ENEMY, STAGE, TARGET, scenario, target_tables


def fixture(uid, *, module="X", count=1, **progression):
    tables = target_tables("V079", 1000, 50)
    card = resolve_caster_loadout(tables, uid, 2, module, **progression)
    request, start, _ = scenario(card, 17)
    request["squad"] = [dict(operator=uid, skill=2, module=module, **progression)]
    scene = load_opening_scene(tables=tables, stage_id=STAGE)
    scene.level["waves"][0]["fragments"][0]["actions"][0].update(count=count, interval=0.)
    return tables, request, start, card


def events(report, kind):
    return [e for e in report["events"] if e["kind"] == kind]


class IrisHazeStageTests(unittest.TestCase):
    def test_skill_choices_use_the_same_target_gate_as_the_stage(self):
        tables = PinnedTables()
        state = dict(owner_state="idle", triggerable=True, sp=30)
        for uid, sp, needs_target in ((IRIS,30,True), (HAZE,25,False)):
            entry = dict(loadout=dict(operator=uid, skill=2), state=dict(state, sp=sp))
            request = dict(frame=700, moment="after_tick", squad_state=[entry])
            initial = run_caster(tables, request)["operators"][0]
            self.assertEqual(initial["needs"], ["trigger_search_passed"] if needs_target else [])
            for found in (False, True):
                entry["state"]["trigger_search_passed"] = found
                actions = run_caster(tables, request)["operators"][0]["player_actions"]
                self.assertEqual("activate_skill" in actions, found or not needs_target)

    def test_two_sleep_projectiles_staggered_wakes_and_area_damage(self):
        tables, request, press, _ = fixture(IRIS, count=3)
        early, late = "w0-f0-a0-n2", "w0-f0-a0-n1"
        request["enemy_status_resistance"] = [dict(target=early, start_frame=0, end_frame=2000, remaining_ratio=.5)]
        report = run_caster_stage(tables, request)
        sleep = events(report, "iris_sleep")
        self.assertEqual({e["target"] for e in sleep}, {early, late})
        missiles = [e for e in events(report, "projectile_release") if e["packet"] == "sleep"]
        self.assertEqual([e["frame"] for e in missiles], [press+12]*2)
        self.assertTrue(all(e["frame"] > missiles[0]["frame"] for e in sleep))
        wake = {e["target"]:e["until"] for e in sleep}
        self.assertLess(wake[early], wake[late])
        hits = events(report, "iris_wake_hit")
        self.assertEqual({e["target"] for e in hits if e["frame"] == wake[early]}, {early, TARGET})
        self.assertEqual({e["target"] for e in hits if e["frame"] == wake[late]}, {early, late, TARGET})
        self.assertTrue(all(e["attack_q32"] == 4548*ONE for e in hits))
        self.assertGreater(report["through_frame"], wake[late])

    def test_sleep_immunity_and_existing_sleep_spend_no_sp(self):
        for already_asleep in (True, False):
            with self.subTest(already_asleep=already_asleep):
                tables, request, press, card = fixture(IRIS)
                if already_asleep:
                    request["enemy_target_flags"] = [dict(target=TARGET, flag="SLEEPING", start_frame=press-1, end_frame=press+10)]
                else:
                    scene = load_opening_scene(tables=tables, stage_id=STAGE)
                    scene.enemies[ENEMY]["attributes"]["sleepImmune"].update(m_defined=True, m_value=True)
                report = run_caster_stage(tables, dict(request, end_frame=press+24))
                self.assertEqual(events(report, "skill_rejected")[0]["reason"], "no_sleep_target")
                self.assertFalse(events(report, "cast_commit"))
                self.assertEqual(report["sp"], card["skill_row"]["spData"]["spCost"])

    def test_sleep_cast_cancellation_withdrawal_and_target_death(self):
        for phase in ("before_release", "asleep", "target_defeated"):
            with self.subTest(phase=phase):
                tables, request, press, _ = fixture(IRIS)
                if phase == "target_defeated":
                    request["ally_arts_hits"] = [dict(frame=press+50, target=TARGET, source="ally",
                                                      can_hit_sleeping=True, attack=3_000_000)]
                else:
                    request["actions"].append(dict(kind="withdraw", operator_id=IRIS,
                                                   frame=press+(4 if phase == "before_release" else 50)))
                report = run_caster_stage(tables, request)
                self.assertEqual(bool(events(report, "iris_sleep")), phase != "before_release")
                self.assertFalse(events(report, "iris_wake_burst"))
                if phase == "before_release":
                    self.assertFalse(any(e.get("packet") == "sleep" for e in events(report, "projectile_release")))

    def test_mystic_storage_talent_and_mounts(self):
        for module, capacity, multiplier in ((None, 3, 1.34), ("X", 4, 1.42)):
            with self.subTest(module=module):
                tables, request, press, card = fixture(IRIS, module=module)
                report = run_caster_stage(tables, dict(request, actions=request["actions"][:1], end_frame=press))
                bolts = events(report, "projectile_release")
                volley = [e for e in bolts if e["frame"] == bolts[0]["frame"]]
                self.assertEqual([e["mount"] for e in volley], [2,6,8,9,5][:capacity+1])
                hits = events(report, "projectile_hit")
                primary = next(e for e in hits if e["packet"] == "primary")
                stored = next(e for e in hits if e["packet"] == "stored")
                self.assertEqual(primary["attack_q32"], card["panel_attributes"]["atk"]*ONE)
                self.assertAlmostEqual(stored["attack_q32"]/primary["attack_q32"], multiplier, places=6)

    def test_haze_hp_ratio_after_hits_and_healing_and_next_round(self):
        tables, request, press, _ = fixture(HAZE)
        request["incoming_hits"] = [dict(frame=press+offset, holder=HAZE, source="enemy", damage_type="PHYSICAL",
                                         incoming_after_defense=amount) for offset, amount in ((-1,152),(30,60))]
        request["ally_heals"] = [dict(frame=press+35, target=HAZE, amount=20)]
        request["actions"].append(dict(kind="skill", operator_id=HAZE, frame=press+755))
        report = run_caster_stage(tables, request)
        start, = events(report, "haze_skill_start")
        end, = events(report, "haze_skill_end")
        self.assertEqual((start["frame"], start["source_hp_q32"], start["max_hp_q32"]), (press+1,342*ONE,380*ONE))
        self.assertEqual((end["frame"], end["source_hp_q32"], end["max_hp_q32"]), (press+752,1208*ONE,1520*ONE))
        self.assertEqual((start["attack_speed"], end["attack_speed"]), (160,100))
        self.assertAlmostEqual(start["attack_q32"]/ONE, 1092.8, places=4)
        self.assertTrue(any(e["frame"] > end["frame"] for e in events(report, "attack_start")))
        self.assertEqual(events(report, "skill_rejected")[-1]["reason"], "sp_not_ready")

    def test_haze_talent_on_current_hit_shared_duration_and_personal_penetration(self):
        for module, progression, ratio, pen in ((None, dict(elite=1, potential=1, skill_level=7), .1, 0),
                                                (None, {}, .23, 0), ("X", {}, .30, 10)):
            with self.subTest(module=module, progression=progression):
                tables, request, press, _ = fixture(HAZE, module=module, **progression)
                request.update(actions=request["actions"][:1], end_frame=press+65)
                baseline = run_caster_stage(tables, request)
                mark = events(baseline, "haze_res_down")[0]
                first = events(baseline, "projectile_hit")[0]
                self.assertEqual(mark["frame"], first["frame"])
                self.assertAlmostEqual(first["effective_res_q32"]/ONE, 50*(1-ratio)-pen, places=5)
                request["ally_arts_hits"] = [dict(target=TARGET, frame=f, source="ally", attack=1000)
                                            for f in (first["frame"]+1, mark["until"])]
                tables.begin_scene()
                report = run_caster_stage(tables, request)
                ally = events(report, "ally_arts_impact")
                self.assertAlmostEqual(ally[0]["damage_q32"]/ONE, 1000*(1-.5*(1-ratio)), places=4)
                self.assertAlmostEqual(ally[1]["damage_q32"]/ONE, 500, places=4)

    def test_0_4_both_operators_reach_settlement(self):
        path = Path(__file__).resolve().parents[1]/"examples/0-4-iris-haze-s2.json"
        request = json.loads(path.read_bytes())
        tables = PinnedTables()
        report = run_caster_stage(tables, request)
        scope = combat_scope(tables, request, report)
        self.assertEqual((scope["status"], report["stop"], report["remaining_life"]),
                         ("observed", "stage_victory_projected", 15))
        self.assertEqual(len(report["scheduler_release_frames"]), 24)
        self.assertEqual({e["source"] for e in events(report, "cast_commit")}, {IRIS, HAZE})
        self.assertTrue(all(a["positive_hits"] > 0 for a in scope["operators"]))
        self.assertGreater(report["through_frame"], events(report, "haze_skill_end")[-1]["frame"])

    def test_haze_can_cast_without_a_target_and_redeploy_resets_hp_and_sp(self):
        tables, request, press, card = fixture(HAZE)
        request["clock"]["fragment_start_frame"] = press+400
        deploy = request["actions"][0]
        second = press+2700
        request["end_frame"] = second+12
        request["actions"] += [dict(kind="withdraw", frame=press+20, operator_id=HAZE),
                               dict(deploy, frame=second), dict(kind="skill", operator_id=HAZE, frame=second+10)]
        report = run_caster_stage(tables, request)
        self.assertEqual([e["frame"] for e in events(report, "haze_skill_start")], [press+1])
        self.assertFalse(any(e["frame"] < press+20 for e in events(report, "attack_start")))
        self.assertEqual([e["frame"] for e in events(report, "deployed")], [1, second])
        self.assertEqual(report["source_hp_q32"], card["panel_attributes"]["maxHp"]*ONE)
        self.assertEqual(report["sp"], 0)

    def test_in_flight_haze_projectile_keeps_cached_attack_after_withdrawal(self):
        tables, request, press, card = fixture(HAZE)
        request.update(end_frame=press, actions=request["actions"][:1])
        baseline = run_caster_stage(tables, request)
        release = events(baseline, "projectile_release")[0]["frame"]
        request["actions"].append(dict(kind="withdraw", operator_id=HAZE, frame=release))
        tables.begin_scene()
        report = run_caster_stage(tables, request)
        impact, = events(report, "projectile_hit")
        self.assertGreater(impact["frame"], release)
        self.assertEqual(impact["attack_q32"], card["panel_attributes"]["atk"]*ONE)
        self.assertEqual(impact["effective_res_q32"], 50*ONE)
        self.assertFalse(events(report, "haze_res_down"))

    def test_haze_input_phase_changes_hp_cap_before_enemy_hit(self):
        for phase, hp in (("input", 340), ("after_tick", 370)):
            with self.subTest(phase=phase):
                tables, request, press, _ = fixture(HAZE)
                request["actions"][-1]["phase"] = phase
                request.update(end_frame=press+1, incoming_hits=[dict(frame=press, holder=HAZE, source="enemy",
                                      damage_type="PHYSICAL", incoming_after_defense=40)])
                report = run_caster_stage(tables, request)
                self.assertEqual(report["source_hp_q32"], hp*ONE)


if __name__ == "__main__":
    unittest.main()
