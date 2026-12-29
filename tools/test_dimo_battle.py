"""涤墨指标、拓印、近远程转换与连续回放的可执行核对。"""
import json
from pathlib import Path
import unittest

from arkengine.battle_snapshot import snapshot
from arkengine.caster_stage import run_caster_stage
from arkengine.dimo_battle import DimoBattle
from arkengine.dimo_scene import FISH, FROG, KNIFE, MOUNTAIN, SOLDIER, SUPPLY, WORDS
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables
from arkengine.replay_scope import combat_scope


FIXTURES = Path(__file__).resolve().parent / "fixtures/dimo"
LOGOS = "char_4133_logos"
EYJA = "char_180_amgoat"
MANTRA = "char_4204_mantra"
NYMPH = "char_4146_nymph"


def read(name):
    return json.loads((FIXTURES / (name + ".json")).read_bytes())


def place(b, uid, r, c):
    b.player(dict(frame=b.frame, operator_id=uid, row=r, col=c, direction="UP"))


def events(b, kind):
    return [e for e in b.events if e["kind"] == kind]


class DimoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()

    def local(self, score=835):
        q = read("requests/A01")
        q.update(read(f"contracts-{score}"), actions=[])
        b = DimoBattle(self.tables, q)
        # 局部对照不借用前段友军输出，也不混进原生出怪。
        b.spawns = {5000: []}
        b.dp = b.cap
        return b

    def test_two_cost_contracts_differ_after_payment_only(self):
        for score, extra in ((825, 5), (835, 10)):
            b = self.local(score)
            self.assertEqual((b.scene.recal.score, len(b.selection_report())), (score, 49))
            self.assertEqual(b.scene.recal.scoring["bonus"], 50)
            self.assertEqual((b.life, b.scene.level["options"]["characterLimit"]), (1, 5))
            b.dp = 27
            place(b, LOGOS, 5, 6)
            self.assertEqual(b.dp, 27)
            self.assertEqual(events(b, "deploy_rejected")[-1]["reason"], "tile_unavailable")
            place(b, LOGOS, 5, 3)
            self.assertEqual((b.operators[LOGOS].paid, b.dp), (19, max(0, 8 - extra)))
            self.assertEqual(len(events(b, "deployment_extra_cost")), 1)

    def test_frog_two_coins_each_hit_two_in_reverse_deployment_order(self):
        b = self.local()
        place(b, LOGOS, 5, 5)
        place(b, EYJA, 4, 6)
        b.advance(31)
        frog = b.spawn_extra(FROG, 25, "test")
        frog.cursor.position = (6, 7)
        profile = b.hostile.current_profile(frog)
        self.assertEqual((frog.coins, profile["limit"], profile["radius"]), (2, 2, 3.75))
        self.assertEqual(frog.attr("atk") * profile["attack_scale"], 5400)
        b.advance(61)
        self.assertEqual(frog.coins, 1)
        b.dp = b.cap
        place(b, MANTRA, 5, 5)
        place(b, NYMPH, 4, 6)
        b.advance(170)
        self.assertEqual([(e["remaining"], e["targets"]) for e in events(b, "coin_released")],
                         [(1, [EYJA, LOGOS]), (0, [NYMPH, MANTRA])])
        self.assertEqual(len(events(b, "enemy_spell_hit")), 4)
        self.assertEqual(b.hostile.current_profile(frog)["kind"], "melee")

    def test_frog_no_shot_if_only_target_retreated_before_release(self):
        b = self.local()
        place(b, LOGOS, 5, 5)
        frog = b.spawn_extra(FROG, 25, "test")
        frog.cursor.position = (6, 7)
        b.advance(29)
        self.assertFalse(events(b, "enemy_attack_start"))
        b.advance(35)
        self.assertTrue(events(b, "enemy_attack_start"))
        b.player(dict(kind="withdraw", operator_id=LOGOS, frame=b.frame))
        b.advance(100)
        self.assertEqual(frog.coins, 2)
        self.assertFalse(events(b, "coin_released"))

    def test_carp_exposed_resistance_print_and_natural_cooldowns(self):
        for printed in (True, False):
            b = self.local()
            carp = b.spawn_extra(FISH, 22, "test")
            self.assertEqual((carp.attr("massLevel"), carp.attr("blockVolume"), carp.hp/ONE), (6, 2, 72500))
            b.advance(220)
            self.assertIs(b.fields.carp[6, 7], carp)
            self.assertFalse(b.targetable(None, carp))
            if printed:
                b.fields.next_print = 221
            b.advance(330)
            surface, = events(b, "carp_surface")
            exposed, = events(b, "carp_exposed")
            self.assertEqual(surface["printed"], printed)
            self.assertEqual(surface["dive_ready"] - surface["frame"], 1200 if printed else 30)
            self.assertEqual(exposed["frame"], surface["complete_frame"])
            self.assertEqual(carp.stun_until, exposed["frame"] + 150 if printed else 0)
            self.assertTrue(b.targetable(None, carp))
            self.assertEqual(b.fields.words[6, 7], "Empty")
            self.assertEqual(len(events(b, "carp_jump")), int(not printed))

    def test_stamp_damages_before_blocking_and_spaces_summons(self):
        b = self.local()
        m = b.spawn_extra(MOUNTAIN, 3, "test")
        m.cursor.position = (5, 4)
        m.stun_until = 100
        b.fields.next_print = 10
        b.advance(20)
        self.assertEqual(m.hp/ONE, 26600)
        print_event, = events(b, "print_effect")
        blocked = print_event["blocked"]
        self.assertIn((3, 6), blocked)
        self.assertNotIn((4, 10), blocked)
        b.advance(50)
        soldiers = [x for x in events(b, "spawn") if x["enemy"] == SOLDIER]
        self.assertEqual([x["frame"] for x in soldiers], [28, 37])
        self.assertTrue(all(x["cell"] == (4, 10) for x in soldiers))

    def test_first_two_prints_and_camp_order(self):
        b = self.local()
        b.advance(660)
        first, = events(b, "print_damage")
        self.assertEqual((first["frame"], first["effect_frame"], first["reset_frame"],
                          b.fields.next_print), (600, 609, 659, 1799))
        arrivals = [(x["frame"], x["cell"]) for x in events(b, "spawn") if x["enemy"] == SOLDIER]
        self.assertEqual(arrivals, [(618, (3, 6)), (627, (3, 6)), (636, (4, 10)), (645, (4, 10))])

    def test_blocked_at_damage_not_at_delayed_effect(self):
        b = self.local()
        mountain = b.spawn_extra(MOUNTAIN, 3, "test")
        mountain.cursor.position = (5, 4)
        mountain.stun_until = 100
        b.fields.next_print = 1
        b.advance(2)
        b.finish_enemy(mountain)
        b.advance(60)
        self.assertIn((3, 6), events(b, "print_effect")[0]["blocked"])
        self.assertEqual([x["cell"] for x in events(b, "spawn") if x["enemy"] == SOLDIER], [(4, 10)]*2)

    def test_fortune_seals_f5_until_ink_print(self):
        b = DimoBattle(self.tables, read("requests/A05"))
        b.advance(1825)
        self.assertEqual([e["frame"] for e in events(b, "print_damage")], [600, 1799])
        self.assertEqual([(e["frame"], e["cell"]) for e in events(b, "carp_jump")],
                         [(1248, (4, 5)), (1368, (4, 4)), (1488, (4, 5)),
                          (1608, (4, 4)), (1728, (4, 5))])
        surface, = events(b, "carp_surface")
        self.assertEqual((surface["frame"], surface["cell"], surface["printed"]), (1808, (4, 5), True))
        exposed, = events(b, "carp_exposed")
        self.assertEqual((exposed["frame"], exposed["stunned_until"]), (1825, 1975))
        self.assertEqual((b.fields.words[5, 4], b.fields.words[4, 5]), ("Fortune", "Empty"))

    def test_unsealed_f5_and_snow_pull_can_dive_again(self):
        b = DimoBattle(self.tables, read("requests/H01"))
        b.advance(1825)
        dives = events(b, "carp_dive")
        self.assertEqual([(x["frame"], x["cell"]) for x in dives], [(1120, (3, 5)), (1733, (5, 4))])
        self.assertEqual([(x["frame"], x["cell"], x["printed"]) for x in events(b, "carp_surface")],
                         [(1608, (6, 4), False), (1808, (5, 4), True)])

    def test_carving_a_ridge_and_replacing_a_word(self):
        b = self.local()
        b.fields.next_print = 1
        b.advance(11)
        self.assertIn((2, 1), b.fields.ridges)
        self.assertEqual(b.scene.tile(2, 1)["buildableType"], "RANGED")
        place(b, KNIFE, 2, 1)
        b.advance(41)
        self.assertNotIn((2, 1), b.fields.ridges)
        self.assertEqual(b.scene.tile(2, 1)["buildableType"], "MELEE")
        self.assertEqual(b.inventory[WORDS["Highland"]], 1)
        self.assertEqual(b.inventory[KNIFE], 0)
        place(b, WORDS["Highland"], 6, 3)
        b.advance(56)
        self.assertEqual((b.fields.words[6, 3], b.inventory[KNIFE]), ("Highland", 1))
        self.assertGreater(b.ready_at[KNIFE], 56)

    def test_knife_forces_orthogonal_retreat_only_at_end(self):
        b = self.local()
        place(b, LOGOS, 5, 3)
        place(b, MANTRA, 4, 3)
        b.dp = b.cap
        place(b, KNIFE, 5, 4)
        b.advance(29)
        self.assertIn(LOGOS, b.operators)
        b.advance(30)
        self.assertNotIn(LOGOS, b.operators)
        self.assertIn(MANTRA, b.operators)
        self.assertTrue(events(b, "knife_forced_withdraw"))

    def test_supplies_not_hud_or_attack_targets_but_carp_blocks_victory(self):
        b = self.local()
        b.dp = 0
        b.fields.next_print = 1
        b.advance(11)
        self.assertEqual(len(b.supplies), 2)
        self.assertFalse(any(e.key == SUPPLY for e in b.live.values()))
        b.advance(300)
        self.assertEqual([x["reason"] for x in events(b, "supply_end")], ["hole", "reached_exit"])
        self.assertEqual([x["gained"] for x in events(b, "supply_cost")], [5])
        fish, = (e for e in b.live.values() if e.key == FISH)
        for e in list(b.live.values()):
            if e is not fish:
                b.finish_enemy(e)
        self.assertFalse(b.objectives_clear())
        b.finish_enemy(fish)
        self.assertTrue(b.objectives_clear())
        self.assertEqual(b.count, 57)
        self.assertIn(fish.id, [e.get("instance_id") for e in b.objective_schedule()["events"]])

    def test_official_entry_and_branch_replay(self):
        q = read("requests/A05")
        r = run_caster_stage(self.tables, q)
        scope = combat_scope(self.tables, q, r)
        self.assertEqual((r["score"], r["stop"], scope["status"]), (835, "stage_defeat", "observed"))
        self.assertFalse(scope["combat_unresolved"])
        self.assertEqual(r["hud_count"]["total"], 57)
        self.assertFalse(any(p["operator_id"] == "char_4152_morphs" for p in q["squad"]))
        b = DimoBattle(self.tables, q)
        b.advance(1487)
        self.assertEqual(b.fields.words[5, 4], "Fortune")
        self.assertEqual(b.fields.words[1, 1], "Empty")
        restored = snapshot(b).restore(self.tables)
        self.assertEqual(restored.run()["events"], r["events"])
        self.assertGreater(r["through_frame"], 2000)
        self.assertGreater(r["spawned_objectives"], r["hud_count"]["processed"])
