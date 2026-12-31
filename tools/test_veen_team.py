"""S3-6 Veen gates, per-volley snapshots and live attack cooldowns."""

import json
import unittest
from pathlib import Path
from unittest.mock import patch

from arkengine import ranged_operator_battle as rb
from arkengine import veen_stage as vb
from arkengine.animated_attack_clock import (
    AnimatedAttackClock,
    attack_animation,
    attack_interval,
)
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.caster_model import _assets
from arkengine.caster_stage import run_caster_stage
from arkengine.opening_scene import PinnedTables
from arkengine.volley_damage import _raw_f32

uid = "char_4226_veen"
examples = Path(__file__).resolve().parents[1] / "examples"


def ve_req(slot=3, live=False, press=None, horizon=None):
    q = json.loads((examples / f"S3-6-veen-s{max(2, slot)}-y.json").read_bytes())
    q["squad"][0]["skill"] = slot
    if slot == 1:
        q["actions"] = q["actions"][:1]
    if horizon:
        q["end_frame"] = horizon
    if press:
        q["actions"][-1]["frame"] = press
    if live:
        a = q["actions"][-1]
        a["when"] = dict(
            start=a["frame"] - int(slot == 1),
            delay=int(slot == 1),
            all=[
                dict(
                    type="sp_ready" if slot != 1 else "deployable",
                    actor=uid,
                    **({} if slot != 1 else dict(row=a["row"], col=a["col"])),
                )
            ],
        )
        a["frame"] = 31
    return q


def ves(q):
    return run_caster_stage(PinnedTables(), q)


def vdet(r):
    return [
        (
            e["kind"],
            e["frame"],
            e.get("target"),
            e.get("cached_atk_q32"),
            e.get("energy"),
            e.get("stacks_after"),
            e.get("ammo_after"),
            e.get("damage_q32"),
        )
        for e in r["events"]
        if e["kind"]
        in (
            "stored",
            "charge_start",
            "ordinary_attack_start",
            "attack_start",
            "active_buff_spell",
            "cast_commit",
            "projectile_release",
            "projectile_hit",
            "ordinary_projectile_hit",
            "bounce_lock",
            "bounce_hit",
            "warfare_mark",
            "warfare_dot",
            "restore_default_mode",
            "ammo_discarded",
            "ammo_ready_to_reset",
        )
    ]


def hold_hp(fn, high):
    def adjust(*args, **kw):
        result = fn(*args, **kw)
        for key in high:
            result[-1].stats[key].update(hp=30000)
        return result

    return adjust


class VeenTeamTest(unittest.TestCase):
    def pair(self, n, change=None, **kw):
        qs = [ve_req(n, live=v, **kw) for v in (False, True)]
        if change:
            for q in qs:
                change(q)
        left, right = map(ves, qs)
        self.assertEqual(right["axis_decisions"][0]["status"], "triggered")
        self.assertTrue(vdet(left))
        self.assertEqual(vdet(left), vdet(right))
        return right["events"]

    def test_three_skills_with_and_without_module(self):
        for slot in (1, 2, 3):
            for module in (True, False):
                with self.subTest(slot=slot, module=module):

                    def set_module(q):
                        if not module:
                            q["squad"][0].update(module=None, module_level=None)

                    events = self.pair(slot, set_module, horizon=2450 if slot == 1 else 2050)
                    if slot == 1:
                        self.assertEqual(len([e for e in events if e["kind"] == "active_buff_spell"]), 2)
                    if slot == 2:
                        self.assertEqual(
                            [e["stacks_after"] for e in events if e["kind"] == "projectile_release"][:4],
                            [3, 6, 9, 9],
                        )

    def test_cooldown_projection_matches_per_frame_owner_updates(self):
        # Simulate each OBJECTS and COROUTINES tick independently of the stage projection.
        t = PinnedTables()
        ev = _assets(t, resolve_caster_loadout(t, uid, 3, "Y"))
        step = _raw_f32(t.fixed_timestep())
        for begin, changed, expected, old, new, action in (
            (1741, 1756, 1772, 124, 118, "Attack"),
            (1772, 1786, 1803, 118, 130, "Charge"),
            (1831, 1846, 1861, 130, 124, "Charge"),
        ):
            clock = AnimatedAttackClock(step)
            timing, _ = attack_animation(t, ev, "Front", "Skill_3_" + action, attack_interval(1.2, old), step)
            clock.start(begin, timing)
            for frame in range(begin + 1, expected + 3):
                if clock.ready_in_objects(
                    frame, attack_interval(1.2, old if frame < changed else new)
                ) or clock.finish_in_coroutines(frame):
                    break
            self.assertEqual(frame, expected)

    def test_shared_mark_timer_and_target_exclusion(self):
        keys = ("w0-f0-a0-n0", "w0-f0-a0-n1")
        with (
            patch.object(rb, "prepare_continuous_ranged", hold_hp(rb.prepare_continuous_ranged, keys)),
            patch.object(vb, "prepare_ranged_stage", hold_hp(vb.prepare_ranged_stage, keys)),
        ):
            events = self.pair(2, horizon=1950)
            starts = [(e["frame"], e["target"]) for e in events if e["kind"] == "attack_start"]
            self.assertEqual(starts[:2], [(1742, keys[0]), (1840, keys[1])])
            first = next(e for e in events if e["kind"] == "warfare_dot")
            self.assertEqual((first["frame"], first["layers"]), (1787, 4))
            events = self.pair(3, horizon=1950)
            self.assertEqual(
                [e["frame"] for e in events if e["kind"] == "warfare_dot"][:3], [1782, 1798, 1812]
            )

    def test_discard_on_each_side_of_release(self):
        for press, ammo in ((1980, []), (1981, [0]), (1982, [11])):

            def close(q):
                q["actions"].append(dict(kind="skill", operator_id=uid, frame=press, phase="after_tick"))

            events = self.pair(3, close, horizon=2050)
            releases = [
                e["ammo_after"] for e in events if e["kind"] == "projectile_release" and e["frame"] == 1982
            ]
            self.assertEqual(releases, ammo)
            self.assertEqual([e["frame"] for e in events if e["kind"] == "restore_default_mode"], [press + 2])

    def test_bounce_outlives_owner(self):
        q = ve_req(3, True, horizon=1790)
        q["actions"].append(dict(operator_id=uid, kind="withdraw", frame=1747))
        r = ves(q)
        self.assertEqual(
            [
                (e["kind"], e["frame"])
                for e in r["events"]
                if e["kind"] in ("withdraw", "projectile_hit", "bounce_hit")
            ],
            [("withdraw", 1747), ("projectile_hit", 1752), ("bounce_hit", 1768)],
        )
