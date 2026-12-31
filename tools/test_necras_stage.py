import json
from pathlib import Path
import unittest

from arkengine.caster_stage import run_caster_stage
from arkengine.opening_scene import PinnedTables, load_opening_scene


EXAMPLE = Path(__file__).resolve().parents[1] / "examples/4-2-necras-s3-withdraw.json"
OWNER = "char_450_necras"
TOKEN = "token_10043_necras_skeltn#"


def scenario(slot, *presses):
    request = json.loads(EXAMPLE.read_bytes())
    request["squad"][0]["skill"] = slot
    request["actions"] = [request["actions"][0], *(dict(kind="skill", operator_id=OWNER, frame=f) for f in presses)]
    return request


def events(report, kind):
    return [e for e in report["events"] if e["kind"] == kind]


def cluster(slot, *, wait=True):
    tables = PinnedTables()
    request = scenario(slot, *([715] if slot == 2 else []))
    level = load_opening_scene(stage_id=request["stage_id"], tables=tables).level
    wave = level["waves"][0]
    level["waves"] = [wave]
    fragment = wave["fragments"][0]
    wave["fragments"] = [fragment]
    foe = dict(fragment["actions"][0], count=9, interval=1/30, preDelay=3)
    fragment["actions"] = [foe]
    route = level["routes"][0]
    route["startPosition"] = dict(row=1, col=3)
    if wait:
        route["checkpoints"].insert(0, dict(route["checkpoints"][0], type="WAIT_FOR_SECONDS", time=15))
    enemies = tables.read("levels/enemydata/enemy_database.json")["enemies"]
    for row in next(e["Value"] for e in enemies if e["Key"] == foe["key"]):
        row["enemyData"]["attributes"]["maxHp"].update(m_defined=True, m_value=50000)
    if slot == 1:
        # Eight soldiers are near death. The ninth measures each successive explosion.
        request["ally_arts_hits"] = [dict(frame=710, target=f"w0-f0-a0-n{i}", source="ally", attack=49990)
                                     for i in range(8)]
    return tables, request


class NecrasStage(unittest.TestCase):
    def test_ordinary_servant_repeated_hits_use_its_own_attack_clock(self):
        result = run_caster_stage(PinnedTables(), dict(scenario(1, 850), end_frame=850))
        hits = [e["frame"] for e in events(result, "servant_hit") if e["source"] == "token_10043_necras_skeltn#1"]
        self.assertEqual(hits, [785, 839])

    def test_dragon_uses_its_bound_attack_over_consecutive_hits(self):
        tables, request = cluster(3)
        request.update(end_frame=1000, ally_arts_hits=[
            dict(frame=710, target="w0-f0-a0-n0", source="ally", attack=100000)])
        result = run_caster_stage(tables, request)
        dragon, = [e["servant"] for e in events(result, "servant_spawn") if e["dragon"]]
        hits = [e["frame"] for e in events(result, "servant_hit") if e["source"] == dragon]
        self.assertEqual(hits, [763, 839, 915, 991])

    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()

    def test_rekindle_reads_current_board_at_callback(self):
        for name, frame, col, when, position, dragon, finish in (
                ("keep", None, None, None, None, None, 3685),
                ("small", 1404, 2, 1405, (1, 4), False, 3693),
                ("dragon", 1404, 3, 1405, (1, 4), True, 3693),
                ("late", 1405, 3, 1558, (1, 3), True, 3685)):
            with self.subTest(name=name):
                request = scenario(3)
                if frame:
                    request["actions"].append(dict(kind="servant_withdraw", frame=frame, row=1, col=col))
                report = run_caster_stage(self.tables, request)
                self.assertTrue(any(e["frame"] == 1402 and e["aura"] == "servant" for e in events(report, "rekindle")))
                if when:
                    new = next(e for e in events(report, "servant_spawn") if e["servant"] == TOKEN+"4")
                    self.assertEqual((new["frame"], new["position"], new["dragon"], new["level"]),
                                     (when, position, dragon, 0))
                if name in ("keep", "late"):
                    self.assertIn((1405, TOKEN+"2"), [(e["frame"], e["servant"]) for e in events(report, "servant_upgrade")])
                self.assertEqual((report["stop"], report["remaining_life"], report["through_frame"]),
                                 ("stage_defeat", 0, finish))

    def test_s1_cluster_with_frame_by_frame_withdrawals(self):
        for wait in (True, False):
            with self.subTest(wait=wait):
                self.check_s1_cluster(wait)

    def check_s1_cluster(self, wait):
        tables, request = cluster(1, wait=wait)
        hold = run_caster_stage(tables, request)
        frames = [719, 720, 721, 722, 725, 728, 731]
        request["actions"].extend(dict(kind="servant_withdraw", frame=f, servant=TOKEN+str(i))
                                  for i, f in enumerate(frames, 1))
        moved = run_caster_stage(tables, request)
        def hits(report):
            return [e["frame"] for e in events(report, "servant_blast")
                    if e["target"] == "w0-f0-a0-n8" and e["frame"] <= 734]
        self.assertEqual(sum(e["frame"] == 713 and e["hp_after_q32"] == 0 for e in events(moved, "servant_blast")), 7)
        self.assertEqual([e["frame"] for e in events(moved, "servant_leave") if e["reason"] == "manual"], frames)
        if wait:
            # The waiting node carries a nonzero position. All eight deaths stay in row 1.
            self.assertEqual(events(hold,"servant_spawn")[0]["position"], (1,3))
            self.assertEqual(hits(hold), list(range(713,729,3)))
            self.assertEqual(hits(moved), list(range(713,735,3)))
            end = (1006,975)
        else:
            self.assertEqual(events(hold,"servant_spawn")[0]["position"], (3,3))
            self.assertEqual(hits(hold), [713, 728])
            self.assertEqual(hits(moved), [713, 722, 725, 728, 731, 734])
            end = (1789,1357)
        self.assertEqual([(r["stop"], r["through_frame"]) for r in (hold, moved)],
                         [("stage_victory_projected", f) for f in end])

    def test_queued_tile_rechecked_at_generation(self):
        request = scenario(3)
        request.update(end_frame=800, tile_build_events=[
            dict(frame=736, row=1, col=3, changes={"extraBuildable": False}),
            dict(frame=737, row=1, col=3, changes={"extraBuildable": True})])
        result = run_caster_stage(self.tables, request)
        first, second = events(result, "servant_tile_selected")
        self.assertEqual((first["frame"], first["preferred"]), (736, (1, 3)))
        self.assertNotIn((1, 3), first["available"])
        self.assertIn((1, 3), second["available"])
        self.assertEqual(result["through_frame"], 800)

    def test_s1_button_resummons_normal_and_upgraded(self):
        result = run_caster_stage(self.tables, scenario(1, 600, 1200, 1800, 2400))
        self.assertEqual(len(events(result, "necras_skill_end")), 4)
        recalled = [e for e in events(result, "servant_leave") if e["reason"] == "resummon"]
        self.assertEqual({e["level"] for e in recalled}, {0, 1})
        self.assertTrue(any(e["frame"] == 651 for e in events(result, "servant_explosion")))
        self.assertEqual((result["stop"], result["through_frame"]), ("stage_defeat", 3685))

    def test_s2_death_and_independent_links(self):
        result = run_caster_stage(self.tables, scenario(2, 715, 1655, 2400))
        self.assertTrue(any(e["count"] == 2 for e in events(result, "tether_death_summons")))
        self.assertEqual((result["stop"], result["through_frame"]), ("stage_defeat", 3693))
        tables, request = cluster(2)
        key = "w0-f0-a0-n0"
        request["enemy_target_flags"] = [dict(target=key, flag="LEVITATE", start_frame=750, end_frame=760)]
        request["operator_status_effects"] = [dict(flag="FROZEN", start_frame=810, end_frame=820)]
        links = run_caster_stage(tables, request)
        self.assertEqual([e["sleeping"] for e in events(links, "tether_attach")], [True, True])
        self.assertEqual([(e["target"], e["frame"]) for e in events(links, "tether_end")],
                         [(key, 750), ("w0-f0-a0-n1", 810)])
        self.assertEqual([e["frame"] for e in events(links, "tether_hit") if e["target"] != key],
                         [735, 750, 765, 780, 795])

    def test_s3_three_strikes_sacrifice_and_six_levels(self):
        request = scenario(3, 1150, 1940)
        request["stage_id"] = "sub_03-3-1"
        request["actions"][0].update(row=5, col=7, direction="LEFT")
        report = run_caster_stage(self.tables, request)
        self.assertEqual([e["number"] for e in events(report, "necras_s3_volley")], [1, 2, 3]*2)
        milestones = [(e["level"], e["capacity"]) for e in events(report, "dragon_upgrade")]
        self.assertIn((3, 3), milestones)
        self.assertIn((6, 4), milestones)
        self.assertTrue(events(report, "necras_s3_hit"))
        self.assertEqual((report["stop"], report["through_frame"]), ("stage_defeat", 2610))
