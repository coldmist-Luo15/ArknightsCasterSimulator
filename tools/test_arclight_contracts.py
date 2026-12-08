import json
from pathlib import Path
from types import SimpleNamespace
import unittest

from arkengine.arclight_battle import ArclightBattle, BOOTH, POLICE, RUSH, SHIELD, STAR
from arkengine.arclight_contracts import selection, tree
from arkengine.arclight_scene import load_scene
from arkengine.caster_catalog import GALLUS, HAZE, MORPHEUS, resolve_caster_loadout
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables
from tools.seed_simulation import tables_for


RUN=Path(__file__).resolve().parents[1]/"runs/2026-12-07-arclight-775"


def read(name):
    return json.loads((RUN/name).read_text("utf8"))


def battle(actions=None):
    q=read("825-opening-request.json")
    if actions is not None:
        q["actions"]=actions
    return ArclightBattle(tables_for(q),q)


class GallusSharedBoardTests(unittest.TestCase):
    def opening(self, *extra):
        q = read("825-opening-request.json")
        q["squad"] = [dict(operator_id=GALLUS) if p["operator_id"]=="char_377_gdglow" else p for p in q["squad"]]
        q["actions"] = [dict(frame=360, operator_id=MORPHEUS, row=4, col=10, direction="LEFT"),
                        dict(frame=571, operator_id=MORPHEUS, kind="skill"),
                        dict(frame=1050, operator_id=GALLUS, row=3, col=10, direction="UP"), *extra]
        return ArclightBattle(tables_for(q), q)

    def test_zero_slot_at_capacity_still_pays_contract_cost(self):
        b = self.opening()
        for uid, row, col in [(MORPHEUS, 4, 10), ("char_4133_logos", 3, 10), ("char_213_mostma", 3, 9),
                              ("char_501_durin", 2, 6), ("char_4146_nymph", 4, 9)]:
            b.dp = b.cap
            b.player(dict(frame=0, operator_id=uid, row=row, col=col, direction="UP"))
        self.assertEqual(len(b.operators), b.scene.level["options"]["characterLimit"])
        b.dp = 15
        b.player(dict(frame=0, operator_id=GALLUS, row=5, col=6, direction="UP"))
        self.assertIn(GALLUS, b.operators)
        self.assertEqual((b.operators[GALLUS].paid, b.dp), (3, 2))
        b.player(dict(frame=0, operator_id=HAZE, row=6, col=7, direction="LEFT"))
        self.assertEqual(b.events[-1]["reason"], "deployment_limit")

    def test_first_hit_marks_before_own_and_allied_damage(self):
        b = self.opening()
        b.advance(1120)
        mark = next(e for e in b.events if e["kind"]=="gallus_mark")
        hit = next(e for e in b.events if e["kind"]=="gallus_hit")
        target = b.live[hit["target"]]
        self.assertEqual((mark["frame"], mark["target"]), (hit["frame"], target.id))
        self.assertEqual((target.attr("magicResistance"), hit["marked_res_before_pen_q32"]/ONE), (80, 60))
        self.assertTrue(any(e.get("operator_id")==MORPHEUS and e.get("target")==target.id and
                            e.get("marked_res_before_pen_q32")==60*ONE for e in b.events))

    def test_bolt_after_withdraw_uses_release_attack_and_cannot_mark(self):
        b = self.opening(dict(frame=1107, operator_id=GALLUS, kind="withdraw"))
        b.advance(1106)
        self.assertTrue(any(e["kind"]=="gallus_release" and e["frame"]==1106 for e in b.events))
        power = b.attack(b.operators[GALLUS])/ONE
        b.advance(1120)
        hit, = (e for e in b.events if e["kind"]=="gallus_hit")
        self.assertGreater(hit["frame"], 1107)
        self.assertAlmostEqual(hit["damage"], power*.2, places=4)
        self.assertFalse(any(e["kind"]=="gallus_mark" for e in b.events))
        self.assertEqual([e["buffs"] for e in b.events if e["kind"]=="gallus_card_buffs"],
                         [["supmech_t[flag]"], [], ["supmech_t[flag]"]])


class HazeSharedBoardTests(unittest.TestCase):
    def opening(self, *later):
        return battle([
            dict(frame=360, operator_id=MORPHEUS, row=4, col=10, direction="LEFT"),
            dict(frame=571, operator_id=MORPHEUS, kind="skill"),
            dict(frame=1050, operator_id=HAZE, row=3, col=10, direction="UP"),
            *later,
        ])

    def test_mark_shared_before_damage_expires_and_skill_uses_gravity(self):
        b = self.opening(dict(frame=1850, operator_id=HAZE, kind="skill"))
        b.advance(1152)
        first = next(e for e in b.events if e["kind"] == "haze_hit")
        target = b.live[first["target"]]
        before_mark = target.attr("magicResistance")
        self.assertEqual(before_mark, 80)
        marked = first["marked_res_before_pen_q32"]/ONE
        self.assertAlmostEqual(marked, 56, places=5)
        source = b.operators[HAZE]
        self.assertAlmostEqual(first["damage"], b.attack(source)/ONE*(1-(marked-10)/100), places=4)
        allies = [e for e in b.events if e.get("target") == target.id and e.get("operator_id") == MORPHEUS
                  and e.get("marked_res_before_pen_q32") == first["marked_res_before_pen_q32"]]
        self.assertTrue(any(e["effective_damage"] > 0 for e in allies))
        self.assertEqual(b.enemy_resistance_raw(target), 80*ONE)
        self.assertTrue(any(e["kind"] == "haze_res_restored" and e["frame"] == 1152 for e in b.events))
        source.hp = 800*ONE
        b.advance(1851)
        entered = next(e for e in b.events if e["kind"] == "haze_skill_start")
        self.assertEqual((entered["frame"], entered["max_hp_q32"], entered["source_hp_q32"]),
                         (1851, 380*ONE, 200*ONE))
        self.assertEqual(entered["attack_speed"], b.attack_speed(source, 60))
        self.assertEqual(source.handler.gauge.state.points, 0)

    def test_released_bolt_survives_withdraw_without_mark_or_personal_penetration(self):
        b = self.opening(dict(frame=1115, operator_id=HAZE, kind="withdraw"))
        b.advance(1114)
        attack = b.operators[HAZE].handler.attack_power()/ONE
        b.advance(1152)
        hits = [e for e in b.events if e["kind"] == "haze_hit"]
        self.assertEqual(len(hits), 1)
        self.assertGreater(hits[0]["frame"], 1115)
        self.assertAlmostEqual(hits[0]["damage"], attack*.2, places=4)
        self.assertFalse(any(e["kind"] == "haze_res_down" for e in b.events))
        self.assertNotIn(HAZE, b.operators)

    def test_logos_flat_reduction_precedes_haze_and_does_not_double_on_refresh(self):
        b = self.opening()
        b.advance(1121)
        target = b.live[next(e["target"] for e in b.events if e["kind"] == "haze_hit")]
        uid = "char_4133_logos"
        logos = SimpleNamespace(uid=uid, card=b.cards[uid])
        for _ in range(2):
            b.logos.prepare_arts(logos, target, 1000*ONE)
            self.assertAlmostEqual(b.enemy_resistance_raw(target)/ONE, (80-10)*.7, places=5)
        b.advance(1152)
        self.assertEqual(b.enemy_resistance_raw(target), 70*ONE)


class ContractTreeTests(unittest.TestCase):
    def test_original_video_and_whole_tree(self):
        data=tree()
        self.assertEqual((len(data["nodes"]),len(data["roads"]),len(data["packs"])),(75,75,9))
        selected,score=selection(read("selection-775.json"))
        self.assertEqual((len(selected),score["node_points"],score["bonus"],score["score"]),(49,735,40,775))
        self.assertEqual(list(score["dimensions"].values()),[145,260,150,110,80,30])
        self.assertEqual([p["points"] for p in score["packs"]],[75,100,120,40,40,90,90,100,80])
        self.assertEqual(sum(p["maximum"] for p in score["packs"])+sum(p["bonus"] for p in data["packs"]),880)
        for name,r in read("contract-routes.json").items():
            with self.subTest(name=name):
                self.assertEqual(selection(r["request"])[1]["score"],r["score"])

    def test_mutually_exclusive_paths_and_keypoints(self):
        for ids in (["global_costrecovery_1","global_costrecovery_2"],["gx_cbterm_7"],["unknown"],["enemy_atk_1"]*2):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                selection(dict(crisis_rune_ids=ids))
        self.assertEqual(selection(dict(crisis_rune_ids=["char_deploy_attribute_add_2"]))[1]["score"],10)
        with self.assertRaises(ValueError):
            selection(dict(crisis_rune_ids=["char_deploy_attribute_add_2"],crisis_unlocked_keypoints=[]))

    def test_all_62_effects_load_through_legal_selections(self):
        data=tree()
        maximum=read("contract-routes.json")["全图指标上限"]["request"]["crisis_rune_ids"]
        union=set()
        for node in (n for n in data["nodes"] if n.get("rune")):
            ids=list(maximum)
            if node["rune"] not in ids:
                other,=(n["rune"] for n in data["nodes"] if n.get("rune") in ids and n.get("mutex")==node["mutex"])
                ids.remove(other)
                ids.append(node["rune"])
            scene=load_scene(PinnedTables(),dict(crisis_rune_ids=ids))
            union.update(scene.recal.rune_ids)
        self.assertEqual(len(union),62)

    def test_two_sided_masks_and_historical_panel(self):
        q=read("selection-775.json")
        t=PinnedTables()
        s=load_scene(t,q)
        self.assertEqual(s.level["options"]["maxLifePoint"],1)
        self.assertEqual(s.level["options"]["characterLimit"],5)
        self.assertEqual(s.recal.squad_limit,13)
        self.assertEqual(s.recal.received,{"physical":.4})
        panel = dict(cost=3, attackSpeed=100, respawnTime=64)
        modified = s.recal.prepare_panel("x", "SPECIAL", panel)
        self.assertEqual(modified["cost"], 6)
        for attr, base in panel.items():
            self.assertEqual(s.recal.prepare_panel("x", "SPECIAL", {attr: base}), {attr: modified[attr]})
        b=battle([])
        necras=resolve_caster_loadout(b.tables,"死芒",skill=2,module="X",module_level=3)
        a=SimpleNamespace(uid=necras["operator_id"],card=necras,row=6,col=7)
        self.assertEqual(round(b.attack(a)/ONE),562)
        for char in ("MEDIC","TANK","WARRIOR","PIONEER"):
            self.assertIn(char,s.recal.deploy_class_effects)
        self.assertNotIn("CASTER",s.recal.deploy_class_effects)

    def test_waves_nested_ejection_and_hud(self):
        b=battle([])
        b.advance(12)
        self.assertEqual(sum(e["enemy_key"]!=STAR for rows in b.spawns.values() for e in rows),42)
        parent=next(e for e in b.live.values() if e.key==BOOTH+"_b")
        self.assertEqual((parent.board["Boom.atk_scale"],parent.board["passive.max_stack_cnt"]),(2.5,70))
        original=parent.id
        for expected in (BOOTH,POLICE):
            f=b.frame
            b.finish_enemy(parent)
            self.assertFalse(b.objectives_clear())
            b.advance(f+30)
            self.assertTrue(any(e["kind"]=="booth_explosion" and e["frame"]==f+30 and e["source"]==parent.id for e in b.events))
            b.advance(f+33)
            parent=b.live[parent.id+"/eject"]
            self.assertEqual(parent.key,expected)
            self.assertEqual(parent.birth,f+33)
        b.finish_enemy(parent)
        self.assertFalse(b.death_queue)
        b.request["end_frame"]=b.frame
        out=b.run()
        self.assertEqual(out["hud_count"],dict(processed=1,total=42))
        self.assertEqual(len([e for e in b.enemies if e.startswith(original)]),3)

    def test_resources_immunities_and_actual_terrain(self):
        b=battle([])
        b.advance(359)
        self.assertEqual(b.dp,18)
        b.advance(360)
        self.assertEqual(b.dp,19)
        a=dict(frame=360,operator_id=MORPHEUS,row=4,col=10,direction="UP")
        b.player(a)
        self.assertEqual(b.dp,0)
        self.assertEqual((b.events[-1]["kind"],b.events[-1]["paid"]),("deployment_extra_cost",0))
        b.player(dict(operator_id=MORPHEUS,kind="withdraw"))
        self.assertEqual(b.dp,9)
        self.assertNotIn("deployment_extra_cost",[e["kind"] for e in b.events[-1:]])
        # V080 满潜莫菲丝的基础再部署为 70 秒，弧光指标增加 75%。
        self.assertEqual(b.cards[MORPHEUS]["panel_attributes"]["respawnTime"],70 * 1.75)
        self.assertEqual(b.forbidden,{(r,8) for r in (3,4,5,6)})
        self.assertEqual({need for _,need in b.fields.plates.values()},{3})
        self.assertEqual(b.fields.mass_limit,3)
        self.assertEqual(b.scene.enemies[RUSH]["attributes"]["magicResistance"]["m_value"],50)
        flags=b.scene.enemies[SHIELD]["attributes"]
        self.assertTrue(all(flags[k]["m_value"] for k in ("stunImmune","frozenImmune","sleepImmune")))
        self.assertFalse(flags["fearedImmune"]["m_value"])

    def test_morpheus_s3_blocks_first_dog_and_manual_removal(self):
        b=battle()
        b.advance(590)
        a=b.operators[MORPHEUS]
        h=a.handler
        self.assertTrue(any(e["kind"]=="register_block" and e["target"]=="w0-f2-a0-n0" for e in b.events))
        self.assertEqual(b.attack_speed(a),75)
        self.assertTrue(h.kaltons.live)
        self.assertTrue(all(t["position"] not in b.forbidden and t["maximum"]==900*ONE for t in h.kaltons.live.values()))
        self.assertTrue(all(not b.operators[t].handler.uses_deployment_slot for t in h.kaltons.live))
        self.assertEqual(sum(e["kind"]=="deployment_extra_cost" for e in b.events),1)
        token=next(iter(h.kaltons.live))
        n=len(b.events)
        b.player(dict(kind="servant_withdraw",operator_id=MORPHEUS,servant=token))
        self.assertNotIn(token,b.operators)
        self.assertEqual(b.events[-1]["reason"],"manual")
        self.assertFalse(any(e["kind"] in ("kalton_crash","kalton_summon_roll") for e in b.events[n:]))
        b.player(dict(operator_id=MORPHEUS,kind="withdraw"))
        self.assertFalse(h.kaltons.live)

    def test_invisible_vehicle_and_mantra_window(self):
        b=battle([])
        b.advance(10)
        spawn=next(s for rows in b.spawns.values() for s in rows if s["enemy_key"]==RUSH)
        vehicle=b.enemy_type(b,spawn,100)
        observer=SimpleNamespace(row=4,col=9)
        pos=(4,8)
        vehicle.cursor.position=pos
        self.assertFalse(b.targetable(observer,vehicle))
        b.mantra=SimpleNamespace(active=True,wide={pos})
        self.assertTrue(b.targetable(observer,vehicle))
        b.mantra.active=False
        self.assertFalse(b.targetable(observer,vehicle))
