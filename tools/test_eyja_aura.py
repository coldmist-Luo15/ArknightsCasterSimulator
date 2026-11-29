import json
import unittest
from pathlib import Path

from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.enemy_elements import run_enemy_elements
from arkengine.eyja_aura import EYJA, FlameBreath
from arkengine.fixed import ONE, mul
from arkengine.opening_replay import run_opening
from arkengine.opening_scene import PinnedTables
from arkengine.volley_damage import _raw_f32


class EyjaAuraTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()

    def test_native_selector_and_progression(self):
        for branch, level, ratio, deck in [(None,None,.16,False),("X",1,.16,False),
                ("X",2,.20,True),("X",3,.24,True),("Y",1,.16,False),("Y",2,.16,False),("Y",3,.16,False)]:
            with self.subTest(branch=branch, level=level):
                card = resolve_caster_loadout(self.tables,EYJA,2,branch,module_level=level)
                flame = FlameBreath.from_card(self.tables,card)
                self.assertEqual((flame.deck,flame.ratio),(deck,_raw_f32(ratio)))
                self.assertEqual(flame.bonus("MEDIC",owner_on_field=True),0)
                self.assertEqual(flame.bonus("CASTER",owner_on_field=False),_raw_f32(ratio) if deck else 0)
        base = resolve_caster_loadout(self.tables,EYJA,2,None)
        self.assertEqual(FlameBreath.from_card(self.tables,dict(base,elite=0)).ratio,0)
        self.assertEqual(FlameBreath.from_card(self.tables,dict(base,potential=1)).ratio,_raw_f32(.14))

    def test_two_receivers_deal_damage_in_real_stage_with_eyja_in_deck(self):
        path = Path(__file__).resolve().parents[1]/"runs/2026-11-19-first-volley-damage/cross-stage-request.json"
        for uid, base, impact in [("char_501_durin",370,309),("char_009_12fce",506,410)]:
            with self.subTest(uid=uid):
                hp = []
                for branch, ratio in [("Y",0),("X",_raw_f32(.24))]:
                    request = json.loads(path.read_bytes())
                    actor = dict(operator_id=uid,elite=0,level=30,potential=6,skill=None,module=None,module_level=None)
                    request.update(squad=[actor,dict(operator=EYJA,skill=2,module=branch)],end_frame=660)
                    request["actions"][0]["operator_id"] = uid
                    report = run_opening(request,tables=self.tables)
                    self.assertEqual([e["operator_id"] for e in report["events"] if e["kind"] == "deployed"],[uid])
                    damage = report["volley_damage"]
                    self.assertEqual(damage["attack_q32"],mul(base*ONE,ONE+ratio))
                    frames = damage["scenarios"][0]["resistance_cases"][0]["frames"]
                    self.assertEqual(frames[0]["frame"],impact)
                    hp.append(frames[0]["hp_upper_after_q32"])
                self.assertLess(hp[1],hp[0])

    def test_ordered_attach_detach_self_and_multiple_caster_hits(self):
        for module, persists, ratio in [("Y",False,.16),("X",True,.24)]:
            card = resolve_caster_loadout(self.tables,EYJA,2,module)
            other = resolve_caster_loadout(self.tables,"刻俄柏",1,"X")
            def hit(name, addon=0):
                return dict(frame=2,phase="before_receiver",source=name,kind="ordinary_arts_hit",
                            source_atk_scale_q32=2*ONE,other_atk_ratio_q32=addon)
            def transition(kind):
                return dict(frame=2,phase="before_receiver",source=EYJA,kind=kind)
            extra = _raw_f32(.5)
            scene = dict(frame=2,end_frame=2,source_loadouts={"ceobe":dict(operator="刻俄柏",skill=1,module="X")},
                         enemy=dict(enemy_level="NORMAL",hp_q32=50000*ONE,base_arts_resistance_q32=0),
                         hits=[hit("ceobe",extra),transition("eyja_aura_attach"),hit("ceobe",extra),hit(EYJA),
                               transition("eyja_aura_detach"),hit("ceobe",extra)])
            out = run_enemy_elements(self.tables,card,scene)
            shots = [e for e in out["events"] if e["kind"] == "ordinary_hit"]
            ceobe = _raw_f32(other["panel_attributes"]["atk"])
            eyja = _raw_f32(card["panel_attributes"]["atk"])
            boost = _raw_f32(ratio)
            base = mul(ceobe,ONE+extra)*2
            high = mul(ceobe,ONE+extra+boost)*2
            self.assertEqual([e["attack_q32"] for e in shots],
                             [high if persists else base,high,mul(eyja,ONE+boost)*2,high if persists else base])
            self.assertTrue(all(e["damage_q32"] > 0 for e in shots))
