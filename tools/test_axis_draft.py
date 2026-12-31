import unittest
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch

from arkengine.caster_catalog import AMIYA, HAZE, IRIS, MORPHEUS

from .axis_document import load_document
from .axis_draft import MODEL, contact, draft, rotate_core, stations
from .axis_native import combat_version
from .axis_routes import account, passage, threats
from .axis_search import simplify
from .axis_search_log import preflight
from .eval_seeds import read_json
from .placement_prior import BattleMap


class TestDraft(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.initial = draft("main_01-07")

    def test_repeated_openings_rotate_without_dropping_user_requirements(self):
        banks = [[SimpleNamespace(uid=u)] for u in "abcdefg"]

        def option(ids, value):
            return SimpleNamespace(ids=tuple(ids), key=ids, score=value)

        choices = [(option(ids, 10 - i), "cycle") for i, ids in enumerate(["abcdef", "abcde", "abcd", "abcdg"])]
        baseline = choices[0]
        omitted = []

        def rebuild(board, tasks, candidates, required, maximum, slots, beam):
            (missing,) = set("abcdefg") - {b[0].uid for b in candidates}
            omitted.append(missing)
            self.assertEqual(required, {"d"})
            return [{"a": option("ebcd", 4), "b": option("eacd", 3), "c": option("ebad", 5)}[missing]]

        with patch("tools.axis_draft.build_formations", side_effect=rebuild):
            rotate_core(None, [], banks, {"d"}, choices, [], 1, 6, 6, 9)
        self.assertEqual(omitted, ["a", "b", "c"])
        self.assertIs(choices[0], baseline)
        self.assertEqual(len(choices), 4)
        self.assertEqual({f.ids[:2] for f, _ in choices}, {("a", "b"), ("e", "a"), ("e", "b")})
        self.assertTrue(all("d" in f.ids for f, _ in choices))
        first_change = next(f for f, mode in choices if mode == "alternate")
        self.assertNotIn("a", first_change.ids)

    def test_full_stage_and_loadouts(self):
        data = self.initial
        self.assertEqual(len(data["tasks"]), 41)
        self.assertEqual(len({k for g in data["groups"] for k in g["instances"]}), 41)
        self.assertEqual({m["skill"] for m in data["survey"]}, {1, 2, 3})
        self.assertTrue(all(m["summonable"] for m in data["survey"]))
        self.assertEqual({combat_version(p["request"]) for p in data["plans"]}, {"V079", "V080"})
        for p in data["plans"]:
            q = p["request"]
            self.assertNotIn("end_frame", q)
            load_document(q)
            members = p["people"]
            self.assertEqual(len({u["tile"] for u in members}), len(members))
            self.assertEqual(len(set(u["operator_id"] for u in members)), len(members))
            if MORPHEUS in {u["operator_id"] for u in members}:
                self.assertLessEqual(len(members), 6)
                self.assertEqual(combat_version(q), "V080")
                self.assertTrue(all(combat_version(reduced) == "V080" for _, reduced, _ in simplify(q, 1, [])))
            deps = [a for a in q["actions"] if a["kind"] == "deploy"]
            for i, a in enumerate(deps):
                self.assertEqual(
                    a["when"]["all"][0],
                    dict(type="deployable", actor=a["operator_id"], row=a["row"], col=a["col"]),
                )
                if i:
                    self.assertEqual(
                        a["when"]["all"][1], dict(type="deployed_once", actor=deps[i - 1]["operator_id"])
                    )
                    self.assertGreater(a["frame"], deps[i - 1]["frame"])
        text = preflight(data, range(len(data["plans"])))
        self.assertIn("拾荒者", text)
        self.assertIn("莫菲丝", text)
        self.assertTrue(all(g["route"] in text for g in data["groups"]))

    def test_candidate_locks_and_compatibility(self):
        pool = [
            dict(operator_id=IRIS, skill=2, module="MSC-X", row=3, col=5, direction="RIGHT"),
            dict(operator_id=HAZE, skill=2, module="CCR-X"),
        ]
        out = draft("main_00-04", required=[IRIS], excluded=[HAZE], pool=pool)
        self.assertEqual(len(out["plans"]), 1)
        q = out["plans"][0]["request"]
        self.assertEqual(q["squad"][0]["operator_id"], IRIS)
        self.assertEqual(q["actions"][0]["direction"], "RIGHT")
        self.assertEqual(q["excluded_operator_ids"], [HAZE])
        load_document(q)
        for opts in (
            dict(required=[AMIYA], pool=pool),
            dict(slots=1, min_operators=2, pool=pool),
            dict(pool=[]),
            dict(pool=[dict(pool[0], row=100)]),
            dict(required=[IRIS], excluded=[IRIS]),
        ):
            with self.subTest(opts=opts), self.assertRaises(ValueError):
                draft("main_00-04", **opts)

    def test_morpheus_and_passenger_take_their_own_turns(self):
        from arkengine.caster_stage import run_caster_stage
        from .placement_prior import load_tables
        from .axis_draft import default_pool

        ids = {MORPHEUS, "char_472_pasngr"}
        pool = [p for p in default_pool("main_00-04") if p["operator_id"] in ids
                and p["skill"] == 3 and (p.get("module") or "").startswith("uniequip_002_")]
        out = draft("main_00-04", pool=pool, required=sorted(ids), max_operators=2, limit=1)
        q = out["plans"][0]["request"]
        self.assertEqual(combat_version(q), "V080")
        report = run_caster_stage(load_tables("V080"), q)
        damage = {e.get("operator_id", e.get("source")) for e in report["events"] if e.get("damage_q32", 0) > 0}
        self.assertTrue(ids <= damage)
        self.assertFalse([e for e in report["events"] if e["kind"].endswith("_rejected")])

    def test_first_batch_uses_available_sizes_without_changing_the_pool(self):
        from .axis_draft import small_squad_frontier

        forms = [SimpleNamespace(ids=tuple(range(n)), score=n) for n in (1, 3, 5, 6, 8)]
        reserve = []
        initial, opening = small_squad_frontier(forms, forms, 3, 2, reserve)
        self.assertEqual([len(f.ids) for f in initial if len(f.ids) >= 3], [3, 5])
        self.assertEqual(initial, opening)
        self.assertEqual(reserve, [forms[-1]])
        self.assertEqual(len(forms), 5)

    def test_zero_slot_card_counts_as_a_member(self):
        from arkengine.caster_catalog import GALLUS

        ids={MORPHEUS,GALLUS}
        out=draft("main_00-04",pool=[dict(operator_id=MORPHEUS,skill=3,module="SOC-X"),
                                     dict(operator_id=GALLUS,skill=None,module=None)],
                  slots=1,required=sorted(ids),min_operators=2,max_operators=2,limit=1)
        plan=out["plans"][0]
        self.assertEqual({u["operator_id"] for u in plan["people"]},ids)
        self.assertEqual(plan["slots"],1)
        self.assertFalse(any(a["operator_id"]==GALLUS and a["kind"]=="skill" for a in plan["request"]["actions"]))

    def test_versions_have_separate_beams_and_accept_real_morpheus_allies(self):
        by_version = {
            v: [p for p in self.initial["plans"] if combat_version(p["request"]) == v] for v in ("V079", "V080")
        }
        self.assertEqual([len(ps) for ps in by_version.values()], [5, 5])
        modern = by_version["V080"]
        self.assertEqual(
            {p["skill"] for f in modern for p in f["people"] if p["operator_id"] == MORPHEUS}, {1, 2, 3}
        )
        self.assertEqual(len({len(f["people"]) for f in modern}), 5)
        six = draft("main_01-07", limit=6)
        modern_six = [p for p in six["plans"] if combat_version(p["request"]) == "V080"]
        self.assertEqual({len(f["people"]) for f in modern_six}, {1, 2, 3, 4, 5, 6})
        # Verify eligibility directly. The top six now compete with newly
        # connected casters, so their ranking cannot guarantee a specific ally.
        eyja = "char_180_amgoat"
        together = draft("main_01-07", required=[MORPHEUS, eyja], max_operators=2, limit=2)
        self.assertTrue(together["plans"])
        for item in together["plans"]:
            self.assertEqual({u["operator_id"] for u in item["people"]}, {MORPHEUS, eyja})
            self.assertEqual(combat_version(item["request"]), "V080")
            load_document(item["request"])
        extra = draft("main_00-04", required=[MORPHEUS, HAZE], limit=4, max_operators=2)
        for item in extra["plans"] + extra["reserve"]:
            self.assertEqual({p["operator_id"] for p in item["people"]}, {MORPHEUS, HAZE})
        self.assertEqual({f["people"][0]["operator_id"] for f in extra["plans"]}, {MORPHEUS, HAZE})
        # 17 DP or 19 DP out of initial 10, then the shared 36 DP cost.
        for f in extra["plans"]:
            first, second = f["people"]
            self.assertEqual(first["frame_est"], 211 if first["operator_id"] == HAZE else 271)
            self.assertEqual(second["frame_est"], 782)
        # 谬因已能同场，旧的“去掉莫菲丝不可能有六人”前提已失效。
        from tools.axis_capabilities import TOGETHER
        with self.assertRaises(ValueError):
            draft("main_00-04", excluded=[MORPHEUS], min_operators=len(TOGETHER) + 1)

    def test_contacts_do_not_double_the_budget_or_count_predeployment(self):
        board = BattleMap("main_00-04")
        tasks = threats(board)
        pick = dict(operator_id=IRIS, skill=2, module="MSC-X")
        s = stations(board, tasks, pick, read_json(MODEL)["placement"])[0]
        from dataclasses import replace

        single = replace(s, spans=((((0, 1), 10, 100),),))
        double = replace(s, spans=single.spans * 2)
        one = contact(single, 10, tasks[:1])[0]
        self.assertGreater(one, 0)
        self.assertEqual(contact(double, 10, tasks[:1] * 2), (one / 2, one / 2))
        self.assertAlmostEqual(contact(single, 55, tasks[:1])[0] * 2, one)
        self.assertEqual(contact(single, 100, tasks[:1]), (0,))
        self.assertEqual(sum(len(g["instances"]) for g in passage(tasks)), 24)

    def test_account_unseen_is_not_a_kill(self):
        groups = [dict(instances=["A", "B", "C"])]
        row = dict(killed_at={"A": 50}, leaks=[dict(instance="B")])
        before = deepcopy(row)
        self.assertEqual(account(groups, row), [dict(killed=["A"], escaped=["B"], pending=["C"])])
        self.assertEqual(row, before)
