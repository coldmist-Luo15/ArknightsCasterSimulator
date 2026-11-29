"""Record selected native field offsets and frame-delay evidence, not a simulation."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

from disassemble_battle import Elf, LIB_SHA256
from index_metadata import MetadataIndex, require
from native_code_view import read_code

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, default=ROOT/'runs/2026-11-17-H9-6-independent')
    args = parser.parse_args()
    run = args.run.resolve()
    elf = Elf((run/'apk-native/extracted/lib/arm64-v8a/libil2cpp.so').read_bytes())
    meta = MetadataIndex((run/'apk-native/extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat').read_bytes())
    require(elf.pointer(0xC40BB28) == len(meta.types) == elf.pointer(0xC40BB38) == 49681,
            'Unexpected metadata registration counts')
    table = elf.pointer(0xC40BB30)
    require(table == 0xC748760, 'Unexpected field-offset table')
    selections = {
        'WangStoneTriggerManager': {'_stoneBuildDelay': 0x40, '_tokenStoneExplodeDelay': 0x44, '_projectileStoneExplodeDelay': 0x48},
        'BattleController': {'s_fixedFrameCnt': 0x14, 's_fixedPlayTime': 0x18, 's_deltaPlayTimeFP': 0x48},
        'GlobalConsts': {'FIXED_DELTA_TIME_FP': 0x40, 'HALF_FIXED_DELTA_TIME_FP': 0x48}}
    result = []
    for name, expected in selections.items():
        types = [t for t in meta.types if t['name'] == name and t['namespace'] in ('Torappu', 'Torappu.Battle')]
        require(len(types) == 1, 'Ambiguous type')
        typ = types[0]
        pointer = elf.pointer(table+typ['id']*8)
        offset = elf.offset(pointer, typ['field_count']*4)
        require(offset is not None, 'Field-offset array is not file-backed')
        data = elf.data[offset:offset+typ['field_count']*4]
        offsets = struct.unpack('<'+'i'*typ['field_count'], data)
        fields = meta.fields[typ['field_start']:typ['field_start']+typ['field_count']]
        mapping = {f['name']: v for f, v in zip(fields, offsets)}
        require(all(mapping[k] == v for k, v in expected.items()), 'Field-offset/code mismatch')
        result.append({'type_id': typ['id'], 'type_name': typ['namespace']+'.'+name,
                       'array_address': hex(pointer), 'array_sha256': hashlib.sha256(data).hexdigest(),
                       'fields': [{'metadata_id': f['id'], 'name': f['name'], 'offset': v} for f, v in zip(fields, offsets)]})
    common = {'library_sha256': LIB_SHA256, 'metadata_sha256': meta.sha256,
              'tool_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'game_runtime_validated': False}
    field_report = dict(common, field_offset_table=hex(table), types=result,
                        limits=['Only these three arrays checked; no general protected-rodata decoder.',
                                'Static and instance field offsets have different bases; zero does not imply instance field zero.'])
    out = run/'native-time-v1'
    (out/'field-offsets.json').write_text(json.dumps(field_report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    config_path = run/'input/stone-env.json'
    config = next(v['tree'] for v in json.loads(config_path.read_text(encoding='utf-8')) if '_stoneBuildDelay' in v.get('tree', {}))
    manifest = json.loads((out/'manifest.json').read_text(encoding='utf-8'))
    evidence = []
    for method, start, end, note in [
        ('AddBuildStoneSequence', 0x279748C, 0x27974BC, 'Read frame counter, add _stoneBuildDelay as uint32, convert to FP and store deadline.'),
        ('OnTick', 0x2793A44, 0x2793A78, 'Skip build sequence when stored deadline is greater than current logical frame.'),
        ('_UpdateStoneTriggeredData', 0x2795CC8, 0x2795D08, 'Token deadline is current frame plus _tokenStoneExplodeDelay.'),
        ('_UpdateStoneTriggeredData', 0x2795E54, 0x2795E94, 'Projectile deadline is current frame plus _projectileStoneExplodeDelay.'),
        ('OnTick', 0x2793D24, 0x2793D64, 'Invoke explosion when stored deadline is no greater than current logical frame.')]:
        listing = next(v for v in manifest['listings'] if v['type_name'] == 'Torappu.Battle.WangStoneTriggerManager' and v['name'] == method)
        full, _ = read_code(elf, listing['address'], listing['bytes'])
        require(hashlib.sha256(full).hexdigest() == listing['code_sha256'], 'Listing code mismatch')
        require(listing['address'] <= start < end <= listing['address']+listing['bytes'], 'Evidence outside method listing')
        data, spans = read_code(elf, start, end-start)
        evidence.append({'method': method, 'listing': listing['file'], 'start': hex(start), 'end_exclusive': hex(end),
                         'code_sha256': hashlib.sha256(data).hexdigest(), 'source_spans': spans, 'static_interpretation': note})
    report = dict(common, basis='Static native instructions plus metadata field offsets and separately extracted serialized configuration',
                  delay_units='logical_frames', serialized_config_sha256=hashlib.sha256(config_path.read_bytes()).hexdigest(),
                  delays={k: config[k] for k in selections['WangStoneTriggerManager']}, evidence=evidence,
                  limits=['The complete stone state machine is not implemented or tested in game.',
                          'Serialized configuration and APK/hotfix version binding remains unverified.',
                          'The delay starts inside the respective scheduling method, not necessarily at the player click or animation start.'])
    (out/'stone-timing-evidence.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'selected_types': len(result), 'delay_units': report['delay_units'], 'delays': report['delays'], 'game_runtime_validated': False}))


if __name__ == '__main__':
    main()
