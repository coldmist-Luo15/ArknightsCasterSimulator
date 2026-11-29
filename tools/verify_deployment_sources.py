"""Re-read the two sampled operators' official assets and the old APK constant offline.

No Spine/JavaScript runtime, account, network, or game process. Prints evidence,
not a simulation. Run with python -I; the two builds are deliberately separate.
"""
import hashlib
import json
from pathlib import Path
import struct
import sys

import UnityPy
from UnityPy.enums import CompressionFlags
from UnityPy.helpers import CompressionHelper

sys.path.insert(0, str(Path(__file__).resolve().parent))
from index_metadata import MetadataIndex
from vendor.lz4ak import decompress_lz4ak

ROOT = Path(__file__).resolve().parents[1]
OLDER = ROOT / 'runs/2026-11-17-H9-6-independent'
RUN = ROOT / 'runs/2026-11-18-phase1c'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify():
    catalog_dir = OLDER / 'official-assets'
    version_raw, catalog_raw = [(catalog_dir / name).read_bytes() for name in ('version.json', 'hot_update_list.json')]
    version, catalog = map(json.loads, (version_raw, catalog_raw))
    base = 'https://ak.hycdn.cn/assetbundle/official/Android/assets/' + version['resVersion'] + '/'
    sources = {s['url']: s['sha256'] for s in json.loads((catalog_dir / 'sources.json').read_bytes())}
    require(sha(version_raw) == sources['https://ak-conf.hypergryph.com/config/prod/official/Android/version']
            and sha(catalog_raw) == sources[base + 'hot_update_list.json']
            and catalog['versionId'] == version['resVersion'], 'Official catalog/version mismatch')
    index = {r['name']: r for r in catalog['abInfos']}
    require(len(index) == len(catalog['abInfos']), 'Ambiguous catalog entries')

    meta = MetadataIndex((OLDER / 'apk-native/extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat').read_bytes())
    consts, = [t for t in meta.types if (t['namespace'], t['name']) == ('Torappu.Battle', 'Consts')]
    field, = [f for f in meta.fields if f['type_id'] == consts['id'] and f['name'] == 'CHARACTER_BORN_TIME']
    default = meta.defaults[field['id']]
    single, = [t for t in meta.types if (t['namespace'], t['name']) == ('System', 'Single')]
    require(default['type_index'] == single['type_index'], 'Birth constant is not a System.Single')
    value, = struct.unpack_from('<f', meta.data, default['offset'])
    require(value == 1.0, 'Unexpected old-build default')

    samples = {}
    CompressionHelper.DECOMPRESSION_MAP[CompressionFlags.LZHAM] = decompress_lz4ak
    for tag, uid in [('logos', 'char_4133_logos'), ('eyja', 'char_180_amgoat')]:
        samples[uid] = {}
        for suffix, prefix in [('prefab', 'charpack'), ('animation', 'chararts')]:
            folder = RUN / f'official-{tag}-{suffix}'
            name = f'{prefix}/{uid}.ab'
            catalog_entry = index[name]
            manifest = json.loads((folder / 'manifest.json').read_bytes())
            item, = manifest['files']
            archive_name = f'{prefix}_{uid}.dat'
            require(manifest['catalog_sha256'] == sha(catalog_raw) and manifest['version'] == version
                    and item['official_entry'] == catalog_entry and item['url'] == base + archive_name,
                    f'Sample provenance mismatch: {uid} {prefix}')
            archive = (folder / archive_name).read_bytes()
            require(len(archive) == catalog_entry['totalSize'] and sha(archive) == item['download_sha256'], name)
            raw = (folder / 'extracted' / name).read_bytes()
            require(len(raw) == catalog_entry['abSize'] and sha(raw) == item['sha256']
                    and hashlib.md5(raw).hexdigest() == catalog_entry['md5'], name)
            env = UnityPy.load(raw)
            objects = list(env.objects)
            components = [(ob.path_id, ob.read_typetree()) for ob in objects if ob.type.name == 'MonoBehaviour']
            if suffix == 'prefab':
                pid, tree = next_unique(components, '_useRealBornTimeFromAnim')
                owner = tree['m_GameObject']
                obj, = [ob for ob in objects if ob.type.name == 'GameObject' and ob.path_id == owner['m_PathID']]
                require(owner['m_FileID'] == 0 and obj.read_typetree()['m_Name'] == uid, 'Wrong prefab owner')
                fields = {k: tree[k] for k in ('_useRealBornTimeFromAnim', 'm_overrideBornTime')}
                require(fields == {'_useRealBornTimeFromAnim': 0, 'm_overrideBornTime': -1.0}, name)
            else:
                pid, tree = next_unique(components, '_animations')
                binding, = [r for r in tree['_animations'] if r['animKey'] == 'Born']
                require(binding['animName'] == 'Start' and binding['loop'] == 0 and binding['speed'] == 1.0, name)
                fields = binding
            samples[uid][suffix] = {'path_id': str(pid), 'bundle_sha256': sha(raw), 'fields': fields}
    return {'old_metadata_sha256': meta.sha256, 'old_CHARACTER_BORN_TIME': value,
            'official_resource_version': version, 'samples': samples,
            'first_enemy_selectable_logic_frame': None, 'strict_battle_ready': False}


def next_unique(components, key):
    match, = [(pid, tree) for pid, tree in components if key in tree]
    return match


if __name__ == '__main__':
    print(json.dumps(verify(), ensure_ascii=False, indent=2))
