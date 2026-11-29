import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from arkengine.opening_replay import run_opening
from arkengine.opening_scene import PinnedTables
from tools.v079_instructions import check_sites
from tools.verify_mystic_rounding import DIGEST, LIB


class MarcilOpeningAuto(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables=PinnedTables()
        cls.sample=Path(__file__).resolve().parents[1]/"examples/CE-5-mostima-marcil-mana.json"

    def request(self, *, deploy=1, aura=151, end=365):
        request=json.loads(self.sample.read_bytes())
        request["squad"][0]["skill"]=2
        request["actions"][0]["frame"]=deploy
        request["actions"][1]["frame"]=aura
        request.update(end_frame=end,sp_sample_frames=[])
        return request

    def replay(self, request):
        result=run_opening(request,tables=self.tables)
        return result["skill_points_by_operator"]["char_4141_marcil"],result["events"]

    def test_ready_at_deployment_recovers_during_auto_chant(self):
        row,_=self.replay(self.request())
        self.assertEqual(row["first_ready_frame"],1)
        chant=row["auto_chant"]
        self.assertEqual((chant["born_exit_frame"],chant["trigger_frame"],chant["mana_at_trigger"]),(32,32,35))
        self.assertEqual((chant["cast_frame"],chant["mana_at_commit"]),(361,37))
        self.assertEqual([e["frame"] for e in row["credits"]],[226,301])
        self.assertEqual((row["through_frame"],row["final"]["sp"]),(362,2))
        self.assertTrue(row["final"]["recovery_stopped"])
        short,_=self.replay(self.request(end=300))
        self.assertNotIn("cast_frame",short["auto_chant"])
        self.assertEqual(short["final"]["sp"],36)

    def test_payment_before_same_frame_credit_and_full_card(self):
        row,events=self.replay(self.request(aura=287))
        self.assertEqual([(e["kind"],e["phase"]) for e in events if e["frame"]==362 and e.get("operator_id")=="char_4141_marcil"],
                         [("marcil_mana_payment","OBJECTS"),("natural_sp","OBJECTS")])
        self.assertEqual(row["auto_chant"]["mana_payment"]["remaining"],0)
        self.assertEqual(row["final"]["sp"],1)
        full,_=self.replay(self.request(deploy=1501,aura=1,end=1875))
        self.assertEqual(full["period_changes"][0]["frame"],1501)
        self.assertEqual(full["initial_sp"],80)
        self.assertEqual(full["auto_chant"]["mana_at_commit"],80)
        self.assertEqual(full["credits"],[])
        self.assertEqual(full["final"]["sp"],45)

    def test_underfunded_auto_triggers_on_later_credit(self):
        # A previously withdrawn M3 card can re-enter below 35. Supply that one observed
        # entry snapshot; deployment, BORN exit, aura change, real credits and trigger use the stage.
        with patch("arkengine.marcil_mana.first_deployment_mana",return_value=34):
            row,_=self.replay(self.request(end=557))
        self.assertEqual((row["initial_sp"],row["first_ready_frame"]),(34,226))
        self.assertEqual((row["auto_chant"]["born_exit_frame"],row["auto_chant"]["trigger_frame"]),(32,226))
        self.assertEqual((row["auto_chant"]["cast_frame"],row["auto_chant"]["mana_at_commit"]),(555,39))
        self.assertEqual((row["through_frame"],row["final"]["sp"]),(556,4))

    def test_native_late_enable_before_sp_tick_and_skill_sync(self):
        image=LIB.read_bytes()
        self.assertEqual(hashlib.sha256(image).hexdigest(),DIGEST)
        check_sites(image,{"late_enable_once":{
            0x26e00f0:"bl #0x26d98f4",0x26e00fc:"bl #0x26d9580",0x26e0104:"ldrb w8, [x19, #0x1fe]",
            0x26e0110:"mov w1, #0x20",0x26e011c:"strb wzr, [x19, #0x1fe]",0x26e0120:"bl #0x26df51c",
            0x26f3f4c:"bl #0x26e0074"},"owner_order":{
            0x2aeaf90:"bl #0x2b52eac",0x2b52f34:"bl #0x275ce70",0x275cf54:"bl #0x26f3b70",
            0x275cfac:"bl #0x275d094",0x2aeb208:"b #0x29d7cf4"}},{0x2ae8000:0x50000})
