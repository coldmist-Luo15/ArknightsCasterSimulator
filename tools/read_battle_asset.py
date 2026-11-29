"""Locate a logical game asset and read its root from the archived release, offline."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

from export_unity import CompressionFlags, CompressionHelper, UnityPy, decompress_lz4ak


def read_root(raw, path):
    env = UnityPy.load(raw)
    # Community export and Unity container paths may differ in letter case.
    matches = [o for key, o in env.container.items() if key.casefold() == path.casefold()]
    if len(matches) != 1:
        raise ValueError(f'Expected one Unity container object for {path}, found {len(matches)}')
    obj = matches[0].deref()
    tree = obj.read_typetree()
    result = dict(type=obj.type.name, path_id=obj.path_id, fields=list(tree))
    if obj.type.name == 'GameObject':
        result['name'] = tree['m_Name']
        components = []
        for item in tree['m_Component']:
            ref = item['component']
            component = dict(file_id=ref['m_FileID'], path_id=ref['m_PathID'])
            if ref['m_FileID'] == 0 and ref['m_PathID']:
                target = obj.assets_file.objects[ref['m_PathID']]
                data = target.read_typetree()
                component.update(type=target.type.name, fields=list(data))
                for key in ('_modes', '_commonAbilities', '_attack', '_projectile', '_projectileId'):
                    if key in data:
                        component[key] = data[key]
            components.append(component)
        result['components'] = components
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('release', type=Path)
    parser.add_argument('gamedata', type=Path, help='Root of verified community export')
    parser.add_argument('asset', nargs='+', help='Exact assetName in resource_manifest_idx.json')
    args = parser.parse_args()
    cache = args.release/'hot-update'
    idx = json.loads((cache/'index.json').read_bytes())
    source = json.loads((args.gamedata/'manifest.json').read_bytes())
    descriptor = source['adjacent_resource_index']
    raw_index = (args.gamedata/descriptor['path']).read_bytes()
    if hashlib.sha256(raw_index).hexdigest() != descriptor['sha256']:
        raise ValueError('Community resource index hash mismatch')
    tables = json.loads(raw_index)
    raw_catalog = (args.release/'hot_update_list.json').read_bytes()
    if hashlib.sha256(raw_catalog).hexdigest() != idx['catalog_sha256']:
        raise ValueError('Official catalog hash mismatch')
    catalog = json.loads(raw_catalog)
    if catalog['versionId'] != idx['version']['resVersion'] or catalog['versionId'] not in source['version_label_in_commit']:
        raise ValueError('Resource versions differ')
    bundles = tables['bundles']
    assets = {a['assetName']: a for a in tables['assetToBundleList']}
    stored = {}
    for archive in idx['archives']:
        for key in ('members','short_tag_members'):
            for m in archive[key]:
                stored[m['name']] = (archive['file'], m['sha256'])
    expected = {x['name'] for x in catalog['abInfos']}
    if set(stored) != expected or {b['name'] for b in bundles} != expected - {catalog['manifestName']}:
        raise ValueError('Resource index and archived bundle names differ')
    CompressionHelper.DECOMPRESSION_MAP[CompressionFlags.LZHAM] = decompress_lz4ak
    evidence = []
    for name in args.asset:
        asset = assets[name]
        bundle = bundles[asset['bundleIndex']]
        member = bundle['name']
        filename, digest = stored[member]
        with zipfile.ZipFile(cache/filename) as archive:
            raw = archive.read(member)
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f'Payload hash mismatch for {member}')
        evidence.append(dict(asset=name, path=asset['path'], archive=filename, member=member, sha256=digest,
                             dependencies=[bundles[i]['name'] for i in bundle['allDependencies']],
                             object=read_root(raw, asset['path'])))
    print(json.dumps(dict(version=idx['version'], community_commit=source['commit'],
                          asset_names=len(assets), bundles=len(bundles), evidence=evidence), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
