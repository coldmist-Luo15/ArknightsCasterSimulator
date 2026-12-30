"""Condition repair from a live trajectory, with player constraints kept intact."""

import unittest
from copy import deepcopy

from arkengine.action_timeline import validate_when
from arkengine.area_caster_skills import MOSTIMA
from arkengine.caster_stage import run_caster_stage
from arkengine.recal_battle import OrdinaryH5Battle
from arkengine.recal_scene import ORIGINAL_H5
from tools.axis_document import load_document
from tools.axis_plan import _ranges
from tools.axis_retarget import expired_buttons, retarget
from tools.placement_prior import load_tables
from tools.test_axis_coverage import stage_request

FOCUS = "w0-f0-a2-n0"
REMOVED = "w0-f0-a0-n1"


def case():
    q = stage_request(
        [
            ("logos", 3, True, (7, 11, "DOWN"), "uniequip_002_logos"),
            ("mostma", 2, True, (2, 6, "RIGHT"), "uniequip_003_mostma"),
        ],
        3900,
    )
    a, b, c, d = q["actions"]
    a["frame"], b["frame"] = 271, 1232

    def gate(source, f, target, r, col):
        s = deepcopy(source)
        s["frame"] = f
        s["when"]["start"] = 0
        s["when"]["all"].append(dict(type="enemy_at", target=target, row=r, col=col))
        return s

    q["actions"] = [
        a,
        gate(c, 852, "w0-f0-a3-n0", 6, 12),
        b,
        gate(d, 1832, REMOVED, 1, 6),
        gate(c, 1838, FOCUS, 7, 9),
        gate(d, 3818, "w0-f1-a6-n0", 3, 6),
    ]
    row = dict(killed_at={REMOVED: 764}, axis_decisions=[dict(index=3, status="waiting")])
    return q, row


class RetargetTests(unittest.TestCase):
    def test_waiting_generated_signal_only(self):
        q, row = case()

        def options():
            return list(expired_buttons(q, row, MOSTIMA, [(1548, 3799)], 3900))

        self.assertEqual(options(), [(3, REMOVED, 764)])
        row["killed_at"][REMOVED] = 1600
        self.assertEqual(options(), [])
        row["killed_at"][REMOVED] = 764
        row["axis_decisions"][0]["status"] = "triggered"
        self.assertEqual(options(), [])
        row["axis_decisions"][0]["status"] = "waiting"
        rule = q["actions"][3]["when"]
        for patch in (
            dict(delay=1),
            dict(start=1000),
            dict(end=1900),
            dict(stable_frames=3),
            dict(all=rule["all"] + [dict(type="dp", value=20)]),
        ):
            q["actions"][3]["when"] = dict(rule, **patch)
            self.assertEqual(options(), [])
        with self.assertRaisesRegex(ValueError, "开技者"):
            validate_when(
                dict(
                    kind="withdraw",
                    frame=1550,
                    operator_id=MOSTIMA,
                    when=dict(all=[dict(type="enemy_in_base_range", target=FOCUS)]),
                )
            )

    def test_same_range_gate_observes_live_h5_actor(self):
        uid = "char_4229_aphris"
        for key, expected in [("w0-f0-a2-n0", None), ("w0-f1-a2-n0", 632)]:
            q = dict(
                stage_id=ORIGINAL_H5,
                scene_model="caster_combat",
                squad=[dict(operator_id=uid, skill=3, module="uniequip_002_aphris")],
                actions=[
                    dict(frame=422, kind="deploy", operator_id=uid, row=5, col=10, direction="LEFT"),
                    dict(
                        frame=633,
                        kind="skill",
                        operator_id=uid,
                        when=dict(
                            start=0,
                            delay=0,
                            all=[
                                dict(type="sp_ready", actor=uid),
                                dict(type="enemy_in_base_range", target=key),
                            ],
                        ),
                    ),
                ],
            )
            b = OrdinaryH5Battle(load_tables("V079"), q)
            b.advance(640)
            self.assertEqual(b.timeline.report()[-1].get("frame"), expected)
            casts = [e["frame"] for e in b.events if e["kind"] == "use_skill"]
            self.assertEqual(casts, [] if expected is None else [expected])

    def test_move_out_of_precharge_fire_and_keep_later_reservations(self):
        q, row = case()
        original = deepcopy(q)
        board = load_document(q)
        shapes = _ranges(board, q, tactical=True)
        # Two candidate posts. The first can fire sooner but can be locked before readiness.
        positions = [(1232, 1547, (5, 6.8, 0.1)), (1548, 2300, (5, 7.0, 0.1)), (3181, 3350, (6, 2.0, 0.1))]
        path = [(f, p) for start, end, p in positions for f in range(start, end + 1)]
        plans = list(
            retarget(
                q,
                board,
                dict(target=FOCUS, until=3900),
                dict(
                    skill_ready={2: [[1548, 3799]]},
                    exchange=dict(locks=[dict(frame=2523, source=FOCUS, actor=q["squad"][0]["operator_id"])]),
                ),
                row,
                shapes,
                {2: path},
                {2: [(6, 7), (4, 2)]},
            )
        )
        self.assertEqual(q, original)
        self.assertGreaterEqual(len(plans), 2)
        name, changed, _ = plans[0]
        self.assertEqual(name, "retarget_2_3_move")
        ds = changed["actions"][2]
        self.assertEqual((ds["row"], ds["col"], ds["direction"]), (4, 2, "UP"))
        self.assertEqual(ds["when"]["all"][0], dict(type="deployable", actor=MOSTIMA, row=4, col=2))
        self.assertEqual(changed["actions"][-1], q["actions"][-1])
        changed["actions"][4]["frame"] = 1850
        load_document(changed)
        replay = run_caster_stage(load_tables("V079"), changed)
        events = replay["events"]
        self.assertIn(
            3181, [e["frame"] for e in events if e["kind"] == "skill_pressed" and e["operator_id"] == MOSTIMA]
        )
        down = [e["frame"] for e in events if e.get("target") == FOCUS and e.get("hp_after_q32") == 0]
        self.assertIn(3766, down)
