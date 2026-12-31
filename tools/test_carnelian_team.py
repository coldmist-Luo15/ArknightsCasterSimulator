"""卡涅利安的充能、技能回执、按键互斥与场上回技光环。"""

import unittest

from arkengine.caster_stage import run_caster_stage
from arkengine.opening_scene import PinnedTables
from tools.axis_probe import stage_request as probe_request
from tools.test_passenger_carnelian_harmonie import CARNELIAN, stage_request
from tools.test_squad_mostima import MOSTIMA, mostima


def charge_request(slot, module, *, full=True, fixed=None):
    q = stage_request(CARNELIAN, slot, module)
    q.update(scene_model="caster_combat", battle_random_seed=17, end_frame=2810)
    q["actions"] = q["actions"][:2]
    action = q["actions"][1]
    action["frame"] = fixed or 1001
    if fixed is None:
        test = dict(type="sp_full" if full else "sp_ready", actor=CARNELIAN)
        action["when"] = dict(start=1001, delay=0, all=[test])
    return q


def assisted(most, leave, module):
    member = ("billro", 2, True, (6, 9, "RIGHT"), f"uniequip_{module}_billro")
    q = probe_request([mostima(3, most), member] if most else [member], 2710)
    q["clock"]["fragment_start_frame"] = 3400
    q["actions"] = [a for a in q["actions"] if a["kind"] == "deploy" or a["operator_id"] != MOSTIMA]
    for a in q["actions"]:
        if a["kind"] == "skill":
            a["when"]["all"][0]["type"] = "sp_full"
        elif a["operator_id"] == CARNELIAN:
            a.pop("when")
            a["frame"] = 1680
    if leave:
        q["actions"].append(dict(operator_id=MOSTIMA, frame=leave, kind="withdraw"))
    q["actions"].sort(key=lambda a: a["frame"])
    return q


def of(r, *kinds):
    return [e for e in r["events"] if e["kind"] in kinds]


def signature(r):
    keep = (
        "accelerated_recovery",
        "base_recovery",
        "taunt_changed",
        "cast_commit",
        "skill_cast",
        "mode_switch",
        "owner_defenses",
        "attack_start",
        "area_target_hit",
        "area_arts_damage",
        "sluggish_motion",
        "root_motion",
        "mode_end",
    )
    return [{k: v for k, v in e.items() if k != "operator_id"} for e in of(r, *keep)]


class CarnelianChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()

    def play(self, q):
        return run_caster_stage(self.tables, q)

    def test_real_charge_replayed_at_the_actual_frame(self):
        for slot, frames in enumerate(((1728, 1661), (1919, 1826), (2216, 2111)), 1):
            for mod, frame in zip("XY", frames, strict=True):
                with self.subTest(slot=slot, mod=mod):
                    r = self.play(charge_request(slot, mod))
                    (event,) = of(r, "skill_cast")
                    self.assertTrue(event["charged"])
                    self.assertEqual((event["frame"], event["sp"]), (frame, 0))
                    hits = of(r, "area_target_hit")
                    self.assertGreater(hits[0]["damage_q32"], 0)
                    if slot == 2:
                        self.assertTrue(of(r, "root_motion"))
                        self.assertFalse(of(r, "sluggish_motion"))
                    if slot == 3:
                        self.assertGreater(max(e["marks_after"] for e in hits), 1)
                    fixed = self.play(charge_request(slot, mod, fixed=frame))
                    self.assertEqual(signature(fixed), signature(r))
                    self.assertEqual(fixed["rng"], r["rng"])

    def test_early_and_full_buttons_exclude_each_other(self):
        for full, frame, motion in ((False, 1451, "sluggish_motion"), (True, 1826, "root_motion")):
            q = charge_request(2, "Y", full=full)
            q["end_frame"] = 2460
            other = charge_request(2, "Y", full=not full)["actions"][1]
            other["when"]["start"] = frame
            other["frame"] = frame
            q["actions"].append(other)
            r = self.play(q)
            (button,) = of(r, "skill_button")
            self.assertEqual(button["frame"], frame)
            self.assertEqual(button["sp"], 50 if full else 25)
            self.assertTrue(of(r, motion))
            self.assertEqual(len(of(r, "area_target_hit")), 6 if full else 2)
            self.assertEqual(of(r, "area_target_hit")[0]["frame"], 1942)

    def test_mostima_stacks_with_acceleration_and_leaves_after_threshold(self):
        for module, frames in (("002", [2599, 2303, 2379]), ("003", [2506, 2250, 2295])):
            times = []
            for most, leave in ((None, None), (3, None), (3, 2100)):
                r = self.play(assisted(most, leave, module))
                self.assertFalse(of(r, "deploy_rejected"))
                (switched,) = of(r, "accelerated_recovery")
                self.assertEqual(switched["frame"], 1968 if most else 2137)
                (cast,) = of(r, "skill_cast")
                self.assertTrue(cast["charged"])
                times.append(cast["frame"])
            self.assertEqual(times, frames)
