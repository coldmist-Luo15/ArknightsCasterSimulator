"""同一份技力在延迟输入、前摇和手排重叠下的实际处理。"""

import unittest
from copy import deepcopy

from arkengine.action_timeline import resolved_actions
from arkengine.caster_stage import run_caster_stage
from tools.axis_native import NativeMap
from tools.placement_prior import load_tables
from tools.test_axis_coverage import stage_request


def overlap(delay=None):
    q = stage_request(
        [("morphs", 3, True, (3, 2, "UP"), "uniequip_002_morphs")], 3200 if delay is not None else 730
    )
    deploy, skill = q["actions"]
    if delay is None:
        skill.pop("when")
        skill["frame"] = 550
    else:
        skill["when"]["delay"] = delay
        skill["when"]["all"].append(dict(type="not_stunned", actor=skill["operator_id"]))
    q["actions"].append(deepcopy(skill))
    r = run_caster_stage(load_tables("V080"), q)
    actual = resolved_actions(q["actions"], r["axis_decisions"], r["through_frame"])
    return actual, r["events"], r["through_frame"]


class ButtonTests(unittest.TestCase):
    def test_same_ready_state_can_only_fund_one_pending_cast(self):
        for delay, frames in [(0, [481, 2656]), (3, [484, 2662])]:
            with self.subTest(delay=delay):
                inputs, events, end = overlap(delay)
                self.assertEqual([e["frame"] for e in events if e["kind"] == "morphs_skill_start"], frames)
                self.assertFalse(any(e["kind"] == "skill_rejected" for e in events))
                self.assertEqual(NativeMap._receipts(inputs, events, end), dict.fromkeys(range(3), "已执行"))

    def test_manual_double_press_keeps_rejection_and_does_not_infer_missing_receipts(self):
        inputs, events, end = overlap()
        self.assertEqual(
            NativeMap._receipts(inputs, events, end), {0: "已执行", 1: "已执行", 2: "拒绝 · 技能持续中"}
        )
        for e in events:
            e.pop("button_ordinal", None)
        unknown = NativeMap._receipts(inputs, events, end)
        self.assertEqual(unknown[1], unknown[2])
        self.assertNotIn(unknown[1], ("已执行", "拒绝 · 技能持续中"))
