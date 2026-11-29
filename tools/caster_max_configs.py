"""Offline maximum-level options for the new caster search, not historical replay."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_caster_scope import owners_by_member
from audit_caster_skills import level_data, select
from inventory_casters import load_snapshot, ptr, text
from prts_skill_rows import rank_evidence, read_page

ROOT = Path(__file__).resolve().parents[1]
OLD_WIKI = ROOT / 'runs/2026-11-18-phase1c'
RUN = ROOT / 'runs/2026-11-18-phase1d'


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def reachable(unit, cond):
    for i, phase in enumerate(unit['phases']):
        if cond['phase'] == f'PHASE_{i}':
            return type(cond['level']) is int and 1 <= cond['level'] <= phase['maxLevel']
    return False


def highest_skill(unit, binding, skill):
    shared, mastery = unit['allSkillLvlup'], binding['levelUpCostCond']
    require(reachable(unit, binding['unlockCond']) and all(reachable(unit, x['unlockCond']) for x in [*shared, *mastery]),
            'Unresolved skill training path: ' + binding['skillId'])
    # Some operators share one skill table. Count this operator's training steps,
    # not the number of rows in the shared skill or the operator's rarity.
    level = 1 + len(shared) + len(mastery)
    require(level <= len(skill['levels']), 'Skill table shorter than training path: ' + binding['skillId'])
    rank = {0: str(level), 1: 'Rank Ⅰ', 2: 'Rank Ⅱ', 3: 'Rank Ⅲ'}.get(len(mastery))
    require(rank is not None, 'Unknown mastery labeling')
    row = skill['levels'][level - 1]
    ref = ptr('skill#', binding['skillId'], 'levels', level - 1)
    _, data = level_data(row, ref)
    return {**data, 'ordinal': level, 'mastery': len(mastery), 'wiki_rank_label': rank,
            'description': row['description'], 'blackboard': row['blackboard'], 'rangeId': row['rangeId']}


def module_options(tables, uid, unit, indexes):
    uni = tables['uniequip']
    form_modules = set(uni['charEquip'].get(uid, []))
    expected = {k for k, cfg in uni['equipDict'].items() if (cfg['tmplId'] or cfg['charId']) == uid}
    require(form_modules == expected, 'Caster module index/ownership mismatch: ' + uid)
    out = []
    for mid in sorted(form_modules):
        cfg = uni['equipDict'][mid]
        require(cfg['uniEquipId'] == mid and cfg['charId'] == uid and indexes[mid] == [uid],
                'Wrong or ambiguous owner of ' + mid)
        if cfg['type'] == 'INITIAL':
            # No equipped advanced module is a separate choice; do not assign a fake level to INITIAL.
            require(not tables['battle_equip'].get(mid, {}).get('phases'), 'Unreviewed INITIAL phases: ' + mid)
            continue
        require(cfg['type'] == 'ADVANCED' and type(cfg['isSpecialEquip']) is bool, 'Unknown module type: ' + mid)
        require(reachable(unit, {'phase': cfg['unlockEvolvePhase'], 'level': cfg['unlockLevel']}),
                'Unreachable module phase: ' + mid)
        phases = tables['battle_equip'][mid]['phases']
        levels = [p['equipLevel'] for p in phases]
        require(levels and all(type(x) is int and x > 0 for x in levels) and len(set(levels)) == len(levels)
                and set(range(1, max(levels) + 1)) == set(levels) == {int(k) for k in cfg['itemCost']},
                'Inconsistent module progression: ' + mid)
        highest = max(levels)
        i = levels.index(highest)
        out.append({'id': mid, 'name': cfg['uniEquipName'], 'equipLevel': highest,
                    'config_ref': ptr('uniequip#/equipDict', mid), 'phase_ref': ptr('battle_equip#', mid, 'phases', i),
                    'scope': 'special_mode_unverified' if cfg['isSpecialEquip'] else 'ordinary_config_candidate'})
    return out


def build(snapshot, pages):
    tables, provenance = load_snapshot(snapshot)
    ops, skills = select(tables)
    indexes = owners_by_member(tables['uniequip']['charEquip'])
    by_name = {}
    for folder in pages:
        manifest = json.loads((folder / 'manifest.json').read_bytes())
        if manifest['status'] == 'retrieved_not_simulated':
            title = manifest['page_title']
            require(title not in by_name, 'Duplicate PRTS page for ' + title)
            by_name[title] = folder
    operators = []
    for uid, unit in ops.items():
        name = unit['name']
        base = ptr('character#', uid)
        i = len(unit['phases']) - 1
        phase = unit['phases'][i]
        level = phase['maxLevel']
        keyframe, = [j for j, kf in enumerate(phase['attributesKeyFrames']) if kf['level'] == level]
        page, source = (read_page(by_name[name], name) if unit['skills'] and name in by_name else (None, None))
        if source:
            source['snapshot_directory'] = by_name[name].as_posix()
        bindings = []
        for slot, binding in enumerate(unit['skills'], 1):
            sid = binding['skillId']
            data = highest_skill(unit, binding, skills[sid])
            evidence = (rank_evidence(page, data['name'], data['wiki_rank_label'], data['spData'])
                        if page is not None else {'status': 'page_not_available'})
            bindings.append({'slot': slot, 'skillId': sid, 'binding_ref': ptr(base, 'skills', slot - 1),
                             **data, 'wiki': evidence})
        options = module_options(tables, uid, unit, indexes)
        operators.append({'id': uid, 'name': name, 'elite_phase': i, 'level': level,
                          'base_attribute_ref': ptr(base, 'phases', i, 'attributesKeyFrames', keyframe, 'data'),
                          'potential_policy': 'maximum', 'trust_policy': 'maximum',
                          'skills': bindings, 'no_module_option': True, 'modules': options, 'wiki_source': source})
    bound = [s for op in operators for s in op['skills']]
    matched = [s['wiki'] for s in bound if s['wiki']['status'] == 'matched']
    modules = [m for op in operators for m in op['modules']]
    return {'schema_version': 1, 'scope': 'maximum_only_config_candidates_not_historical_replay',
            'source': provenance, 'strict_battle_ready': False, 'activity_availability_verified': False,
            'summary': {'operators': len(operators), 'levels': dict(sorted(Counter(op['level'] for op in operators).items())),
                        'skill_slots': len(bound), 'mastery3': sum(s['mastery'] == 3 for s in bound),
                        'no_skill': sum(not op['skills'] for op in operators),
                        'module_options': len(modules), 'special_module_options': sum(m['scope'] == 'special_mode_unverified' for m in modules),
                        'matched_wiki_rows': len(matched), 'explicit_infinite_duration': sum(bool(w['infinite_duration_text']) for w in matched),
                        'explicit_storable_uses': sum(w['storable_uses_text_count'] is not None for w in matched)},
            'operators': operators}


def markdown(report):
    s = report['summary']
    lines = ['# 弹雨纯术师：满级配置候选', '', f"国服公开配置提交 `{report['source']['commit']}`。{s['operators']} 名干员只取最高精英阶段、最高等级；"
             '技能和模组仍分别可选，但不搜索较低等级。与历史录像配置分开。', '',
             f"{s['skill_slots']} 个技能槽中 {s['mastery3']} 个可专三；{s['no_skill']} 名无技能。{s['module_options']} 件进阶模组只留各自最高阶段，"
             f"其中 {s['special_module_options']} 件特限模组仅列为待核对（不当作合约可用）。不叠加互斥模组，允许不带模组。", '',
             f"PRTS 按干员页面、技能名、最高等级行、初始技力与消耗核对 {s['matched_wiki_rows']}/{s['skill_slots']} 行，"
             f"其中 {s['explicit_infinite_duration']} 行明示持续时间无限，{s['explicit_storable_uses']} 行明示可充能次数。"
             '无注记只代表该行未明示这两项；不把蓄力等同于可储存多次。', '',
             '| 干员 | 精英 / 等级 | 技能（从 S1 起，互为选择） | 最高级模组（可不带） |', '| --- | --- | --- | --- |']
    for op in report['operators']:
        skills = []
        for entry in op['skills']:
            proof = entry['wiki']
            labels = []
            if proof['status'] != 'matched':
                labels.append('PRTS 待核对')
            else:
                if proof['infinite_duration_text']:
                    labels.append('持续时间无限')
                if proof['storable_uses_text_count'] is not None:
                    labels.append(f"可充能{proof['storable_uses_text_count']}次")
            rank = f"专{entry['mastery']}" if entry['mastery'] else f"{entry['ordinal']}级"
            skills.append(f"{entry['name']}（{'，'.join([rank, *labels])}）")
        modules = [f"{m['name']} Lv.{m['equipLevel']}" + ('〔特限待核〕' if m['scope'] == 'special_mode_unverified' else '') for m in op['modules']]
        lines.append('| ' + ' | '.join(map(text, [op['name'], f"{op['elite_phase']} / {op['level']}", '；'.join(skills) or '无', '；'.join(modules) or '无进阶模组'])) + ' |')
    lines += ['', '同目录 `options.json` 含对应版本、原表位置、每个技能的最高行黑板、PRTS 页面修订号/响应 SHA-256/最高等级行文字。'
              '满潜满信赖是课题设置，本清单不冒充已合成最终面板或已核实正式活动开放条件。']
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot', type=Path, default=ROOT/'runs/2026-11-17-phase1/gamedata-current')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error('Output already exists')
    pages = [OLD_WIKI/'prts-logos', OLD_WIKI/'prts-eyja']
    pages.extend(p.parent for p in sorted((RUN/'prts').glob('*/manifest.json')))
    report = build(args.snapshot, pages)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.out.parent) as tmp:
        dest = Path(tmp)/'report'
        dest.mkdir()
        (dest/'options.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
        (dest/'options.md').write_text(markdown(report), encoding='utf8')
        dest.rename(args.out)
    print(json.dumps(report['summary'], ensure_ascii=False))


if __name__ == '__main__':
    main()
