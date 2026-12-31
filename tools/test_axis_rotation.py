"""首漏太早时仍须读取后段时钟，并保护非默认输入和成功的早期轮次。"""

from copy import deepcopy
from types import SimpleNamespace
from unittest import TestCase

from tools.axis_batch import run_batch
from tools.axis_plan import plan
from tools.axis_review import ReplayRunner
from tools.axis_rotation import rotation_proposals, rotations
from tools.test_axis_followup import UID, example


def native_case():
    uid = "char_426_billro"
    unit = dict(
        operator_id=uid,
        elite=2,
        level=90,
        potential=6,
        skill=2,
        skill_level=10,
        module="uniequip_003_billro",
        module_level=3,
    )
    deploy = dict(type="deployable", actor=uid, row=2, col=6)
    actions = [
        dict(
            kind="deploy",
            frame=362,
            operator_id=uid,
            row=2,
            col=6,
            direction="RIGHT",
            when=dict(start=0, delay=1, all=[deploy]),
        )
    ]
    for frame, instance, row, col in (
        (838, "w0-f0-a1-n0", 3, 7),
        (2520, "w0-f1-a16-n0", 4, 6),
        (4066, "w0-f1-a8-n0", 4, 6),
    ):
        conditions = [
            dict(type="sp_ready", actor=uid),
            dict(type="enemy_at", target=instance, row=row, col=col),
        ]
        actions.append(
            dict(kind="skill", frame=frame, operator_id=uid, when=dict(start=0, delay=0, all=conditions))
        )
    return dict(
        stage_id="main_01-09",
        scene_model="caster_combat",
        squad=[unit],
        actions=actions,
        clock=dict(
            cost_input_order="cost_before_input", spawn_schedule="native_wave", fragment_start_frame=0
        ),
        movement=dict(first_born_tick_delay_frames=1),
    )


class RecoveryRotationTests(TestCase):
    def test_first_leak_precedes_every_skill(self):
        pair = [(362682414, 1301131435)]
        batch = run_batch(native_case(), None, pair)
        baseline = ReplayRunner(native_case(), [], digest=True).run(1, pair[0])
        batch["runs"] = [baseline]
        meta, options = plan(batch, tactical=True)
        self.assertEqual(meta["focus"]["until"], 750)
        (rotation,) = meta["trace"]["rotations"]
        self.assertEqual([rotation[k] for k in ("before", "pressed", "after")], [813, 838, 2330])
        full = options["rotation_1_full"]
        self.assertTrue(all(a["when"]["all"][0]["type"] == "sp_full" for a in full["actions"][1:]))
        new = ReplayRunner(options["rotation_1_ready"], [], digest=True).run(1, pair[0])
        self.assertEqual([d["frame"] for d in new["axis_decisions"]], [362, 813, 2315, 3817])
        self.assertEqual(new["first_leak"], baseline["first_leak"])
        self.assertEqual(
            (len(baseline["killed_at"]), len(new["killed_at"]), new["remaining_life"]), (5, 28, 1)
        )
        self.assertTrue(baseline["killed_at"].keys() <= new["killed_at"].keys())

    def test_no_crossing_branch_or_future_success(self):
        for mutation in ("locked", "extra", "rejected", "earlier", "third", "withdraw", "deployed_twice"):
            q, row = example()
            a = q["actions"]
            if mutation == "locked":
                a[1]["when"]["start"] = 600
            elif mutation == "extra":
                a[2]["when"]["all"].append(dict(type="not_stunned", actor=UID))
            elif mutation == "rejected":
                row["axis_decisions"][0]["receipt"] = "未执行"
            elif mutation == "earlier":
                row["leaks"] = [dict(frame=100)]
            elif mutation == "third":
                row["axis_decisions"][2].update(status="triggered", frame=5200)
            else:
                a.append(dict(kind="withdraw" if mutation == "withdraw" else "deploy", operator_id=UID))
            self.assertFalse(list(rotations(a, row, [0])), mutation)

    def test_prior_cast_stays_locked_and_unobserved_cycle_has_no_candidate(self):
        q, row = example()
        saved = deepcopy(q)
        row["axis_decisions"][1].update(status="triggered", frame=4020, receipt="已执行")
        (cycle,) = rotations(q["actions"], row, [0])
        self.assertEqual(cycle["start"], 1023)
        trace = dict(rotations=[cycle])
        board = SimpleNamespace(names={UID: "刻俄柏"})
        self.assertFalse(list(rotation_proposals(q, board, trace)))
        cycle.update(before=3800, after=6030)
        opts = {name: v for name, v, _ in rotation_proposals(q, board, trace)}
        self.assertEqual(set(opts), {"rotation_2_ready", "rotation_2_contact", "rotation_2_next"})
        self.assertEqual(opts["rotation_2_next"]["actions"][3]["when"]["start"], 4021)
        for candidate in opts.values():
            self.assertEqual(candidate["actions"][:2], saved["actions"][:2])
        self.assertEqual(q, saved)
