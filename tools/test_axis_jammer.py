"""普通 H5-1 原图和装置。与同地图的全息词条场景分开验收。"""

import unittest
from copy import deepcopy

from arkengine.caster_stage import run_caster_stage
from arkengine.opening_scene import PinnedTables
from arkengine.recal_battle import OrdinaryH5Battle
from arkengine.recal_scene import DEVICE, ORIGINAL_H5, STAGE_ID
from tools.axis_decisions import summon_windows
from tools.axis_document import load_document
from tools.axis_draft import draft
from tools.axis_jammer import propose
from tools.axis_reinforce import vacant_frame

PICK = dict(operator_id="char_4204_mantra", skill=3, module="uniequip_002_mantra")


def jammer(frame=901, row=4, col=4):
    check = dict(type="deployable", actor=DEVICE, row=row, col=col)
    return dict(
        kind="deploy",
        operator_id=DEVICE,
        frame=frame,
        row=row,
        col=col,
        direction="UP",
        when=dict(start=frame - 1, delay=1, all=[check]),
    )


def request():
    return dict(stage_id=ORIGINAL_H5, scene_model="caster_combat", squad=[PICK], actions=[jammer()])


class OriginalMap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()

    def test_ordinary_entry_is_separate_from_the_recal_scenario(self):
        q = request()
        b = OrdinaryH5Battle(self.tables, q)
        self.assertEqual((b.count, b.dp, b.cap, b.life), (62, 10, 99, 3))
        self.assertEqual(b.scene.level["options"]["characterLimit"], 9)
        self.assertEqual(sorted(b.spawns)[:3], [0, 1, 3])
        self.assertEqual(b.inventory[DEVICE], 2)
        self.assertFalse(b.scene.recal.rune_ids)
        self.assertTrue(load_document(q).shared)
        with self.assertRaises(ValueError):
            OrdinaryH5Battle(self.tables, dict(q, recal_rune_ids=[]))
        with self.assertRaises(ValueError):
            OrdinaryH5Battle(self.tables, dict(q, stage_id=STAGE_ID))
        report = run_caster_stage(self.tables, q)
        self.assertEqual(report["remaining_inventory"][DEVICE], 1)
        self.assertFalse({"score", "rune_ids", "rune_selection"}.intersection(report))
        self.assertEqual(report["through_frame"], 1086)
        self.assertEqual(report["stop"], "stage_defeat")

    def test_real_card_cost_cooldown_aura_and_ground_exclusion(self):
        b = OrdinaryH5Battle(self.tables, request())
        b.advance(900)
        self.assertEqual(b.dp, 39)
        b.advance(901)
        self.assertEqual(b.dp, 40)
        self.assertEqual(b.timeline.report()[0]["frame"], 902)
        b.advance(902)
        self.assertEqual((b.dp, b.inventory[DEVICE], b.ready_at[DEVICE]), (0, 1, 1053))
        frost = b.live["w0-f0-a2-n0"]
        b.advance(903)
        self.assertEqual(b.fields.movement_multiplier(frost), 1)
        b.advance(904)
        self.assertTrue(b.fields.disarmed(frost))
        self.assertTrue(b.fields.silenced(frost))
        self.assertEqual(b.fields.movement_multiplier(frost), 0.5)
        self.assertFalse(b.fields.silenced(b.live["w0-f0-a1-n0"]))
        self.assertTrue(any(e.key == "enemy_1037_lunsbr" for e in b.live.values()))
        for e in b.live.values():
            if e.key == "enemy_1037_lunsbr":
                self.assertEqual(b.fields.movement_multiplier(e), 1)
                self.assertFalse(b.fields.disarmed(e))

    def test_proposals_fit_hand_and_do_not_claim_old_kills(self):
        ctx = {}
        data = draft(ORIGINAL_H5, pool=[PICK], limit=1, context=ctx)
        q = data["plans"][0]["request"]
        before = deepcopy(q)
        drones = [
            t.key
            for t in ctx["tasks"]
            if "drone" in (ctx["board"].scene.enemies[t.enemy]["enemyTags"]["m_value"] or ())
        ]
        r = dict(through_frame=5600, leaks=[], field={}, killed_at={})
        b = dict(request=q, runs=[r])
        options = propose(b, ctx)
        self.assertTrue(options)
        self.assertEqual(q, before)
        reserved = {(a["row"], a["col"]) for a in q["actions"] if "row" in a}
        for name, variant, _ in options:
            load_document(variant)
            (hand,) = [x for x in variant["actions"] if x["operator_id"] == DEVICE]
            self.assertNotIn((hand["row"], hand["col"]), reserved)
            self.assertGreaterEqual(hand["frame"], 1471)
            self.assertEqual(hand["when"]["all"][0]["type"], "deployable")
        self.assertFalse(
            propose(dict(b, request=dict(q, actions=q["actions"] + [jammer(), jammer(2500, 2, 5)])), ctx)
        )
        r["killed_at"] = {key: 200 for key in drones}
        self.assertFalse(propose(b, ctx))


class SummonEvidence(unittest.TestCase):
    def test_occupation_host_leaves_and_s3_only(self):
        events = [
            dict(kind="kalton_spawn", frame=10, servant="a", position=[1, 5]),
            dict(kind="kalton_stacked", frame=19, servant="a", position=[1, 5]),
            dict(kind="morphs_skill_effect", skill=2, frame=20),
            dict(kind="kalton_leave", frame=40, servant="a", position=[1, 5]),
            dict(kind="kalton_spawn", frame=40, servant="b", position=[1, 5]),
            dict(kind="kalton_leave", frame=50, servant="b", position=[1, 5]),
        ]

        def row(seq):
            return dict(field=dict(summons=summon_windows(seq)), through_frame=180)

        s2 = row(events)
        self.assertEqual(vacant_frame([s2], (1, 5), 16), 51)
        self.assertEqual(vacant_frame([s2], (1, 8), 16), 16)
        s3 = row(
            events[:2]
            + [
                dict(kind="morphs_skill_effect", skill=3, frame=20),
                dict(kind="morphs_skill_end", skill=3, frame=31),
            ]
            + events[3:]
        )
        self.assertEqual(vacant_frame([s3], (1, 5), 16), 21)
        self.assertEqual(vacant_frame([s3], (1, 5), 28), 28)
        self.assertEqual(vacant_frame([s3], (1, 5), 31), 51)
        self.assertEqual(vacant_frame([s2, s3], (1, 5), 25), 51)
