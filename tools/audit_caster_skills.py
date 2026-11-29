"""Group CASTER skill configurations for lifecycle tests; never infer execution frames.

Run offline with python -I. An optional older snapshot is a separate baseline,
not a source of fallback values for the current one.
"""
import argparse
from collections import defaultdict
from itertools import groupby
import json
import math
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
from inventory_casters import classify, code, load_snapshot, ptr, text


PROFILE_FIELDS = ('skillType', 'spType', 'durationType', 'duration_sign', 'increment', 'maxChargeTime')


def select(tables):
    operators, skills = {}, {}
    for uid, unit in sorted(tables['character'].items()):
        if unit['profession'] != 'CASTER' or not uid.startswith('char_'):
            continue
        if type(unit.get('isNotObtainable')) is not bool:
            raise ValueError(f'Unknown obtainability: {uid}')
        if classify(uid, unit) != 'operator_config':
            continue
        if not isinstance(unit['skills'], list):
            raise ValueError(f'Expected skills array: {uid}')
        operators[uid] = unit
        for i, binding in enumerate(unit['skills']):
            sid = binding['skillId']
            skill = tables['skill'].get(sid)
            if (not isinstance(sid, str) or not isinstance(skill, dict) or skill.get('skillId') != sid
                    or not isinstance(skill.get('levels'), list) or not skill['levels']):
                raise ValueError(f'Unresolved skill at {ptr("character#", uid, "skills", i)}: {sid}')
            skills[sid] = skill
    if not operators:
        raise ValueError('Empty candidate caster scope')
    return operators, skills


def level_data(level, ref):
    sp = level['spData']
    for value in (level['duration'], sp['spCost'], sp['initSp'], sp['increment'], sp['maxChargeTime']):
        if type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError(f'Invalid numeric parameter: {ref}')
    labels = (level['skillType'], sp['spType'], level['durationType'])
    if not all(isinstance(x, str) and x for x in labels):
        raise ValueError(f'Missing classification label: {ref}')
    d = level['duration']
    profile = (*labels, 'negative' if d < 0 else 'positive' if d > 0 else 'zero', sp['increment'], sp['maxChargeTime'])
    # Keep the raw duration (including sentinels), cost and initial SP. Profiles
    # are an index into observations to collect, never an equivalence of skills.
    return profile, {**{key: level[key] for key in ('name', 'skillType', 'durationType', 'duration', 'spData', 'prefabId')},
                     'ref': ref}


def inventory(operators, skills):
    levels, segments = {}, {}
    for sid, skill in sorted(skills.items()):
        profiles, levels[sid] = [], []
        for i, row in enumerate(skill['levels']):
            profile, data = level_data(row, ptr('skill#', sid, 'levels', i))
            profiles.append(profile)
            levels[sid].append(data)
        start = 1
        segments[sid] = []
        for profile, group in groupby(profiles):
            end = start + sum(1 for _ in group) - 1
            segments[sid].append((profile, start, end))
            start = end + 1

    rows, members = [], defaultdict(list)
    binding_count = bound_levels = profile_changes = 0
    for uid, unit in operators.items():
        bindings = []
        for i, binding in enumerate(unit['skills']):
            sid = binding['skillId']
            bindings.append({'slot': i + 1, 'skillId': sid, 'ref': ptr('character#', uid, 'skills', i),
                             **{k: binding[k] for k in ('overridePrefabKey', 'overrideTokenKey', 'unlockCond')}})
            for profile, start, end in segments[sid]:
                members[profile].append({'operator': uid, 'slot': i + 1, 'skillId': sid,
                                         'first_ordinal': start, 'last_ordinal': end})
            binding_count += 1
            bound_levels += len(levels[sid])
            profile_changes += len(segments[sid]) > 1
        rows.append({'id': uid, 'name': unit['name'], 'skills_ref': ptr('character#', uid, 'skills'), 'bindings': bindings})
    return {'schema_version': 1, 'strict_battle_ready': False,
            'summary': {'candidate_operators': len(rows), 'empty_skill_arrays': sum(not r['bindings'] for r in rows),
                        'bindings': binding_count, 'bound_level_rows': bound_levels,
                        'distinct_skill_ids': len(levels), 'distinct_skill_level_rows': sum(map(len, levels.values())),
                        'configuration_profiles': len(members), 'bindings_with_profile_changes': profile_changes},
            'operators': rows, 'levels_by_skill_id': levels,
            'profiles': [{'fields': dict(zip(PROFILE_FIELDS, profile)), 'members': group}
                         for profile, group in sorted(members.items())]}


def changed_refs(old, new, ref):
    """Point to changed values (or the added/removed subtree); distinguish absent from null."""
    if type(old) is not type(new):
        yield ref
    elif isinstance(old, dict):
        for key in sorted(old.keys() | new.keys()):
            child = ptr(ref, key)
            if key not in old or key not in new:
                yield child
            else:
                yield from changed_refs(old[key], new[key], child)
    elif isinstance(old, list):
        for i in range(max(len(old), len(new))):
            child = ptr(ref, i)
            if i >= min(len(old), len(new)):
                yield child
            else:
                yield from changed_refs(old[i], new[i], child)
    elif old != new:
        yield ref


def compare_records(old, new, base, suffix=()):
    changed, identical = {}, 0
    for key in sorted(old.keys() & new.keys()):
        diffs = list(changed_refs(old[key], new[key], ptr(base, key, *suffix)))
        if diffs:
            changed[key] = diffs
        else:
            identical += 1
    return {'only_current': sorted(new.keys() - old.keys()), 'only_baseline': sorted(old.keys() - new.keys()),
            'identical_common': identical, 'changed_common': changed}


def build(current, baseline=None):
    tables, provenance = load_snapshot(current)
    ops, skills = select(tables)
    report = inventory(ops, skills)
    report['current_source'] = provenance
    if baseline is not None:
        older, source = load_snapshot(baseline)
        for k in ('server', 'repo'):
            if source[k] != provenance[k]:
                raise ValueError(f'Cannot compare snapshots from different {k}')
        old_ops, old_skills = select(older)
        report['comparison'] = {'baseline_source': source,
                                'operator_skills_arrays': compare_records({k: v['skills'] for k, v in old_ops.items()},
                                                                        {k: v['skills'] for k, v in ops.items()},
                                                                        'character#', ('skills',)),
                                'bound_skill_records': compare_records(old_skills, skills, 'skill#')}
    return report


def markdown(report):
    s = report['summary']
    names = {op['id']: op['name'] for op in report['operators']}
    lines = ['# 术师技能启动、技力与持续参数盘点', '', f"配置提交：{code(report['current_source']['commit'])}。",
             f"{s['candidate_operators']} 名候选，{s['bindings']} 个技能槽、{s['bound_level_rows']} 条按槽计的等级行。"
             f"去重后为 {s['distinct_skill_ids']} 个技能 ID、{s['distinct_skill_level_rows']} 行。",
             '空技能数组（保留干员）：' + ('、'.join(text(r['name']) for r in report['operators'] if not r['bindings']) or '无') + '。', '',
             '## 测试分组（配置形状，不代表行为等价）', '',
             f"{s['configuration_profiles']} 组；{s['bindings_with_profile_changes']} 个技能槽的分组随等级变化。"
             '组内槽数去重，跨组不能相加当作总槽数。序号从 1 开始，指原表行而非已确认可用专精。', '',
             '| skillType | spType | durationType | duration 符号 | increment | maxChargeTime | 槽数 | 示例（表内等级序号） |',
             '| --- | --- | --- | --- | --- | --- | ---: | --- |']
    for group in report['profiles']:
        members = group['members']
        slots = len({(m['operator'], m['slot']) for m in members})
        examples = '、'.join(f"{names[m['operator']]} S{m['slot']} ({m['first_ordinal']}–{m['last_ordinal']})" for m in members[:3])
        lines.append('| ' + ' | '.join([*(code(group['fields'][f]) for f in PROFILE_FIELDS), str(slots), text(examples)]) + ' |')
    if 'comparison' in report:
        diff = report['comparison']
        lines.extend(['', '## 与历史配置的结构化比较', '', f"对照提交：{code(diff['baseline_source']['commit'])}。只比较各自术师候选引用的配置。", ''])
        for label, key in [('各干员的完整 skills 数组', 'operator_skills_arrays'), ('所绑定的完整技能记录（含说明与黑板）', 'bound_skill_records')]:
            rows = diff[key]
            lines.append(f"- {label}：共有且相同 {rows['identical_common']} 条；共有但不同 {len(rows['changed_common'])} 条；仅当前有 {len(rows['only_current'])} 条；仅对照有 {len(rows['only_baseline'])} 条。")
            for k, paths in rows['changed_common'].items():
                lines.append(f'  - {code(k)}：{len(paths)} 处，首处 {code(paths[0])}；其余位置见 JSON。')
    lines += ['', '逐等级原始参数、技能绑定覆盖键、各组的完整成员和版本来源见同目录 `skills.json`。', '',
              '本清单没有计算技能可用帧。持续值非正、技力类型、次数上限均不能单独决定触发、扣费、锁技力或结束规则；'
              '即使两份技能表记录相同，也未比较角色的其他属性、能力脚本、模组、预制体或热更新。']
    return '\n'.join(lines) + '\n'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--snapshot', type=Path, required=True)
    p.add_argument('--baseline', type=Path)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    if args.out.exists():
        p.error('Output already exists')
    report = build(args.snapshot, args.baseline)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.out.parent) as tmp:
        stage = Path(tmp) / 'report'
        stage.mkdir()
        (stage / 'skills.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        (stage / 'skills.md').write_text(markdown(report), encoding='utf-8')
        stage.rename(args.out)
    print(json.dumps(report['summary'], ensure_ascii=False))


if __name__ == '__main__':
    main()
