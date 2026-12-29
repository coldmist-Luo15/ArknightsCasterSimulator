"""眩晕不改变原始技力信号。新条件与受理入口共用解除边界。"""

from collections import defaultdict
from copy import deepcopy
from types import SimpleNamespace
from unittest import TestCase

from arkengine.action_timeline import ActionTimeline, validate_when
from arkengine.ranged_operator_battle import RangedOperatorBattle
from tools.axis_tactics import stun_options

U = "char_141_nights"


def failed():
    ready = dict(type="sp_ready", actor=U)
    gate = dict(type="deployments", actor=U, value=2)
    button = dict(operator_id=U, frame=9008, kind="skill", when=dict(start=9008, delay=0, all=[gate, ready]))
    rejected = dict(index=0, operator_id=U, kind="skill", frame=9759, reason="拒绝 · stunned")
    row = dict(outcome="loss", stage_id="act28side_ex08", scope_status="observed", rejected=[rejected])
    return dict(request=dict(actions=[button]), runs=[row])


class StunTests(TestCase):
    def test_usable_after_last_stunned_frame_only(self):
        event = dict(type="not_stunned", actor=U)
        cmd = failed()["request"]["actions"][0]
        cmd["when"]["all"].append(event)
        with self.assertRaisesRegex(ValueError, "普通图"):
            validate_when(cmd)
        timeline = ActionTimeline.attach([cmd], defaultdict(list), ordinary=True)
        data = SimpleNamespace(
            orders=SimpleNamespace(placed={U: True}),
            units={U: dict(stun_until=9815)},
            external_sp_gauge=lambda *_: (SimpleNamespace(points=25, cost=25),),
        )
        data.stunned = lambda u, f: RangedOperatorBattle.stunned(data, u, f)
        self.assertTrue(timeline._matches(data, 9759, dict(type="sp_ready", actor=U)))
        self.assertFalse(timeline._matches(data, 9814, event))
        self.assertTrue(timeline._matches(data, 9815, event))
        data.orders.placed.clear()
        self.assertFalse(timeline._matches(data, 9815, event))

    def test_add_once_after_real_rejection_keep_user_window(self):
        b = failed()
        w = b["request"]["actions"][0]["when"]
        w["end"] = 9820
        before = deepcopy(b)
        ((_, q, why),) = stun_options(b)
        self.assertEqual(b, before)
        new = q["actions"][0]["when"]
        self.assertEqual(new["all"][:-1], w["all"])
        self.assertEqual(new["all"][-1], dict(type="not_stunned", actor=U))
        self.assertEqual(new["end"], 9820)
        self.assertIn("9759", why)
        self.assertFalse(list(stun_options(dict(b, request=q))))

    def test_do_not_change_delayed_fallback_or_other_rejections(self):
        for change in (dict(delay=1), dict(fallback="frame", end=8990, start=8000)):
            b = failed()
            b["request"]["actions"][0]["when"].update(change)
            self.assertFalse(list(stun_options(b)))
        b = failed()
        b["runs"][0]["rejected"][0]["reason"] = "拒绝 · sp_not_ready"
        self.assertFalse(list(stun_options(b)))
