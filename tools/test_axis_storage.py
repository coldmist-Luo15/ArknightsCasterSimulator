"""Stored units must be observable on the live board and remain independent from SP."""

import unittest
from copy import deepcopy
from types import SimpleNamespace

from arkengine.action_timeline import validate_when
from arkengine.caster_stage import run_caster_stage
from arkengine.opening_scene import PinnedTables
from tools.axis_probe import stage_request
from tools.axis_solve import locked_ok
from tools.axis_storage import normal_controls, storage_proposals, storage_watch

VEEN = "char_4226_veen"
IRIS = "char_338_iris"
EBEN = "char_4046_ebnhlz"


def full():
    return stage_request(
        [
            ("morphs", 3, True, (3, 2, "UP"), "uniequip_002_morphs"),
            ("veen", 2, True, (7, 11, "DOWN"), "uniequip_002_veen"),
        ],
        None,
    )


def observe(owner, slot):
    return dict(
        scene_model="caster_combat",
        stage_id="sub_03-3-1",
        squad=[dict(operator_id=owner, skill=slot, module=None)],
        actions=[
            dict(operator_id=owner, frame=455, row=2, col=3, direction="LEFT"),
            dict(
                kind="withdraw",
                operator_id=owner,
                frame=526,
                when=dict(start=0, delay=1, all=[dict(type="stored_energy", actor=owner, value=2)]),
            ),
        ],
        clock=dict(
            fragment_start_frame=1450, cost_input_order="cost_before_input", spawn_schedule="native_wave"
        ),
        movement=dict(first_born_tick_delay_frames=1),
        end_frame=670,
    )


class StorageTest(unittest.TestCase):
    def test_finished_charge_only(self):
        for who, slot, frame in [(IRIS, 2, 595), (EBEN, 3, 598), (VEEN, 3, 578)]:
            with self.subTest(owner=who):
                report = run_caster_stage(PinnedTables(), observe(who, slot))
                self.assertEqual(report["axis_decisions"][0]["observed"], frame)
                self.assertEqual(
                    [e["frame"] for e in report["events"] if e["kind"] == "withdraw"], [frame + 1]
                )

    def test_rejects_other_gauges_and_nonpositive_values(self):
        command = observe(VEEN, 3)["actions"][-1]
        with self.assertRaises(ValueError):
            validate_when(command, ordinary=False)
        for actor, value in (("char_4152_morphs", 2), (VEEN, 0), (VEEN, True)):
            command["when"]["all"][0].update(actor=actor, value=value)
            with self.assertRaises(ValueError):
                validate_when(command, ordinary=True)

    def test_try_more_than_at_press_preserving_other_inputs(self):
        q = full()
        rec = storage_watch(q["actions"])
        rec[VEEN].update(peak=3, at_press=1)
        board = SimpleNamespace(names={VEEN: "维伊"})
        before = deepcopy(q)
        row = dict(axis_decisions=[dict(index=3, frame=1653, status="triggered", receipt="已执行")])
        proposals = list(storage_proposals(q, board, dict(storage=rec), row))
        self.assertEqual(
            proposals[0][1]["actions"][3]["when"]["all"][-1], dict(type="stored_energy", actor=VEEN, value=2)
        )
        self.assertEqual(q, before)
        self.assertEqual(proposals[0][1]["actions"][:3], q["actions"][:3])
        self.assertEqual(storage_watch(proposals[0][1]["actions"]), {})
        self.assertEqual(len(proposals), 1)  # The higher cap appeared only after activating.
        trial = deepcopy(q)
        trial["actions"].append(dict(q["actions"][1], frame=3200))
        controls = list(normal_controls(q, dict(storage=rec), [("return", trial, "")], proposals))
        self.assertEqual([x[0] for x in controls], ["normal_3", "normal_return_3"])
        self.assertEqual(controls[0][1]["actions"], q["actions"][:3])
        self.assertEqual(controls[1][1]["actions"], [*q["actions"][:3], trial["actions"][-1]])
        self.assertEqual(before, q)
        q["actions"][-1]["when"]["start"] = 800
        self.assertEqual(storage_watch(q["actions"]), {})

    def test_abbreviated_lock_and_explicit_differences(self):
        q = full()
        pool = deepcopy(q["squad"])
        pool[1].update(
            row=7, col=11, direction="DOWN", module_level=3, elite=2, level=90, skill_level=10, potential=6
        )
        self.assertTrue(locked_ok(q, pool))
        for diff in (
            dict(skill=3),
            dict(module=None),
            dict(module_level=2),
            dict(level=60),
            dict(potential=2),
        ):
            changed = deepcopy(q)
            changed["squad"][-1].update(diff)
            self.assertFalse(locked_ok(changed, pool))
        changed = deepcopy(q)
        base = next(a for a in changed["actions"] if a["kind"] == "deploy" and a["operator_id"] == VEEN)
        changed["actions"].append(dict(base, direction="LEFT", frame=3060))
        self.assertFalse(locked_ok(changed, pool))
