"""按返场后实际致命弹与后续改锁安排接替，保留已有贡献和手排条件。"""

import unittest
from copy import deepcopy

from .axis_regroup import _changes, _next_lock, regroup
from .axis_returns import return_options
from .test_axis_returns import sample


def second():
    b, ctx = sample()
    ctx["tasks"][0].goal = (2, 1)
    for bank in ctx["banks"]:
        for s in bank:
            s.site.cost = 1
    name, q, _ = return_options(b, ctx)[0]
    assert name == "return_spawn"
    b["request"] = q
    field = b["runs"][0]["field"]
    field["orders"].extend(
        dict(index=i, frame=a["frame"], receipt="已执行")
        for i, a in enumerate(q["actions"])
        if i >= 2 and a["kind"] == "deploy"
    )
    field["departures"].extend(dict(actor=u, frame=270, kind="operator_defeated") for u in ["a", "b"])
    field["attacks"] = [
        dict(
            source="src",
            frame=230,
            releases=[dict(target="a", hit=dict(frame=270, hp_after=0))],
            next_lock=dict(frame=305, targets=["tower"]),
        ),
        dict(
            source="splash",
            frame=235,
            releases=[dict(target="token", blast=dict(hits={"b": dict(frame=270, hp_after=0)}))],
            next_lock=dict(frame=311, targets=["other"]),
        ),
    ]
    return b, ctx


class RegroupTests(unittest.TestCase):
    def test_regroup_uses_the_last_observed_redirect(self):
        b, ctx = second()
        before = deepcopy(b)
        moves, evidence = _changes(b)
        self.assertEqual(set(moves), {"a", "b"})
        self.assertEqual(max(evidence), (311, "splash", "b", "other"))
        plans = regroup(b, ctx)
        self.assertTrue(plans)
        for _, q, why in plans:
            new = [a for a in q["actions"][2:] if a["kind"] == "deploy"]
            self.assertEqual([a["frame"] for a in new], [312, 313])
            self.assertEqual(len(set((a["row"], a["col"]) for a in new)), 2)
            self.assertTrue(all(a["when"]["all"][1]["type"] == "deployed_once" for a in new))
            self.assertIn("F311", why)
        self.assertEqual(b, before)

    def test_no_new_guess_without_a_fatal_hit_and_an_actual_different_target(self):
        batch, ctx = second()
        for why in ["no_receipt", "prior_button", "custom", "wrong_frame", "not_fatal", "same", "missing"]:
            b = deepcopy(batch)
            f = b["runs"][0]["field"]
            if why == "no_receipt":
                f["orders"] = f["orders"][:2]
            elif why == "prior_button":
                f["orders"].extend(
                    dict(index=i, frame=222, receipt="已执行")
                    for i, a in enumerate(b["request"]["actions"])
                    if a["kind"] == "skill"
                )
            elif why == "custom":
                b["request"]["actions"][2]["when"]["delay"] = 6
            else:
                f["attacks"] = f["attacks"][:1]
                shot = f["attacks"][0]
                if why == "wrong_frame":
                    shot["releases"][0]["hit"]["frame"] = 268
                if why == "not_fatal":
                    shot["releases"][0]["hit"]["hp_after"] = 1
                if why == "same":
                    shot["next_lock"]["targets"] = ["a"]
                if why == "missing":
                    shot.pop("next_lock")
            self.assertFalse(regroup(b, ctx), why)

    def test_never_use_a_later_unseen_attack(self):
        b, _ = second()
        field = b["runs"][0]["field"]
        self.assertEqual(list(_next_lock(field, "a", 200, 270, 304)), [])
        self.assertEqual(list(_next_lock(field, "b", 236, 270, 400)), [])
