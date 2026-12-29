"""末波接手与占格的回归。使用已退回开发的 5-9 失败局。"""

import unittest
from copy import deepcopy

from arkengine.caster_catalog import IRIS, MORPHEUS
from tools.axis_batch import Runner
from tools.axis_compare import clean
from tools.axis_draft import draft
from tools.axis_reinforce import _deficits, reinforce, vacant_frame


class ReserveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = {}
        d = draft("main_05-09", required=[MORPHEUS], context=cls.ctx)
        (cls.q,) = [p["request"] for p in d["plans"] if p["strategy"] == "gates"]
        cls.leak = dict(instance="w0-f8-a2-n0", enemy="enemy_1038_lunmag", frame=6572, hp=824.05, max_hp=4000)
        cls.fall = dict(kind="operator_defeated", frame=6007, actor="char_180_amgoat")
        cls.row = dict(leaks=[cls.leak], field=dict(departures=[cls.fall]))
        cls.batch = dict(request=cls.q, runs=[cls.row])

    def test_last_empty_tile_and_occupation_while_replacing(self):
        row = dict(
            through_frame=500,
            field=dict(
                summons=dict(
                    occupied=[dict(at=[2, 3], start=1, until=70), dict(at=[2, 3], start=70, until=90)],
                    replaceable=[[59, 60]],
                )
            ),
        )
        self.assertEqual(vacant_frame([row], (2, 3), 60), 91)
        row["field"]["summons"]["replaceable"] = [[60, 62]]
        self.assertEqual(vacant_frame([row], (2, 3), 60), 61)
        self.assertEqual(vacant_frame([row], (2, 4), 60), 60)
        self.assertEqual(vacant_frame([row], (2, 3), 110), 110)

    def test_only_actual_first_loss_and_largest_hp_deficit(self):
        other = dict(self.leak, hp=2000)
        first, needed = _deficits(
            self.ctx["tasks"], [self.row, dict(leaks=[other]), dict(leaks=[dict(other, enemy="other")])]
        )
        self.assertEqual(list(first.values()), [2])
        self.assertEqual(list(needed.values()), [0.5])

    def test_relay_requires_a_departure_during_the_window(self):
        for e in (
            dict(self.fall, frame=self.leak["frame"]),
            dict(self.fall, frame=1),
            dict(self.fall, kind="withdraw"),
        ):
            batch = dict(self.batch, runs=[dict(self.row, field=dict(departures=[e]))])
            self.assertNotIn("assist_relay", [n for n, _, _ in reinforce(batch, self.ctx)])
        self.assertFalse(reinforce(self.batch, dict(self.ctx, max_operators=3)))
        self.assertFalse(reinforce(self.batch, dict(self.ctx, slots=3)))

    def test_relay_improves_development_case_in_full_combat(self):
        before = deepcopy(self.batch)
        name, challenger, why = reinforce(self.batch, self.ctx)[0]
        self.assertEqual(self.batch, before)
        self.assertEqual(name, "assist_relay")
        self.assertIn("F6007", why)
        (member,) = [a for a in challenger["actions"] if a["operator_id"] == IRIS]
        self.assertEqual((member["row"], member["col"], member["direction"]), (3, 6, "DOWN"))
        pair = (734938914, 415695045)
        a, b = (Runner(q).run(1, pair) for q in (self.q, challenger))
        self.assertEqual(a["first_leak"]["instance"], self.leak["instance"])
        self.assertTrue(clean(b), b.get("first_leak") or b.get("reason"))
        self.assertGreater(b["through_frame"], 6007)
