"""把 V079 取证时钟接回 V080 术师整局后检查实收事件。"""

import unittest
from collections import defaultdict

from arkengine.blacksteel_live import UNHANDLED
from arkengine.caster_catalog import MORPHEUS
from arkengine.device_timeline import vent_timeline
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables, load_opening_scene
from tools.axis_compare import clean, settled
from tools.axis_review import ReplayRunner


def replay(stage, pair, slot, pos, keys):
    row, col, direction = pos
    deploy = dict(
        kind="deploy",
        operator_id=MORPHEUS,
        frame=271,
        row=row,
        col=col,
        direction=direction,
        when=dict(start=0, delay=1, all=[dict(type="deployable", actor=MORPHEUS, row=row, col=col)]),
    )
    buttons = [
        dict(
            kind="skill",
            operator_id=MORPHEUS,
            frame=f,
            when=dict(
                start=0,
                delay=0,
                all=[dict(type="sp_ready", actor=MORPHEUS), dict(type="enemy_at", target=key, row=r, col=c)],
            ),
        )
        for f, key, r, c in keys
    ]
    request = dict(
        stage_id=stage,
        scene_model="caster_combat",
        clock=dict(cost_input_order="cost_before_input", spawn_schedule="native_wave", fragment_start_frame=0),
        movement=dict(first_born_tick_delay_frames=1),
        squad=[
            dict(
                operator_id=MORPHEUS,
                elite=2,
                level=90,
                potential=6,
                skill=slot,
                skill_level=10,
                module="uniequip_002_morphs",
                module_level=3,
            )
        ],
        actions=[deploy, *buttons],
    )
    runner = ReplayRunner(request, [], digest=True)
    result = runner.run(1, pair)
    events = defaultdict(list)
    for e in runner.report["events"]:
        events[e["kind"]].append(e)
    return result, events


class GunnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.row, cls.events = replay(
            "act28side_04",
            (1267300228, 1926826988),
            2,
            (2, 6, "RIGHT"),
            [(631, "w0-f0-a0-n0", 3, 8), (4053, "w0-f0-a11-n0", 3, 8)],
        )

    def test_gunner_switches_target_and_charge_uses_own_selector(self):
        ev = self.events
        alias = "trap_124_eradio#1"
        self.assertEqual(
            [(e["frame"], e["holder"]) for e in ev["egun_start"][:3]],
            [(4, alias), (94, alias), (343, MORPHEUS)],
        )
        self.assertEqual([e["frame"] for e in ev["egun_release"][:2]], [18, 108])
        self.assertEqual(ev["egun_charge_start"][0]["release_frame"], 193)
        pulses = ev["egun_charge_pulse"][:5]
        self.assertEqual([e["frame"] for e in pulses], [223, 253, 283, 313, 343])
        for e in pulses:
            self.assertIn(e["source"], e["targets"])
            self.assertNotIn(MORPHEUS, e["targets"])
        self.assertEqual([e["after"] for e in ev["blacksteel_energy"][:5]], [1, 2, 3, 4, 5])
        self.assertAlmostEqual(ev["egun_hit"][0]["damage_q32"] / ONE, 162, places=4)

    def test_device_hits_reproduce_live_casts_in_standalone_clock(self):
        ev = self.events
        hits = ev["heat_vent_hit"]
        self.assertEqual([e["frame"] for e in hits[:2]], [23, 113])
        self.assertTrue(all(e["damage_q32"] == 0 and e["cancelled_q32"] > 0 for e in hits))
        tables = PinnedTables()
        scene = load_opening_scene(stage_id="act28side_04", tables=tables)
        schedule = vent_timeline(
            tables,
            scene,
            self.row["through_frame"],
            received_hits=[dict(frame=e["frame"], alias=e["holder"], phase=e["phase"]) for e in hits],
        )
        device = schedule["devices"]["trap_124_eradio#1"]
        self.assertEqual(device["casts"][0], 631)
        self.assertEqual(device["casts"], [e["frame"] for e in ev["heat_vent_start"]])
        self.assertEqual([e["frame"] for e in device["pulses"]], [e["frame"] for e in ev["heat_vent_pulse"]])
        self.assertEqual(
            [e["target"] for e in ev["heat_vent_damage"]], [e["target"] for e in ev["heat_vent_slow"]]
        )

    def test_unblockable_thieves_and_real_melee_clip(self):
        self.assertTrue(settled(self.row))
        self.assertFalse(clean(self.row))
        self.assertNotIn(UNHANDLED, self.row["applied_rules"])
        self.assertNotIn("ordinary_blocked_enemy_attack_mid_interval", self.row["applied_rules"])
        self.assertEqual(
            [(r["name"], r["frame"]) for r in self.row["leaks"]], [("匪帮窃贼", 3688), ("匪帮窃贼", 3719)]
        )
        self.assertEqual(len(self.row["killed_at"]), 19)
        self.assertEqual(self.row["outcome"], "win")


class FieldTests(unittest.TestCase):
    def test_energy_drain_recharge_overload_clear_and_aura(self):
        row, ev = replay("act28side_ex05", (1918207975, 2038120461), 2, (2, 1, "UP"), [])
        self.assertTrue(settled(row))
        self.assertEqual(row["outcome"], "loss")
        self.assertNotIn(UNHANDLED, row["applied_rules"])
        first = ev["blacksteel_energy"][0]
        self.assertEqual((first["frame"], first["before"], first["after"]), (153, 25, 24))
        self.assertTrue(any(e["before"] == 15 and e["after"] == 14 for e in ev["blacksteel_energy"]))
        start = ev["blacksteel_overload"][0]
        self.assertEqual((start["frame"], start["count"], start["period"]), (602, 30, 62))
        self.assertEqual(start["resistance"], 80)
        self.assertAlmostEqual(start["defense"], 4200, places=3)
        end = ev["blacksteel_overload_end"][0]
        self.assertEqual((end["target"], end["frame"], end["after"]), (start["target"], start["expires"], 0))
        self.assertTrue(
            all(e["after"] in (0, 30) and e["target"] not in e["sources"] for e in ev["drone_resistance"])
        )
        self.assertTrue(any(e["stopped"] and e["before"] == e["after"] for e in ev["heat_vent_hit"]))

    def test_axe_transfers_shell_hits_live_occupants_and_vents(self):
        row, ev = replay(
            "act28side_ex07", (357820242, 1670147647), 3, (3, 7, "LEFT"), [(924, "w0-f0-a0-n1", 5, 6)]
        )
        self.assertTrue(settled(row))
        self.assertNotIn(UNHANDLED, row["applied_rules"])
        transfer = ev["blacksteel_steal"][0]
        self.assertEqual((transfer["count"], transfer["remaining"], transfer["amount"]), (1, 23, 1))
        self.assertTrue(ev["heat_vent_ally_damage"])
        hit = next(x for x in ev["bombardier_impact"] if x["holder"] == MORPHEUS)
        actual = [
            e["holder"]
            for name in ("bombardier_hit", "heat_vent_hit")
            for e in ev[name]
            if e["source"] == hit["source"] and e["frame"] == hit["frame"]
        ]
        self.assertCountEqual(actual, hit["holders"])
        self.assertIn(MORPHEUS, actual)
        self.assertTrue(any(x.startswith("trap_") for x in actual))
        self.assertTrue(any(x.startswith("token_") for x in actual))
        self.assertGreater(row["through_frame"], hit["frame"])
