"""死芒的条件混队与定帧重播。"""

from unittest import TestCase

from arkengine.caster_stage import run_caster_stage
from arkengine.opening_scene import PinnedTables
from tools.axis_native import NativeMap
from tools.axis_probe import jobs, manual_evidence, probe, stage_request
from tools.placement_prior import load_tables
from tools.test_necras_stage import OWNER, TOKEN, events, scenario

M = "char_4152_morphs"


def pair(end=1580):
    return stage_request(
        [
            ("morphs", 2, True, (3, 2, "UP"), "uniequip_002_morphs"),
            ("necras", 2, True, (7, 11, "DOWN"), "uniequip_002_necras"),
        ],
        end,
    )


def gate(q, at=1380):
    button = next(a for a in q["actions"] if a["kind"] == "skill" and a["operator_id"] == OWNER)
    button["when"]["start"] = at
    return q


def withdraw(uid, at, col):
    test = dict(type="summon_at", actor=uid, row=5, col=col)
    return dict(
        kind="servant_withdraw",
        frame=at,
        operator_id=uid,
        row=5,
        col=col,
        if_present=True,
        when=dict(start=at, delay=0, all=[test]),
    )


def replay(slot, conditional):
    times = {1: (600, 1200, 1800, 2400), 2: (715, 1655, 2400 if conditional else 2412), 3: (1150, 1940)}
    q = scenario(slot, *times[slot])
    if slot == 3:
        q["stage_id"] = "sub_03-3-1"
        q["actions"][0].update(row=5, col=7, direction="LEFT")
    if conditional:
        for a in q["actions"][1:]:
            a["when"] = dict(start=a["frame"], delay=0, all=[dict(type="sp_ready", actor=OWNER)])
    return run_caster_stage(PinnedTables(), q)


def signature(r):
    kinds = (
        "servant",
        "tether",
        "necras",
        "dragon",
        "register_block",
        "release_block",
        "attack_start",
        "blocked_enemy_hit",
        "rekindle",
        "projectile",
        "skill_rejected",
        "cast_commit",
    )
    return [
        {k: v for k, v in e.items() if k != "operator_id"} for e in r["events"] if e["kind"].startswith(kinds)
    ]


class NecrasTeamTests(TestCase):
    def test_three_skills_replay_at_the_real_press(self):
        for n in (1, 2, 3):
            with self.subTest(n=n):
                ref, live = replay(n, False), replay(n, True)
                self.assertEqual(
                    (ref["stop"], ref["through_frame"], ref["rng"]),
                    (live["stop"], live["through_frame"], live["rng"]),
                )
                self.assertEqual(signature(ref), signature(live))
                self.assertFalse(events(live, "skill_rejected"))
                if n == 1:
                    self.assertEqual(
                        {e["level"] for e in events(live, "servant_leave") if e["reason"] == "resummon"},
                        {0, 1},
                    )
                if n == 2:
                    self.assertEqual([e["frame"] for e in events(live, "cast_commit")], [715, 1655, 2412])
                if n == 3:
                    self.assertEqual(
                        [e["servant"] for e in events(live, "servant_leave") if e["reason"] == "sacrifice"],
                        [TOKEN + str(i) for i in (3, 2, 5, 4, 7, 6)],
                    )
                    self.assertEqual(
                        next(e["frame"] for e in events(live, "dragon_upgrade") if e["level"] == 6), 2011
                    )

    def test_ally_kill_notifies_the_right_passive_once(self):
        q = gate(pair())
        r = run_caster_stage(load_tables("V080"), q)
        key = "w0-f0-a3-n0"
        order = [
            (e["frame"], e["kind"]) for e in r["events"] if e.get("target") == key and e["frame"] >= 1460
        ]
        self.assertEqual(
            order[:7],
            [
                (1460, "tether_hit"),
                (1460, "tether_effect_ended"),
                (1460, "nightmare_end"),
                (1461, "nightmare_burst"),
                (1461, "nightmare_burst_hit"),
                (1461, "rekindle"),
                (1461, "tether_end"),
            ],
        )
        self.assertEqual(sum(k == "rekindle" for _, k in order), 1)
        self.assertEqual([e["target"] for e in events(r, "tether_death_summons")], ["w0-f0-a1-n2"])
        self.assertFalse([e for e in events(r, "rekindle") if e["frame"] < 1415])

    def test_ui_and_live_tile_conditions_never_cross_owners(self):
        q = gate(pair())
        q["actions"].extend(
            [withdraw(M, 1471, 11), withdraw(OWNER, 1472, 11), withdraw(OWNER, 1473, 3), withdraw(M, 1474, 3)]
        )
        board = NativeMap(q)
        view = board.view(1470, (5, 11))
        choices = {c.uid: c.conditional for c in view.choices if c.kind == "servant_withdraw"}
        self.assertEqual(choices, {OWNER: False, M: True})
        self.assertEqual({p.owner for p in view.pieces if p.kind == "summon" and p.cell == (5, 11)}, {OWNER})
        later = board.view(1487, (5, 11))
        self.assertEqual([later.receipts.get(i) for i in range(4, 8)], [None, "已执行", None, "已执行"])
        self.assertTrue(all(p.cell not in [(5, 11), (5, 3)] for p in later.pieces if p.kind == "summon"))

    def test_probe_records_summoned_damage_and_failed_moves(self):
        job = next(a for a in jobs(("team",), ["necras"]) if a["skill"] == 2)
        result = probe(job)
        self.assertTrue(result["ok"], result["issues"])
        owner, ally = result["actors"]
        self.assertEqual(
            (owner["summons"], owner["blocked"], owner["positive_hits"], ally["positive_hits"]), (1, 7, 73, 3)
        )
        self.assertEqual([z["issues"] for z in result["earlier_attempts"]], [["全员命中未确认"]] * 2)
        blast = dict(kind="servant_blast", frame=472, operator_id=OWNER, damage_q32=1)
        attempt = dict(kind="servant_summon_attempt", frame=472, operator_id=OWNER, source="owner")
        self.assertIsNone(manual_evidence(OWNER, 1, [attempt, blast], 421))
        self.assertIsNotNone(manual_evidence(OWNER, 1, [dict(attempt, source="s1"), blast], 421))
