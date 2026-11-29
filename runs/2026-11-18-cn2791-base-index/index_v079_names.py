"""Build a read-only-source name index for the CN Android V079 base APK.

The derived view only interprets the name, image, type, method and field tables.
Original bytes, unresolved magic/version, string literals and native bodies stay separate.
"""
from pathlib import Path
import argparse
from functools import lru_cache
import hashlib
import json
import sqlite3
import struct

ROOT = Path(__file__).resolve().parent
META = ROOT / 'extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat'
SHA = 'cfb33cca91580e3aa19372b965fad93e184cb8e3bb3c2fef1a61c3100c89d0c0'


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def build(dest):
    raw = META.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == SHA and len(raw) == 45036740, 'V079 source identity')
    data = bytearray(raw)
    translation = bytes(x ^ 0x66 for x in range(256))
    data[:4096] = data[:4096].translate(translation)
    for start in range(4096, len(data), 65536):
        data[start:start + 16384] = data[start:start + 16384].translate(translation)
    header = struct.unpack_from('<68I', data)
    pairs = list(zip(header[2::2], header[3::2]))
    require(all(272 <= off <= len(data) and off + size <= len(data) for off, size in pairs), 'section outside source')
    require(all(pairs[i][0] + pairs[i][1] <= pairs[i+1][0] for i in range(len(pairs)-1)), 'overlap')
    def section(pair):
        off, size = header[pair:pair + 2]
        return memoryview(data)[off:off + size]
    strings = bytes(section(6))
    @lru_cache(maxsize=None)
    def name(at):
        require(at < len(strings), 'out of range name')
        end = strings.find(b'\0', at, at + 4097)
        require(end >= at, 'unterminated name')
        text = strings[at:end].decode('utf8')
        require(all(ord(c) >= 32 for c in text), 'control character in name')
        return text
    types = list(struct.iter_unpack('<17I8H2I', section(40)))
    methods = list(struct.iter_unpack('<6I4H', section(12)))
    fields = list(struct.iter_unpack('<3I', section(24)))
    imgs = list(struct.iter_unpack('<10I', section(42)))
    owner_image = [-1] * len(types)
    image_rows = []
    for i, im in enumerate(imgs):
        first, count = im[2:4]
        require(first + count <= len(types) or count == 0, 'image range')
        for j in range(first, first + count):
            require(owner_image[j] < 0, 'image overlaps')
            owner_image[j] = i
        image_rows.append((i, name(im[0]), first, count))
    require(min(owner_image) >= 0, 'orphan type')
    method_owner = [-1] * len(methods)
    field_owner = [-1] * len(fields)
    type_rows = []
    for i, t in enumerate(types):
        require(t[26] >> 24 == 2, 'type token kind')
        type_rows.append((i, owner_image[i], name(t[1]), name(t[0]), t[26], header[40] + 92*i))
        for first, count, owners in [(t[9],t[17],method_owner),(t[8],t[19],field_owner)]:
            require(first + count <= len(owners) or count == 0, 'type member range')
            for j in range(first, first + count):
                require(owners[j] < 0, 'duplicate member ownership')
                owners[j] = i
    require(min(method_owner) >= 0 and min(field_owner) >= 0, 'orphan member')
    require(all(m[1] == method_owner[i] and m[5] >> 24 == 6 for i,m in enumerate(methods)), 'method declaration or token mismatch')
    require(all(f[2] >> 24 == 4 for f in fields), 'field token kind')
    method_rows = [(i,method_owner[i],name(m[0]),m[5],header[12]+32*i) for i,m in enumerate(methods)]
    field_rows = [(i,field_owner[i],name(f[0]),f[2],header[24]+12*i) for i,f in enumerate(fields)]
    dest.mkdir(exist_ok=False)
    with sqlite3.connect(dest/'symbols.sqlite') as db:
        db.executescript("""
        create table images(id integer primary key,name text unique,first_type integer,type_count integer);
        create table types(id integer primary key,image_id integer,namespace text,name text,token integer,source_offset integer);
        create table methods(id integer primary key,type_id integer,name text,token integer,source_offset integer);
        create table fields(id integer primary key,type_id integer,name text,token integer,source_offset integer);
        create index type_names on types(namespace,name);
        create index method_names on methods(type_id,name);
        create index field_names on fields(type_id,name);""")
        for table, rows in [('images',image_rows),('types',type_rows),('methods',method_rows),('fields',field_rows)]:
            db.executemany(f'insert into {table} values ('+','.join('?' for _ in rows[0])+')',rows)
        cross_checks = []
        init = json.loads((ROOT/'extracted/assets/bin/Data/RuntimeInitializeOnLoads.json').read_bytes())['root']
        for r in init:
            result = db.execute("""select m.id from methods m join types t on m.type_id=t.id join images im on t.image_id=im.id
                where im.name=? and t.namespace=? and t.name=? and m.name=?""",
                (r['assemblyName']+'.dll',r['nameSpace'],r['className'],r['methodName'])).fetchall()
            cross_checks.append(dict(declaration=r,method_ids=[item[0] for item in result]))
        require(any(row['method_ids'] for row in cross_checks), 'no corroborating initialization records')
        require(db.execute('pragma integrity_check').fetchone()[0]=='ok','SQLite integrity')
    report = dict(input_sha256=SHA,tool_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  source='CN Android V079 base APK metadata; names and ownership only',
                  layout=dict(header=272,image=40,type=92,method=32,field=12),images=len(imgs),types=len(types),methods=len(methods),fields=len(fields),
                  validation=['biased offsets bound-checked and sections nonoverlapping','each type belongs to one image',
                  'each member belongs to one type; method ownership matches its declaration','type, method and field token kinds checked',
                  'all referenced names terminated and valid UTF-8','independent same-APK initialization declarations compared','SQLite integrity_check ok'],
                  initializer_cross_checks=cross_checks,limits=['no native implementation or runtime hotfix mapping','metadata magic/version and protected string literals not decoded'])
    (dest/'manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf8')
    print(len(imgs),len(types),len(methods),len(fields),sum(bool(r['method_ids']) for r in cross_checks),len(cross_checks))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    build(p.parse_args().out)

