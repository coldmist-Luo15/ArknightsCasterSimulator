"""Archive one frozen CN Android asset release and index each verified payload."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import time
from urllib.parse import quote
from urllib.request import Request, urlopen
import zipfile


def write_json(path, value):
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2), 'utf-8')
    temp.replace(path)


def download(url, path, size):
    if path.exists():
        if path.stat().st_size != size:
            raise ValueError(f'Unexpected saved size for {path}')
        return
    part = path.with_suffix('.part')
    for attempt in range(5):
        try:
            start = part.stat().st_size if part.exists() else 0
            if start > size:
                raise ValueError(f'Oversized partial file {part}')
            if start < size:
                headers = {'Accept-Encoding': 'identity'}
                if start:
                    headers['Range'] = f'bytes={start}-'
                with urlopen(Request(url, headers=headers), timeout=90) as response:
                    if start and response.headers.get('Content-Range') != f'bytes {start}-{size-1}/{size}':
                        raise ValueError('Server returned an unexpected range')
                    with part.open('ab' if start else 'wb') as dest:
                        while chunk := response.read(1024 * 1024):
                            if dest.tell() + len(chunk) > size:
                                raise ValueError('Server exceeded catalog size')
                            dest.write(chunk)
            if part.stat().st_size != size:
                raise OSError('Incomplete download')
            part.rename(path)
            return
        except OSError:
            if attempt == 4:
                raise
            time.sleep(1 + attempt)


def check_archive(path, raw_size, catalog):
    matches = []
    short_tags = []
    with zipfile.ZipFile(path) as archive:
        for entry in archive.infolist():
            if entry.is_dir():
                continue
            record = catalog.get(entry.filename)
            md5 = hashlib.md5()
            sha = hashlib.sha256()
            with archive.open(entry) as inp:
                while chunk := inp.read(1024 * 1024):
                    md5.update(chunk)
                    sha.update(chunk)
            if not record or entry.file_size != record['abSize']:
                continue
            detail = dict(name=entry.filename, sha256=sha.hexdigest(), bytes=entry.file_size)
            if md5.hexdigest() == record['md5']:
                matches.append(detail)
            elif len(record['md5']) == 4:
                detail.update(catalog_tag=record['md5'], computed_md5=md5.hexdigest(), crc32=f'{entry.CRC:08x}')
                short_tags.append(detail)
    with path.open('rb') as inp:
        sha = hashlib.file_digest(inp, 'sha256').hexdigest()
    return dict(bytes=raw_size, sha256=sha, members=matches, short_tag_members=short_tags)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('release', type=Path, help='Directory with version.json and hot_update_list.json')
    parser.add_argument('--workers', type=int, default=8)
    args = parser.parse_args()
    root = args.release
    version = json.loads((root/'version.json').read_bytes())
    raw = (root/'hot_update_list.json').read_bytes()
    catalog = json.loads(raw)
    release = version['resVersion']
    if release != catalog['versionId'] or not re.fullmatch(r'[a-zA-Z0-9-]+', release):
        raise ValueError('Release does not match catalog')
    entries = {x['name']: x for x in catalog['abInfos']}
    if len(entries) != len(catalog['abInfos']):
        raise ValueError('Duplicate catalog names')
    base = f'https://ak.hycdn.cn/assetbundle/official/Android/assets/{release}/'
    cache = root/'hot-update'
    cache.mkdir(exist_ok=True)
    def fetch(job):
        name, size = job
        if not re.fullmatch(r"[a-zA-Z0-9_.'#\[\]-]+", name):
            raise ValueError(f'Unexpected download name {name}')
        path = cache/(name+'.dat')
        url = base + quote(path.name)
        download(url, path, size)
        try:
            result = check_archive(path, size, entries)
        except zipfile.BadZipFile as error:
            rejected = cache/'rejected'
            rejected.mkdir(exist_ok=True)
            saved = rejected/(path.name+'.'+str(time.time_ns()))
            path.rename(saved)
            print(f'Retrying {name} after ZIP integrity failure: {error}', flush=True)
            download(url, path, size)
            try:
                result = check_archive(path, size, entries)
            except zipfile.BadZipFile as retry_error:
                if (name, size) not in packs:
                    raise
                path.rename(rejected/(path.name+'.'+str(time.time_ns())))
                return dict(file=path.name, url=url, error=str(retry_error), members=[], short_tag_members=[])
        result.update(file=path.name, url=url)
        print(f'{path.name}: {size:,} bytes, {len(result["members"])} verified members', flush=True)
        return result
    packs = [(p['name'], p['totalSize']) for p in catalog['packInfos']]
    with ThreadPoolExecutor(args.workers) as pool:
        archives = list(pool.map(fetch, packs))
        covered = {m['name'] for a in archives for m in a['members']}
        singles = {}
        for key in sorted(entries.keys() - covered):
            name = str(PurePosixPath(key).with_suffix('')).replace('/', '_').replace('#', '__')
            if name in singles or any(name == pack for pack, _ in packs):
                raise ValueError(f'Duplicate output name {name}')
            singles[name] = entries[key]['totalSize']
        print(f'Bulk archives cover {len(covered)} entries. Fetching {len(singles)} remaining.', flush=True)
        archives.extend(pool.map(fetch, singles.items()))
    covered = {m['name'] for a in archives for m in a['members']}
    by_single = {a['file']: a for a in archives[len(packs):]}
    short_tags = set()
    for name in singles:
        archive = by_single[name+'.dat']
        for member in archive['short_tag_members']:
            key = member['name']
            official_name = str(PurePosixPath(key).with_suffix('')).replace('/', '_').replace('#', '__')
            if official_name == name:
                short_tags.add(key)
    missing = sorted(entries.keys()-covered-short_tags)
    summary = dict(version=version, catalog_sha256=hashlib.sha256(raw).hexdigest(),
               catalog_entries=len(entries), full_catalog_md5_matches=len(covered),
               short_tag_entries=sorted(short_tags), short_tag_verification='direct official single-file package; matching names and sizes, ZIP CRC checked, local digests recorded; catalog tag algorithm unverified',
               missing=missing, archives=archives)
    if missing:
        write_json(cache/'incomplete.json', summary)
        raise ValueError(f'{len(missing)} entries still missing. See incomplete.json')
    index = cache/'index.json'
    if index.exists():
        if json.loads(index.read_bytes()) != summary:
            raise ValueError('Existing release index differs from the newly read data')
    else:
        write_json(index, summary)
    print(f'All {len(entries)} entries archived; {len(covered)} catalog MD5 matches, {len(short_tags)} short tags', flush=True)


if __name__ == '__main__':
    main()
