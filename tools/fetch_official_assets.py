"""Fetch named bundles from a saved official version/catalog, checking ZIP/MD5/size."""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
from urllib.parse import quote
from urllib.request import urlopen
import zipfile


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--catalog', type=Path, required=True)
    p.add_argument('--version', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--bundle', action='append', required=True)
    args = p.parse_args()
    version = json.loads(args.version.read_text('utf-8'))
    catalog = json.loads(args.catalog.read_text('utf-8'))
    index = {x['name']: x for x in catalog['abInfos']}
    selected = [index[name] for name in args.bundle]
    for item in selected:
        path = PurePosixPath(item['name'])
        if path.is_absolute() or '..' in path.parts or '\\' in item['name'] or path.suffix != '.ab':
            raise ValueError('Unexpected bundle name')
    args.out.mkdir(parents=True, exist_ok=False)
    report = {'version': version, 'catalog_sha256': hashlib.sha256(args.catalog.read_bytes()).hexdigest(),
              'files': [], 'scope': 'verified resource bytes; base native-library/version binding still required'}
    for item in selected:
        name = item['name'][:-3].replace('/', '_').replace('#', '__') + '.dat'
        url = 'https://ak.hycdn.cn/assetbundle/official/Android/assets/' + version['resVersion'] + '/' + quote(name)
        with urlopen(url, timeout=40) as response:
            raw = response.read(item['totalSize'] + 1)
        if len(raw) != item['totalSize']:
            raise ValueError('Unexpected download size: ' + name)
        (args.out/name).write_bytes(raw)
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            entries = archive.infolist()
            if len(entries) != 1 or entries[0].file_size != item['abSize']:
                raise ValueError('Unexpected archive contents: ' + name)
            data = archive.read(entries[0])  # zipfile checks CRC as well.
        if hashlib.md5(data).hexdigest() != item['md5']:
            raise ValueError('Official manifest MD5 mismatch: ' + name)
        target = args.out/'extracted'/item['name']
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        report['files'].append({'url': url, 'official_entry': item, 'path': str(target),
                                'sha256': hashlib.sha256(data).hexdigest(),
                                'download_sha256': hashlib.sha256(raw).hexdigest()})
        (args.out/'manifest.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), 'utf-8')
        print(json.dumps({'bundle': item['name'], 'bytes': len(data), 'md5_verified': True}), flush=True)


if __name__ == '__main__':
    main()
