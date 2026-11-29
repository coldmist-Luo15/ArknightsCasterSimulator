import unittest

from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.caster_opening import deploy_to_first_cast
from arkengine.caster_prefabs import caster_prefab_evidence
from arkengine.opening_scene import PinnedTables


class CasterOpeningTests(unittest.TestCase):
    def test_ready_frame_and_scheduled_manual_input_are_distinct(self):
        tables = PinnedTables()
        card = resolve_caster_loadout(tables,"妮芙",1,"X")
        assets = caster_prefab_evidence(tables,card["operator_id"],1,module_id=card["module"])
        def opening(horizon):
            return deploy_to_first_cast(tables,card,assets,deploy_frame=50,end_frame=horizon,direction="RIGHT",
                                        next_manual_input=lambda earliest,born_exit: earliest+(born_exit-earliest)%3)
        early,ready,submitted = (opening(f) for f in (349,350,351))
        self.assertEqual((early.first_ready_frame,early.through_frame,early.cast),(None,349,None))
        self.assertEqual((ready.first_ready_frame,ready.through_frame,ready.cast),(350,350,None))
        self.assertEqual((submitted.first_ready_frame,submitted.through_frame),(350,351))
        delivery = submitted.cast["events"][0]
        self.assertEqual((delivery["kind"],delivery["frame"],delivery["phase"]),("trigger_delivery",351,"input"))

    def test_automatic_targeted_skill_uses_its_auto_tick(self):
        tables = PinnedTables()
        card = resolve_caster_loadout(tables,"烛煌",1,"Y")
        assets = caster_prefab_evidence(tables,card["operator_id"],1,module_id=card["module"])
        opening = deploy_to_first_cast(tables,card,assets,deploy_frame=20,direction="RIGHT")
        self.assertEqual((opening.first_ready_frame,opening.through_frame),(260,260))
        self.assertEqual(opening.cast["events"][0]["phase"],"before_coroutines")
        self.assertEqual((opening.cast["trigger"],opening.cast["spell_frame"]),("AUTO",275))


if __name__=="__main__":
    unittest.main()
