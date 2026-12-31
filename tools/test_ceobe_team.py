"""Owner clocks, live formation and effects on real enemies in the shared stage."""

import unittest
from copy import deepcopy

from arkengine.caster_stage import run_caster_stage
from tools.axis_probe import stage_request
from tools.placement_prior import load_tables

UID = "char_2013_cerber"
DURIN = "char_501_durin"
E3 = (4, 2, "UP")
H12 = (7, 11, "DOWN")


def scene(slot, end, *, position=E3, module="002", team=False):
    group = [("cerber", slot, slot != 1, position, f"uniequip_{module}_cerber")]
    if team:
        group.append(("durin", None, False, (3, 2, "UP"), None))
    return stage_request(group, end)


def events(report, kind):
    return [e for e in report["events"] if e["kind"] == kind]


class CeobeTeamTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = load_tables("V079")

    def test_s3_retains_arts_peel_and_physical_main_and_returns_to_arts(self):
        q = scene(3, 2890)
        live = run_caster_stage(self.t, q)
        self.assertEqual([e["frame"] for e in events(live, "cast_commit")], [1022])
        self.assertEqual([e["frame"] for e in events(live, "skill_mode_ended")], [2824])
        hit = next(e for e in events(live, "impact") if e["silence_seconds"])
        self.assertEqual((hit["frame"], hit["target"]), (1056, "w0-f0-a0-n1"))
        self.assertEqual([hit[k]["damage_type"] for k in ("peel", "main")], ["arts", "physical"])
        self.assertEqual(
            (hit["silence_seconds"], tuple(hit["silence_expiry_receiver_tick"])), (5, (1207, 1207))
        )
        late = next(e for e in events(live, "impact") if e["frame"] > 2824)
        self.assertEqual((late["frame"], late["main"]["damage_type"]), (2854, "arts"))
        self.assertLess(late["main"]["attack_q32"], hit["main"]["attack_q32"])
        fixed = deepcopy(q)
        for a, f in zip(fixed["actions"], (271, 1022), strict=True):
            del a["when"]
            a["frame"] = f
        fixed["actions"][1]["phase"] = "after_tick"
        other = run_caster_stage(self.t, fixed)
        self.assertEqual(other["mode_start"], 1023)

        def shots(r):
            return [
                (e["frame"], e["target"], e["damage_q32"], e["silence_seconds"]) for e in events(r, "impact")
            ]

        self.assertEqual(shots(live), shots(other))

    def test_root_outlives_source_on_the_same_route(self):
        q = scene(1, 640, position=H12)
        q["actions"].append(dict(frame=514, operator_id=UID, kind="withdraw"))
        r = run_caster_stage(self.t, q)
        self.assertEqual([e["frame"] for e in events(r, "root_applied")], [511])
        self.assertEqual([e["frame"] for e in events(r, "root_expired")], [602])
        (resume,) = events(r, "first_walk_after_root")
        self.assertEqual((resume["frame"], resume["route_frame"]), (603, 512))
        self.assertNotEqual(resume["position"], resume["previous_position"])
        self.assertFalse(any(e["frame"] >= 514 for e in events(r, "attack_start")))

    def test_lone_talent_observes_adjacent_card_only_on_dynamic_module(self):
        for module, changes in (("002", [(572, False), (1126, True)]), ("003", [])):
            with self.subTest(module=module):
                q = scene(2, 1140, module=module, team=True)
                q["actions"].append(dict(frame=1125, operator_id=DURIN, kind="withdraw"))
                r = run_caster_stage(self.t, q)
                self.assertFalse(r.get("support_only_allies"))
                self.assertEqual([e["active"] for e in events(r, "lone_talent")], [True])
                self.assertEqual(
                    [(e["frame"], e["active"]) for e in events(r, "lone_talent_changed")], changes
                )
                self.assertEqual([e["frame"] for e in events(r, "cast_commit")], [732])

    def test_leave_during_animation_cannot_commit_later(self):
        q = scene(2, 760)
        q["actions"].append(dict(frame=728, operator_id=UID, kind="withdraw"))
        r = run_caster_stage(self.t, q)
        delivery = next(e for e in events(r, "trigger_delivery") if e["trigger"] == "MANUAL")
        self.assertEqual((delivery["frame"], delivery["cast_frame"]), (722, 732))
        self.assertFalse(events(r, "cast_commit") or events(r, "active_buff_spell"))
        self.assertFalse(any(e["skill_attack"] for e in events(r, "impact")))
