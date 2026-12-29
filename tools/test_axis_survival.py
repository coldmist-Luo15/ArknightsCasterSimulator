"""多位术师早死时比较直锁与打向其他目标的范围炮。"""

import unittest
from copy import deepcopy
from types import SimpleNamespace

from arkengine.bombardier_attack import shell_contact

from .axis_decisions import field_evidence
from .axis_draft import Station
from .axis_survival import _collateral, survival_options


def base(actor, col):
    return dict(
        kind="deploy",
        operator_id=actor,
        row=1,
        col=col,
        direction="UP",
        frame=1,
        when=dict(start=0, delay=1, all=[dict(type="deployable", actor=actor, row=1, col=col)]),
    )


def station(actor, col, incoming=()):
    p = dict(operator_id=actor, skill=2)
    card = dict(
        name=actor,
        branch="mystic",
        skill_row=dict(
            skillType="MANUAL",
            duration=0,
            spData=dict(spType="INCREASE_WITH_TIME", increment=1, initSp=0, spCost=10),
        ),
        panel_attributes=dict(baseAttackTime=1, attackSpeed=100, atk=900),
    )
    cells = {(2, 1)}
    site = SimpleNamespace(at=(1, col), direction="UP", card=card, base=cells, active=cells)
    return Station(p, site, 1.0, 0, ((((2, 1), 400, 450),),), frozenset(["UP"]), incoming, 0.25)


def example():
    target = SimpleNamespace(
        key="enemy",
        enemy="src",
        hp=2000,
        total_hp=2000,
        name="甲",
        weight=1,
        res=20,
        due=470,
        path=[((2, 1), 400, 450)],
    )
    banks = [
        [station(k, i, [("src", 0, 600)]), station(k, 2), station(k, 3), station(k, 5)]
        for i, k in enumerate(("a", "b"))
    ]
    groups = dict(banks=banks, tasks=[target])
    q = dict(squad=[bank[0].pick for bank in banks], actions=[base("a", 0), base("b", 1)])
    field = dict(
        orders=[dict(index=i, frame=1 + i, receipt="已执行") for i in (0, 1)],
        departures=[dict(frame=100, actor=k, kind="operator_defeated") for k in ("a", "b")],
        blasts=[dict(holder="token", point=[1.5, 1.0], half_size=(0.6, 0.6), frames=[90, 100])],
    )
    return dict(
        request=q, runs=[dict(field=field, leaks=[dict(instance="enemy", enemy="src", frame=470)])]
    ), groups


class SurvivalTests(unittest.TestCase):
    def test_same_collision_and_distinct_targets(self):
        self.assertTrue(shell_contact((3, 2.25), (1.5, 1.5), 1, 2, 0.25))
        self.assertFalse(shell_contact((3, 2.25), (1.5, 1.5), 1, 1, 0.25))
        self.assertTrue(shell_contact((3, 2.25), (1.75, 1.5), 1, 1, 0.25))
        s = station("a", 2)
        r = example()[0]["runs"]
        self.assertEqual(_collateral(s, r, 90, 110), 1)
        r[0]["field"]["blasts"][0]["holder"] = "a"
        self.assertEqual(_collateral(s, r, 0, 110), 0)

    def test_real_blast_records_are_grouped_but_not_mixed_with_skill_receipts(self):
        events = [
            dict(
                kind="bombardier_impact",
                frame=f,
                holder="token",
                source="src",
                point=(3.0, 2.25),
                half_size=(1.5, 1.5),
                holders=[],
            )
            for f in [60, 100]
        ]
        actions = iter([(0, dict(kind="skill", frame=80, operator_id="a"))])
        proof = field_evidence(events, actions, {0: "已执行"}, {})
        self.assertEqual(proof["blasts"][0]["frames"], [60, 100])
        self.assertEqual(proof["presses"], [dict(actor="a", index=0, frame=80)])
        self.assertFalse(proof["casts"])

    def test_do_not_spend_first_leak_budget_on_a_later_defeat(self):
        b, ctx = example()
        b["runs"][0]["leaks"].insert(0, dict(frame=60, instance="enemy", enemy="src"))
        self.assertFalse(survival_options(b, ctx))

    def test_distinct_safe_tiles_and_trigger_coordinates(self):
        b, ctx = example()
        original = deepcopy(b)
        first, with_cast, *_ = survival_options(b, ctx)
        self.assertEqual(b, original)
        self.assertEqual({v["col"] for v in first[1]["actions"]}, {3, 5})
        for a in first[1]["actions"]:
            self.assertEqual(a["col"], a["when"]["all"][0]["col"])
        self.assertEqual(len(with_cast[1]["actions"]), 4)
        self.assertEqual(first[1]["squad"], b["request"]["squad"])

    def test_no_movement_with_reentry_custom_trigger_or_after_first_skill(self):
        b, ctx = example()
        b["request"]["actions"][0]["when"]["all"].append(dict(type="dp", value=8))
        b["request"]["actions"].append(base("b", 2))
        self.assertFalse(survival_options(b, ctx))
        b, ctx = example()
        for d in b["runs"][0]["field"]["departures"]:
            d["frame"] = 350
        self.assertFalse(survival_options(b, ctx))
