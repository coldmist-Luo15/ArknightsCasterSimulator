import unittest

from arkengine.caster_stage import run_caster_stage
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables, load_opening_scene
from tools.caster_damage_benchmark import (
    ENEMY, HP, MORPHEUS, STAGE, TARGET, STATIONARY, configurations,
    measure, rank, replay, target_tables, window_damage,
)


class CasterDamageBenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.configs = list(configurations())
        cls.tables = target_tables("V079", 1000, 50)
        cls.new = target_tables("V080", 1000, 50)

    def cfg(self, uid, skill):
        return next(c for c in self.configs if c.operator.endswith(uid) and c.skill==skill)

    def test_fixture_isolated_and_roster_unique(self):
        self.assertEqual(len(self.configs), len(set(self.configs)))
        self.assertEqual(len({c.operator for c in self.configs}), 32)
        normal = load_opening_scene(tables=PinnedTables(),stage_id=STAGE)
        bench = load_opening_scene(tables=self.tables,stage_id=STAGE)
        self.assertNotEqual(normal.enemies[ENEMY]["attributes"]["maxHp"]["m_value"], HP)
        self.assertEqual(bench.enemies[ENEMY]["attributes"]["maxHp"]["m_value"], HP)
        self.assertEqual(len(bench.level["routes"]), 1)

    def test_target_hp_at_inclusive_cutoffs_and_duplicate_events(self):
        def hp(loss):
            return (HP-loss)*ONE
        events = [
            dict(frame=9,target=TARGET,hp_after_q32=hp(8)),
            dict(frame=10,target=TARGET,hp_after_q32=hp(20)),
            dict(frame=309,hits={TARGET:dict(hp_after_q32=hp(25))}),
            dict(frame=310,target=TARGET,hp_after_q32=hp(30)),
            dict(frame=310,target=TARGET,hp_after_q32=hp(30)),
            dict(frame=400,target="summon",hp_after_q32=0),
            dict(frame=909,target=TARGET,hp_after_q32=hp(35)),
        ]
        report=dict(through_frame=909,events=events,remaining_hp_q32={TARGET:hp(35)})
        self.assertEqual(window_damage(report,10,30,909),(17,27,27))
        with self.assertRaisesRegex(ValueError,"差额"):
            window_damage(dict(report,remaining_hp_q32={TARGET:hp(36)}),10,30,909)

    def test_independent_morpheus_prefixes_match_window_damage(self):
        cfg = self.cfg(MORPHEUS,3)
        request,start,seconds,full = replay(self.new,cfg,17)
        hp = []
        for horizon in (start-1,start+299,start+899):
            self.new.begin_scene()
            prefix=dict(request,end_frame=horizon,actions=[a for a in request["actions"] if a["frame"]<=horizon])
            report=run_caster_stage(self.new,prefix)
            hp.append(report["remaining_hp_q32"][TARGET])
        d10,d30,_=window_damage(full,start,seconds,request["end_frame"])
        self.assertEqual(((hp[0]-hp[1])/ONE,(hp[0]-hp[2])/ONE),(d10,d30))
        self.assertTrue(any(e["kind"]=="kalton_crash_tick" for e in full["events"]))

    def test_repaired_stage_skills_commit_and_apply_hits(self):
        for uid,slot,kind in (("logos",3,"skill_commit"),("qanik",2,"cast_commit"),
                              ("gdglow",2,"drone_hit"),("nymph",1,"s1_hit"),
                              ("mostma",1,"skill_hit"),("veen",1,"warfare_dot")):
            with self.subTest(operator=uid):
                req,start,seconds,result=replay(self.tables,self.cfg(uid,slot),7)
                self.assertTrue(any(e["kind"]==kind for e in result["events"]))
                a,b,_=window_damage(result,start,seconds,req["end_frame"])
                self.assertGreater(a,0)
                self.assertGreaterEqual(b,a)

    def test_target_armor_and_resistance_reach_the_receiver(self):
        cfg=self.cfg("cerber",2)
        def damage(tables):
            req,start,seconds,r=replay(tables,cfg)
            return window_damage(r,start,seconds,req["end_frame"])[1]
        baseline=damage(self.tables)
        self.assertLess(damage(target_tables("V079",0,50)),baseline)
        self.assertGreater(damage(target_tables("V079",1000,0)),baseline)

    def test_auto_and_direct_buffs_keep_their_timing(self):
        req,_,_,_=replay(self.tables,self.cfg("veen",1))
        extended=run_caster_stage(self.tables,dict(req,end_frame=3200))
        casts=[e["frame"] for e in extended["events"] if e["kind"]=="cast_commit"]
        self.assertGreaterEqual(len(casts),3)
        _,_,_,report=replay(self.tables,self.cfg("mostma",1))
        impacts=[e for e in report["events"] if e["kind"] in ("ordinary_hit","skill_hit")]
        self.assertLessEqual(max(b["frame"]-a["frame"] for a,b in zip(impacts,impacts[1:])),90)
        self.assertAlmostEqual(next(e["damage_q32"] for e in impacts if e["kind"]=="skill_hit")/
                               next(e["damage_q32"] for e in impacts if e["kind"]=="ordinary_hit"),2)

    def test_stationary_rows_and_deadline_ranking(self):
        for cfg in self.configs:
            if (cfg.operator,cfg.skill) in STATIONARY:
                row=measure((cfg,1000,50,[1]))
                self.assertIn(row["method"],("local","estimate"))
                self.assertGreater(row["damage30"]["mean"],0)
                self.assertTrue(row["note"])
        rows=[dict(operator=k,damage10=dict(mean=a),damage30=dict(mean=b),skill=s)
              for k,a,b,s in (("a",2,10,1),("a",9,4,2),("b",5,6,1))]
        self.assertEqual([r["skill"] for r in rank(rows,10)],[2,1])
        self.assertEqual([r["skill"] for r in rank(rows,30)],[1,1])


if __name__ == "__main__":
    unittest.main()
