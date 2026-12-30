"""从空编队到实际结算，验证小队、地图手牌、折线与召唤物能被主动使用。"""

import itertools
import unittest
from collections import Counter
from pathlib import Path

from arkengine.area_caster_skills import APHRIS
from arkengine.caster_drone_chain_mystic import LAPPLAND
from arkengine.elemental_casters import NECRAS
from arkengine.recal_scene import DEVICE, ORIGINAL_H5, STAGE_ID
from tools.axis_compare import clean, settled
from tools.axis_document import load_document
from tools.axis_draft import default_pool, draft
from tools.axis_experiment import sample_pairs
from tools.axis_jammer import propose
from tools.axis_review import ReplayRunner
from tools.axis_search import simplify
from tools.axis_search_log import preflight
from tools.axis_solve import audit_options
from tools.eval_seeds import read_json


def profile(stage, uid, skill):
    return next(p for p in default_pool(stage) if (p["operator_id"], p["skill"]) == (uid, skill))


def replay(plan, base):
    q = audit_options(plan["request"])
    load_document(q)
    runner = ReplayRunner(q, [], digest=True)
    row = runner.run(1, sample_pairs(q, "random", 1, base)[0])
    counts = Counter(e["kind"] for e in runner.report.get("events", []))
    return row, counts


class CompactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.context = {}
        cls.plan = draft(ORIGINAL_H5, context=cls.context, limit=4)
        cls.by_kind = {p["strategy"]: p for p in cls.plan["plans"]}

    def test_maps_and_actions_from_empty_roster(self):
        self.assertEqual(len(self.plan["plans"]), 4)
        self.assertTrue({"compact", "reserve_finish", "relay"} <= self.by_kind.keys())
        text = preflight(self.plan, ("一", "二", "三", "四"))
        for phrase in ("干扰装置", "重铺", "普攻接手"):
            self.assertIn(phrase, text)
        plan = self.by_kind["reserve_finish"]
        q = plan["request"]
        self.assertEqual(len(q["squad"]), 2)
        self.assertNotIn("recal_rune_ids", q)
        deps = [a for a in q["actions"] if a["kind"] == "deploy"]
        self.assertEqual(len({(a["row"], a["col"]) for a in deps}), len(deps))
        self.assertEqual(sum(a["operator_id"] == DEVICE for a in deps), 2)
        self.assertEqual(
            len([a for a in q["actions"] if any(t["type"] == "enemy_spawn" for t in a["when"]["all"])]), 1
        )
        row, _ = replay(plan, 3215109)
        self.assertTrue(clean(row), row.get("first_leak"))
        self.assertEqual(len(row["killed_at"]), len(self.plan["tasks"]))
        self.assertEqual(row["stop"], "stage_victory_projected")
        self.assertFalse(row["rejected"])
        self.assertEqual(row["axis_decisions"][1]["frame"], 601)

    def test_caps_locks_and_exclusions_are_binding(self):
        pool = [
            dict(profile(ORIGINAL_H5, LAPPLAND, 3), row=5, col=6, direction="DOWN"),
            profile(ORIGINAL_H5, APHRIS, 3),
        ]
        locked = draft(
            ORIGINAL_H5, pool=pool, required=[LAPPLAND], excluded=[APHRIS], max_operators=1, slots=1
        )
        for p in locked["plans"]:
            members = p["people"]
            self.assertEqual(
                [(u["operator_id"], u["tile"], u["direction"]) for u in members], [(LAPPLAND, "F7", "DOWN")]
            )
            self.assertLessEqual(p["slots"], 1)
            self.assertFalse(any(a["kind"] == "relay_deploy" for a in p["request"]["actions"]))
        self.assertEqual(len(draft(ORIGINAL_H5, pool=pool, limit=1)["plans"]), 1)
        rules = read_json(Path(__file__).parent / "fixtures/recal/seed-replay.json")["recal_rune_ids"]
        data = draft(STAGE_ID, pool=pool, min_operators=2, max_operators=2, recal_rune_ids=rules, limit=3)
        self.assertEqual(len(data["tasks"]), 64)
        for p in data["plans"]:
            self.assertEqual(len(p["people"]), 2)
            self.assertEqual(p["request"]["recal_rune_ids"], rules)
            load_document(p["request"])

    def test_beam_reload_and_linked_simplification(self):
        plan = self.by_kind["relay"]
        self.assertEqual([(p["operator_id"], p["skill"]) for p in plan["people"]], [(APHRIS, 3)])
        q = plan["request"]
        casts = [(i, a) for i, a in enumerate(q["actions"]) if a["kind"] == "skill"]
        self.assertGreaterEqual(len(casts), 2)
        groups = {}
        for a in q["actions"]:
            if a["kind"] == "relay_deploy":
                groups.setdefault(a["when"]["start"], []).append(a)
        for n, (idx, a) in enumerate(casts):
            t = a["when"]
            links = groups[t["start"]]
            self.assertLessEqual(len(links), 3)
            self.assertTrue(
                all(x["when"]["all"] == t["all"] and x["when"]["delay"] > t["delay"] for x in links)
            )
            if n + 1 < len(casts):
                self.assertLess(
                    t["end"] + max(x["when"]["delay"] for x in links), casts[n + 1][1]["when"]["start"]
                )
        row, counts = replay(plan, 3215109)
        self.assertTrue(settled(row))
        self.assertFalse(row["rejected"])
        self.assertGreaterEqual(counts["relay_deploy"], 6)
        self.assertEqual(counts["relay_withdraw"], counts["relay_deploy"])
        self.assertGreater(counts["relay_extra_impact"], 0)
        self.assertGreaterEqual(len(row["killed_at"]), 55)
        self.assertEqual(row["first_leak"]["route"], 52)
        options = {name: val["actions"] for name, val, _ in simplify(q, 1, [])}
        self.assertFalse(any(a["kind"] == "relay_deploy" for a in options["autonomous"]))
        for idx, cast in casts:
            short = options[f"omit_{idx}"]
            self.assertFalse(any(a in short for a in groups[cast["when"]["start"]]))
            self.assertTrue(all(a in short for j, a in casts if idx != j))
        occupied = {(a["row"], a["col"]) for a in q["actions"] if "row" in a}
        for _, variant, _ in propose(dict(request=q, runs=[row]), self.context):
            (device,) = [a for a in variant["actions"] if a["operator_id"] == DEVICE]
            self.assertNotIn((device["row"], device["col"]), occupied)

    def test_s2_channel_uses_ordinary_stock(self):
        data = draft(ORIGINAL_H5, pool=[profile(ORIGINAL_H5, APHRIS, 2)], max_operators=1)
        plan = next(p for p in data["plans"] if p["strategy"] == "relay")
        row, counts = replay(plan, 3215109)
        self.assertTrue(settled(row))
        self.assertFalse(row["rejected"])
        self.assertGreater(counts["channel_hit"], 0)
        self.assertGreater(counts["relay_deploy"], 0)

    def test_natural_summons_survive_a_short_second_lane(self):
        stage = "sub_05-1-2"
        data = draft(stage, pool=[profile(stage, NECRAS, 3)], limit=5, max_operators=1)
        plan = next(p for p in data["plans"] if p["strategy"] == "coverage")
        self.assertEqual(len(plan["request"]["actions"]), 1)
        self.assertEqual(plan["people"][0]["tile"], "F8")
        self.assertEqual(plan["people"][0]["direction"], "LEFT")
        self.assertEqual(len(plan["people"][0]["summonable"]), 3)
        row, counts = replay(plan, 3215103)
        self.assertTrue(clean(row))
        self.assertEqual(len(row["killed_at"]), len(data["tasks"]))
        self.assertGreater(counts["servant_spawn"], 0)
        self.assertEqual(counts["necras_skill_start"], 0)

    def test_resummon_is_not_a_permanent_skill(self):
        data = draft("wk_armor_3", pool=[profile(None, NECRAS, 1)], max_operators=1)
        p = data["plans"][0]
        self.assertTrue(p["people"][0]["summonable"])
        row, counts = replay(p, 3215102)
        self.assertTrue(clean(row))
        self.assertGreater(counts["necras_skill_start"], 1)
        self.assertGreater(counts["servant_blast"], 0)
        self.assertGreater(counts["servant_spawn"], 0)
        self.assertFalse(row["rejected"])
        windows = [a["when"] for a in p["request"]["actions"] if a["kind"] == "skill"]
        self.assertTrue(all(a["end"] < b["start"] for a, b in itertools.pairwise(windows)))
        data = draft("act28side_04", pool=[profile(None, NECRAS, 3)], max_operators=1)
        row, counts = replay(data["plans"][0], 3215110)
        self.assertTrue(clean(row))
        self.assertGreater(counts["necras_skill_start"], 1)
        self.assertGreater(counts["necras_s3_volley"], 3)
