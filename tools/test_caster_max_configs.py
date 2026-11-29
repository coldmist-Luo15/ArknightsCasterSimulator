import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from caster_max_configs import build, highest_skill, module_options, OLD_WIKI, ROOT, RUN
from prts_skill_rows import SkillTables, rank_evidence


class RowTests(unittest.TestCase):
    sp = {'initSp': 4, 'spCost': 8}

    def row(self, desc):
        return [['', '技能甲'], ['7', '可充能1次', '4', '8', ''], ['Rank Ⅲ', desc, '4', '8', '']]

    def test_only_exact_skill_and_rank_are_used(self):
        table = self.row('下一次攻击强化；可充能3次')
        other = self.row('持续时间无限')
        other[0][1] = '技能乙'
        data = rank_evidence([table, other], '技能甲', 'Rank Ⅲ', self.sp)
        self.assertEqual(data['storable_uses_text_count'], 3)
        self.assertIsNone(data['infinite_duration_text'])
        for tables, rank in [([other], 'Rank Ⅲ'), ([table, table], 'Rank Ⅲ'), ([table], 'Rank Ⅱ')]:
            self.assertEqual(rank_evidence(tables, '技能甲', rank, self.sp)['status'], 'unresolved_rank_row')
        self.assertEqual(rank_evidence([table], '技能甲', '7', {'initSp': 4, 'spCost': 7})['status'], 'unresolved_row_parameters')

    def test_similar_wording_is_not_a_skill_effect(self):
        for desc in ['召唤物持续时间无限', '一道无限长的光束', '蓄力：强化攻击', '不可充能3次']:
            result = rank_evidence([self.row(desc)], '技能甲', 'Rank Ⅲ', self.sp)
            self.assertIsNone(result['storable_uses_text_count'])
            self.assertIsNone(result['infinite_duration_text'])
        desc = '第二次使用时强化 技能持续时间无限，第一次使用可随时停止'
        result = rank_evidence([self.row(desc)], '技能甲', 'Rank Ⅲ', self.sp)
        self.assertEqual(result['infinite_duration_text'], '持续时间无限')
        self.assertEqual(result['description'], desc)

    def test_hidden_tooltips_script_and_nested_table_do_not_count(self):
        parser = SkillTables()
        parser.feed('<table class="wikitable nomobile"><tr><td>技能甲</td></tr><tr><td>Rank Ⅲ</td><td>'
                    '<span style="display: none"><span>持续时间无限</span></span><table><tr><td>持续时间无限</td>'
                    '</tr></table><script>可充能5次</script>下次攻击<br>可充能2次</td><td>4</td><td>8</td><td></td></tr></table>')
        result = rank_evidence(parser.tables, '技能甲', 'Rank Ⅲ', self.sp)
        self.assertEqual(result['storable_uses_text_count'], 2)
        self.assertEqual(result['description'], '下次攻击 可充能2次')

    def test_shared_skill_row_count_does_not_grant_mastery(self):
        cond = {'phase': 'PHASE_0', 'level': 1}
        unit = {'phases': [{'maxLevel': 30}], 'allSkillLvlup': [{'unlockCond': cond}] * 6}
        binding = {'skillId': 's', 'unlockCond': cond, 'levelUpCostCond': []}
        level = {'name': 'n', 'skillType': 'AUTO', 'durationType': 'NONE', 'duration': -1, 'prefabId': 'p',
                 'description': '', 'blackboard': [], 'rangeId': None,
                 'spData': {'initSp': 4, 'spCost': 8, 'maxChargeTime': 1, 'spType': 'X', 'increment': 1}}
        skill = {'levels': [level] * 10}
        result = highest_skill(unit, binding, skill)
        self.assertEqual((result['ordinal'], result['mastery'], result['ref']), (7, 0, 'skill#/s/levels/6'))
        binding['levelUpCostCond'] = [{'unlockCond': {'phase': 'PHASE_2', 'level': 1}}]
        with self.assertRaises(ValueError):
            highest_skill(unit, binding, skill)

    def test_module_highest_is_explicit_number_not_array_order(self):
        unit = {'phases': [{'maxLevel': 30}]}
        cfg = {'uniEquipId': 'x', 'tmplId': None, 'charId': 'u', 'type': 'ADVANCED', 'uniEquipName': 'X',
               'isSpecialEquip': True, 'unlockEvolvePhase': 'PHASE_0', 'unlockLevel': 10, 'itemCost': {'1': [], '2': []}}
        tables = {'uniequip': {'equipDict': {'x': cfg}, 'charEquip': {'u': ['x']}},
                  'battle_equip': {'x': {'phases': [{'equipLevel': 2}, {'equipLevel': 1}]}}}
        item, = module_options(tables, 'u', unit, {'x': ['u']})
        self.assertEqual((item['equipLevel'], item['phase_ref'], item['scope']), (2, 'battle_equip#/x/phases/0', 'special_mode_unverified'))
        with self.assertRaises(ValueError):
            module_options(tables, 'u', unit, {'x': ['other']})
        tables['battle_equip']['x']['phases'].append({'equipLevel': 2})
        with self.assertRaises(ValueError):
            module_options(tables, 'u', unit, {'x': ['u']})


@unittest.skipUnless((RUN/'max-configs/options.json').exists(), 'local evidence not installed')
class SnapshotTests(unittest.TestCase):
    def test_rebuild_matches_published_report_and_all_wiki_rows(self):
        pages = [OLD_WIKI/'prts-logos', OLD_WIKI/'prts-eyja', *(p.parent for p in sorted((RUN/'prts').glob('*/manifest.json')))]
        report = build(ROOT/'runs/2026-11-17-phase1/gamedata-current', pages)
        # Local path prefixes can change when the project is moved. Keep every
        # source URL/hash, identity, skill row and source pointer in the comparison.
        def portable(mapping):
            return {k: v for k, v in mapping.items() if k not in ('snapshot', 'manifest_path', 'path', 'snapshot_directory')}
        self.assertEqual(json.loads(json.dumps(report), object_hook=portable),
                         json.loads((RUN/'max-configs/options.json').read_bytes(), object_hook=portable))
        s = report['summary']
        self.assertEqual(s['matched_wiki_rows'], s['skill_slots'])
        self.assertEqual((s['operators'], s['mastery3'], s['explicit_infinite_duration'], s['explicit_storable_uses']), (60, 132, 6, 14))
        ops = {op['name']: op for op in report['operators']}
        self.assertEqual((ops['杜林']['level'], ops['杜林']['skills']), (30, []))
        self.assertEqual((ops['史都华德']['level'], ops['史都华德']['skills'][0]['ordinal']), (55, 7))
        self.assertEqual(ops['逻各斯']['skills'][0]['wiki']['infinite_duration_text'], '持续时间无限')
        self.assertEqual(ops['艾雅法拉']['skills'][1]['wiki']['storable_uses_text_count'], 3)
        self.assertTrue(all(m['equipLevel'] == 3 for op in ops.values() for m in op['modules']))
        self.assertEqual({m['id'] for m in ops['阿米娅']['modules']}, {'uniequip_002_amiya'})
