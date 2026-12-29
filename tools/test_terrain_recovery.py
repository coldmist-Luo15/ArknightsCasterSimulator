"""Terrain recovery on the real scene and unit objects, including move/reset/HP-cap cases."""

import unittest
from types import SimpleNamespace

from arkengine.caster_catalog import MORPHEUS
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables, load_opening_scene
from arkengine.terrain_recovery import advance_runes, healing_ratio, rune_tiles
from arkengine.volley_damage import _raw_f32

from .axis_compare import settled
from .axis_review import ReplayRunner


class TestRune(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()
        cls.scene = load_opening_scene(tables=cls.tables, stage_id="wk_melee_5")

    def test_recognize_only_the_supported_attribute(self):
        self.assertEqual(rune_tiles(self.scene), {(3, 4): _raw_f32(0.03), (2, 5): _raw_f32(0.03)})
        tile = self.scene.tile(2, 5)
        for change in (
            dict(effects=["other"]),
            dict(tileKey="tile_road"),
            dict(playerSideMask="OTHER"),
            dict(blackboard=[*tile["blackboard"], {"key": "UNKNOWN"}]),
            dict(blackboard=[dict(tile["blackboard"][0], value=-1)]),
        ):
            self.assertIsNone(healing_ratio(dict(tile, **change)))

    def test_period_and_hp_are_shared_with_incoming_and_summons(self):
        def unit():
            return dict(
                placement=dict(row=2, col=5, frame=3), maximum=2000 * ONE, hp=1500 * ONE, healable=False
            )

        units = {
            "caster": unit(),
            "summon": dict(unit(), summoner="caster", placement=dict(row=3, col=4, frame=3)),
        }
        incoming = SimpleNamespace(units={k: dict(u) for k, u in units.items()})
        w = SimpleNamespace(hp=units["caster"]["hp"], incoming=incoming, note_mount=lambda *args: None)
        logs = []
        b = SimpleNamespace(
            uid="caster",
            units=units,
            world=w,
            step=_raw_f32(self.tables.fixed_timestep()),
            log=lambda kind, f, **ev: logs.append((kind, f, ev)),
            healing_tiles=rune_tiles(self.scene),
        )
        advance_runes(b, 3)
        self.assertFalse(logs)
        for f in range(4, 34):
            advance_runes(b, f)
        # At 2,000 HP the Q32 period is 71,582,790. A fixed tick is
        # 143,165,440, just short of two full increments. Retain the fraction.
        self.assertEqual(
            [o[2]["restored_q32"] for o in logs if o[2]["target"] == "caster"], [ONE] + [2 * ONE] * 29
        )
        self.assertEqual(w.hp, 1559 * ONE)
        self.assertEqual(incoming.units["summon"]["hp"], w.hp)
        u = units["caster"]
        u.update(hp=1000 * ONE - ONE // 2, maximum=1000 * ONE)
        units["summon"]["hp"] = 0
        advance_runes(b, 34)
        self.assertEqual(w.hp, 1000 * ONE)
        self.assertEqual(logs[-1][2]["restored_q32"], ONE // 2)
        self.assertEqual(units["summon"]["hp"], 0)
        old = u["rune_timer"]
        u["placement"]["row"] = 1
        advance_runes(b, 35)
        self.assertNotIn("rune_timer", u)
        u["placement"]["row"] = 2
        advance_runes(b, 36)
        self.assertIsNot(u["rune_timer"], old)
        self.assertEqual(logs[-1][1], 34)

    def test_ce5_complete_from_start(self):
        uid = MORPHEUS
        card = dict(
            operator_id=uid,
            elite=2,
            level=90,
            potential=6,
            skill=2,
            skill_level=10,
            module="uniequip_002_morphs",
            module_level=3,
        )
        actions = [dict(kind="deploy", operator_id=uid, frame=1, row=2, col=5, direction="RIGHT")]
        for f, enemy, r, c in [
            (361, "w0-f1-a1-n0", 2, 8),
            (2494, "w0-f2-a3-n1", 1, 7),
            (4710, "w0-f3-a4-n0", 3, 7),
        ]:
            actions.append(
                dict(
                    kind="skill",
                    operator_id=uid,
                    frame=f,
                    when=dict(
                        start=0,
                        delay=0,
                        all=[
                            dict(type="sp_ready", actor=uid),
                            dict(type="enemy_at", target=enemy, row=r, col=c),
                        ],
                    ),
                )
            )
        runner = ReplayRunner(
            dict(stage_id="wk_melee_5", scene_model="caster_combat", squad=[card], actions=actions),
            [],
            digest=True,
        )
        row = runner.run(1, (627819779, 1207152059))
        self.assertTrue(settled(row))
        self.assertEqual((row["outcome"], row["through_frame"], len(row["killed_at"])), ("loss", 6826, 39))
        heals = [e for e in runner.report["events"] if e["kind"] == "tile_hp_recovery"]
        self.assertEqual((heals[0]["frame"], heals[-1]["frame"]), (5668, 6057))
        self.assertEqual(sum(e["restored_q32"] for e in heals), 746 * ONE)
        self.assertTrue(all(e["target"] == uid for e in heals))
