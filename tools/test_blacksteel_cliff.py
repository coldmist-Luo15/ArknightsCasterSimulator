"""CV-EX-8 局部取证。注入物理包只触发换形边界，不用作通关证明。"""

import math
import unittest
from copy import deepcopy

from arkengine.caster_catalog import AMIYA, HAZE, IRIS, MORPHEUS, PURGATORY
from arkengine.caster_stage import run_caster_stage
from arkengine.eyja_aura import EYJA
from arkengine.fixed import ONE
from arkengine.lin_incoming import CLIFF
from arkengine.opening_scene import PinnedTables, _enemy_level_row, load_opening_scene
from arkengine.v080_tables import V080Tables
from tools.threat_audit import _attack_lines, attacks

BOSS = "w0-f1-a7-n0"


def sample(hits, *, bait, last_entry=3512):
    members = [
        (EYJA, 90, 2, 271, 7, 11, "DOWN"),
        (MORPHEUS, 90, 2, 842, 3, 2, "UP"),
        (IRIS, 80, 2, 1502, 2, 5, "RIGHT"),
        (AMIYA, 80, 3, 2042, 4, 2, "DOWN"),
        (HAZE, 70, 2, 2552, 2, 6, "RIGHT"),
        (PURGATORY, 80, 1, 4599 if bait else last_entry, 6, 9, "LEFT" if bait else "UP"),
    ]
    squad = []
    actions = []
    for uid, level, skill, frame, row, col, direction in members:
        squad.append(
            dict(
                operator_id=uid,
                level=level,
                elite=2,
                potential=6,
                skill=skill,
                skill_level=10,
                module="uniequip_002_" + uid.split("_")[-1],
                module_level=3,
            )
        )
        actions.append(dict(operator_id=uid, frame=frame, kind="deploy", row=row, col=col, direction=direction))
    actions.insert(2, dict(kind="skill", operator_id=MORPHEUS, frame=1404))
    if bait:
        actions.append(dict(kind="withdraw", operator_id=PURGATORY, frame=4650))
    return run_caster_stage(
        V080Tables(),
        dict(
            stage_id="act28side_ex08",
            scene_model="caster_combat",
            squad=squad,
            actions=actions,
            end_frame=5000 if bait else 5450,
            clock=dict(
                cost_input_order="cost_before_input", spawn_schedule="native_wave", fragment_start_frame=0
            ),
            movement=dict(first_born_tick_delay_frames=1),
            battle_random_seed=451139,
            map_random_seed=451141,
            ally_physical_hits=[dict(frame=f, source="phase_test", target=BOSS, attack=100000) for f in hits],
        ),
    )


class CliffTests(unittest.TestCase):
    def test_sparse_level_overlay_never_mutates_base(self):
        t = PinnedTables()
        scene = load_opening_scene(stage_id="act28side_ex08", tables=t)
        db = {e["Key"]: e["Value"] for e in t.read("levels/enemydata/enemy_database.json")["enemies"]}
        self.assertEqual(scene.enemy_level(CLIFF), "BOSS")
        row = scene.enemies[CLIFF]
        self.assertEqual(
            [row["attributes"][x]["m_value"] for x in ("maxHp", "atk", "def", "magicResistance")],
            [65000, 1300, 2500, 70],
        )
        self.assertEqual(len(row["skills"]), 2)
        self.assertEqual(db[CLIFF][0]["enemyData"]["attributes"]["maxHp"]["m_value"], 45000)
        base = [
            dict(level=0, enemyData=dict(flag=dict(m_defined=True, m_value=True), skills=[1])),
            dict(level=1, enemyData=dict(flag=dict(m_defined=True, m_value=False), skills=None)),
        ]
        original = deepcopy(base)
        got = _enemy_level_row({"k": base}, "k", 1)
        self.assertIs(got["flag"]["m_value"], False)
        self.assertEqual(got["skills"], [1])
        self.assertEqual(base, original)
        for entries in (base[:1], base[1:] * 2, [base[0]] * 2):
            with self.assertRaises(ValueError):
                _enemy_level_row({"k": entries}, "k", 1)

    def test_depleted_first_health_bar_is_not_a_kill(self):
        report = sample([4366], bait=False)
        self.assertEqual(report["phase_release_frames"][BOSS], 4366)
        self.assertNotIn(BOSS, report["scheduler_release_frames"])
        self.assertIsNone(report["wave_schedule_pending"])
        self.assertTrue(any(k.startswith("w1-") for k in report["remaining_hp_q32"]))
        self.assertEqual(report["remaining_hp_q32"][BOSS], 65000 * ONE)
        ev = report["events"]
        first = next(e for e in ev if e["kind"] == "cliff_skill_start")
        self.assertEqual(len(first["shots"]), 3)
        self.assertEqual(first["holder"], PURGATORY)
        self.assertEqual(first["shots"], [4017, 4023, 4030])
        self.assertEqual([e["frame"] for e in ev if e["kind"] == "cliff_skill_release"], [4017])
        self.assertTrue(
            any(
                e["kind"] == "egun_hit"
                and e["holder"] == PURGATORY
                and e["frame"] == 4018
                and e["hp_after_q32"] == 0
                for e in ev
            )
        )
        self.assertTrue(next(e["lost"] for e in ev if e["kind"] == "cliff_skill_end"))
        self.assertFalse(any(e["kind"] == "cliff_blink" for e in ev))
        debuff = next(e for e in ev if e["kind"] == "cliff_vent_debuff")
        self.assertAlmostEqual(debuff["defense"], 750)
        self.assertEqual(debuff["until"] - debuff["frame"], 31)

    def test_initial_burst_keeps_target_while_still_present(self):
        ev = sample([4366], bait=False, last_entry=4050)["events"]
        first = next(e for e in ev if e["kind"] == "cliff_skill_start")
        self.assertEqual((first["holder"], first["frame"]), (PURGATORY, 4081))
        self.assertFalse(
            any(
                e.get("holder") == PURGATORY and e["kind"].endswith("_start") and 4050 <= e["frame"] < 4080
                for e in ev
            )
        )
        self.assertEqual(first["shots"], [4152, 4158, 4165])
        self.assertEqual([e["frame"] for e in ev if e["kind"] == "cliff_skill_release"], first["shots"])
        self.assertFalse(next(e["lost"] for e in ev if e["kind"] == "cliff_skill_end"))

    def test_rebirth_stun_blink_and_final_death(self):
        r = sample([3000, 3173, 3700, 4900], bait=True)
        ev = r["events"]

        def events(kind):
            return [e for e in ev if e["kind"] == kind]

        self.assertEqual([e["frame"] for e in events("ally_physical_impact")], [3000, 4900])
        self.assertEqual([e["frame"] for e in events("cliff_clear_vent")], [3568] * 5)
        self.assertTrue(all(e["after"] == 0 for e in events("cliff_clear_vent")))
        self.assertEqual(r["phase_release_frames"][BOSS], 3000)
        self.assertEqual(r["scheduler_release_frames"][BOSS], 4900)
        debuff = events("cliff_vent_debuff")[0]
        self.assertEqual(debuff["frame"], 4505)
        self.assertAlmostEqual(debuff["defense"], (2500 + 1000) * 0.3)
        self.assertEqual(debuff["attack_ratio_q32"], -ONE // 2)
        (reborn,) = events("cliff_rebirth")
        self.assertEqual((reborn["frame"], reborn["period"], reborn["protected_until"]), (3600, 60, 3900))
        first, second = events("cliff_skill_start")
        self.assertEqual(first["holder"], PURGATORY)
        (blink,) = events("cliff_blink")
        self.assertAlmostEqual(math.dist(blink["before"], blink["after"]), 1.5)
        self.assertNotIn(PURGATORY, events("cliff_cross_stun")[0]["holders"])
        self.assertLess(second["frame"] - blink["frame"], 10)
        self.assertEqual([e["frame"] for e in events("cliff_skill_release")], second["shots"])
        self.assertEqual(len(second["shots"]), 6)
        chains = [x for x in attacks(ev) if x["source"] == BOSS]
        self.assertTrue(any(len(c["releases"]) == 6 for c in chains))
        self.assertTrue(list(_attack_lines(chains, {})))

    def test_lost_shell_target_is_distinct_from_blast_recipient(self):
        def ev(frame, kind, holder="a", **kw):
            return dict(frame=frame, kind=kind, holder=holder, source="c", **kw)

        (chain,) = attacks(
            [
                ev(1, "bombardier_start"),
                ev(32, "bombardier_release"),
                dict(frame=34, kind="withdraw", operator_id="a"),
                ev(39, "bombardier_impact", release_frame=32, holders=["b"]),
                ev(39, "bombardier_hit", "b", hp_after_q32=0),
            ]
        )
        (shot,) = chain["releases"]
        self.assertEqual(shot["target"], "a")
        self.assertNotIn("hit", shot)
        self.assertEqual(shot["left"]["frame"], 34)
        self.assertEqual(shot["blast"]["hits"]["b"]["hp_after"], 0)
