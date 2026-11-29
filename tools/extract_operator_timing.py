"""Bind selected token/transition configuration and animation evidence to hashes."""
import hashlib
import json
from pathlib import Path

from index_metadata import MetadataIndex

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT/'runs/2026-11-17-H9-6-independent'


def objects(path):
    return {x['path_id']: x for x in map(json.loads, path.read_text('utf-8').splitlines())}


def small_enum(metadata, type_id):
    typ = metadata.types[type_id]
    result = {}
    fields = metadata.fields[typ['field_start']:typ['field_start']+typ['field_count']]
    for field in fields:
        if field['name'] == 'value__':
            continue
        default = metadata.defaults[field['id']]
        # This snapshot stores these enum constants as one-byte compressed,
        # zig-zag encoded signed integers, not four-byte little-endian values.
        byte = metadata.data[default['offset']]
        if byte >= 128 or byte & 1:
            raise ValueError('Enum value outside this extractor\'s nonnegative single-byte scope')
        result[field['name']] = {'value': byte >> 1, 'metadata_offset': default['offset'], 'byte': byte}
    return result


def main():
    paths = [RUN/'input/stone.json', RUN/'request.json', RUN/'input/relevant_buffs.json',
             RUN/'unity-tokens/004-btl_pfb_tokens_4.ab.jsonl',
             RUN/'unity-operators/001-char_4217_makoto.ab.jsonl',
             RUN/'unity-official-operators/003-char_4217_makoto.ab.jsonl',
             RUN/'spine-runtime/token-stone-events.json',
             RUN/'spine-runtime/makoto-9132775026648258679.events.json',
             RUN/'official-operator-assets/manifest.json']
    stone, request, buffs = [json.loads(p.read_text('utf-8')) for p in paths[:3]]
    tokens, old_makoto, makoto = [objects(p) for p in paths[3:6]]
    metadata = MetadataIndex((RUN/'apk-native/extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat').read_bytes())
    flags = small_enum(metadata, 38171)
    events = small_enum(metadata, 9897)
    assert flags['INVINCIBLE']['value'] == 5 and events['ON_CAST_START']['value'] == 2
    names = {v['value']: k for k, v in flags.items()}
    token = tokens[-9065475664010583528]['tree']
    assert token['_cardPolicy'] == 0 and token['_isInfinity'] == 0
    base = stone['phases'][2]['attributesKeyFrames'][-1]['data']
    module = {x['key']: x['value'] for x in request['roster']['wang']['module_data']
              ['tokenAttributeBlackboard']['token_10064_wang_stone1']}
    transitions = []
    for alias, sequence, begin, end, ext in [
            ('normal_to_s3_1', -5036944756814066139, 5855105512771014181, -8683484900279857627, 7342522337367739941),
            ('s3_1_to_s3_2', -7050887514664219099, -7833372326858338779, -308551428170920411, -5264945501409128923)]:
        seq = makoto[sequence]['tree']
        ids = [x['m_PathID'] for x in seq['_abilities']]
        assert ids[0] == begin and ids[-1] == end
        selected_ids = [sequence, *ids, ext]
        assert all(makoto[k]['tree'] == old_makoto[k]['tree'] for k in selected_ids)
        begin_buff = next(b for b in makoto[begin]['tree']['_buffs'] if b['buffKey']=='makoto_switchbegin')
        extension = makoto[ext]['tree']
        assert extension['_runActionOnEvent'] == 2
        delayed = next(b for b in extension['_buffs'] if b['buffKey']=='makoto_delayed_switchend')
        clear = next(a for a in buffs['makoto_switchend']['eventToActions']['ON_BUFF_START']
                     if a['$type'].split('+')[-1].split(',')[0]=='ClearAllBuffs')
        assert 'makoto_switchbegin' not in clear['_retainedBuffsWhenClear']
        transitions.append({'name': alias, 'ability_order': ids,
                            'begin_flags': [names[v] for v in begin_buff['attributes']['abnormalFlags']],
                            'end_ability_animation': makoto[end]['tree']['_animKey'],
                            'delayed_buff_start_event': 'ON_CAST_START',
                            'delayed_buff_seconds': delayed['lifeTime'],
                            'delayed_buff_blackboard': delayed['blackboard'],
                            'on_delay_finish': 'makoto_switchend -> ClearAllBuffs removes makoto_switchbegin',
                            'selected_prefab_nodes_equal_in_old_and_current_resource': True,
                            'nodes': {str(k): makoto[k] for k in selected_ids}})
    result = {
        'scope': 'configuration and animation evidence, not a complete executable transition model',
        'logic_fps': 30, 'game_runtime_validated': False,
        'sources': [{'path': str(p.relative_to(ROOT)), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in paths],
        'token_card': {'token_id': 'token_10064_wang_stone1', 'base_cooldown_seconds': base['respawnTime'],
                       'cooldown_frames': base['respawnTime']*30, 'base_cost': base['cost'],
                       'module_cost_addition': module['cost'], 'cost_after_selected_module': base['cost']+module['cost'],
                       'card_policy': 'DEFAULT', 'prefab': token,
                       'resolved_stock_and_deploy_limits': None,
                       'limits_gap': 'Need talent/potential/card-attribute pipeline; component tests supply explicit limits.'},
        'token_animation': json.loads(paths[6].read_text('utf-8')),
        'makoto_animations': json.loads(paths[7].read_text('utf-8')),
        'enum_bindings': {'AbnormalFlag': flags, 'Ability.Event': events},
        'makoto_transitions': transitions,
        'related_action_templates': {k: v for k, v in buffs.items() if k in {
            'makoto_s3_trigger', 'makoto_switchbegin', 'makoto_assign_standing_time',
            'makoto_delayed_switchend', 'makoto_switchend', 'makoto_switchend2normal', 'makoto_standin', 'makoto_tr'}},
        'unresolved': [
            'Native animation start/update/finish and coroutine resume frame boundaries are not integrated.',
            'INVINCIBLE and UNDEADABLE must go through damage/HP/status logic; no finished damage engine exists.',
            'Normal return and All-Out Attack return need their complete transition paths.',
            'Stone Born, linked activation, enemy trigger and queued explosion remain distinct events.',
            'Current resource client 2.7.91 and older APK native code are not globally version-bound.'
        ]}
    out = RUN/'operator-timing-evidence.json'
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), 'utf-8')
    print(json.dumps({'output': str(out), 'cooldown_frames': result['token_card']['cooldown_frames'],
                      'cost': result['token_card']['cost_after_selected_module'],
                      'transitions': [{k: t[k] for k in ('name','begin_flags','delayed_buff_start_event','delayed_buff_seconds')}
                                      for t in transitions]}, ensure_ascii=False))


if __name__ == '__main__':
    main()
