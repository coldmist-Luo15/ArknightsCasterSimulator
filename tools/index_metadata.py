"""Index structurally verified names from the frozen CN 78.0 metadata snapshot.

This is not a method-body decompiler or a fully decrypted metadata exporter.
The first protected literal block remains unresolved. No version/magic is forged.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import struct


SNAPSHOT_SHA256 = '48b712f1664a0a686fd26dfe981da52cc9741899c98e63548f3d76133f10b3fa'
HEADER_SIZE = 272
TYPE = struct.Struct('<17I8H2I')
METHOD = struct.Struct('<6I4H')
FIELD = struct.Struct('<3I')


class MetadataError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise MetadataError(message)


class MetadataIndex:
    def __init__(self, source):
        self.original = source
        self.sha256 = hashlib.sha256(source).hexdigest()
        require(self.sha256 == SNAPSHOT_SHA256, 'Unsupported snapshot: input SHA-256 mismatch')
        self.data = bytearray(source)
        # Observed sparse XOR spans. The first periodic block has another layer:
        # names/type/method/field tables do not intersect it and can be validated.
        for start, size in [(0, 0x1000)] + [(s, 0x4000) for s in range(0x1000, len(source), 0x10000)]:
            end = min(start + size, len(source))
            self.data[start:end] = bytes(v ^ 0x66 for v in self.data[start:end])
        self.header = struct.unpack_from('<68I', self.data)
        for i in range(2, 68, 2):
            offset, size = self.header[i:i+2]
            require(HEADER_SIZE <= offset <= len(source) and offset + size <= len(source), f'Bad header pair {i}')
        self.strings = self.section(6)
        self.types, self.methods, self.fields = [], [], []
        for index, row in enumerate(self.rows(40, TYPE)):
            self.types.append({
                'id': index, 'namespace': self.name(row[1]), 'name': self.name(row[0]),
                'offset': self.header[40] + index * TYPE.size,
                'type_index': row[2], 'field_start': row[8], 'method_start': row[9],
                'method_count': row[17], 'field_count': row[19],
                'unknown_word_64': row[16], 'token': row[26],
            })
        for index, row in enumerate(self.rows(12, METHOD)):
            require(row[1] < len(self.types), f'Unknown declaring type for method {index}')
            require(row[5] >> 24 == 6, f'Invalid method token {index}')
            self.methods.append({
                'id': index, 'type_id': row[1], 'name': self.name(row[0]),
                'offset': self.header[12] + index * METHOD.size, 'token': row[5],
            })
        for index, row in enumerate(self.rows(24, FIELD)):
            require(row[2] >> 24 == 4, f'Invalid field token {index}')
            self.fields.append({
                'id': index, 'type_id': None, 'name': self.name(row[0]),
                'offset': self.header[24] + index * FIELD.size,
                'field_type_index': row[1], 'token': row[2],
            })
        seen_methods, seen_fields = set(), set()
        for typ in self.types:
            require(typ['token'] >> 24 == 2, f"Invalid type token {typ['id']}")
            for key, rows, seen in [('method', self.methods, seen_methods), ('field', self.fields, seen_fields)]:
                start, count = typ[key+'_start'], typ[key+'_count']
                if not count:
                    continue
                require(start + count <= len(rows), f"Invalid {key} range for type {typ['id']}")
                for i in range(start, start+count):
                    require(i not in seen, f'Duplicate {key} ownership {i}')
                    seen.add(i)
                    if key == 'method':
                        require(rows[i]['type_id'] == typ['id'], f'Method declaration/range mismatch {i}')
                    else:
                        rows[i]['type_id'] = typ['id']
        require(len(seen_methods) == len(self.methods), 'Orphan methods')
        require(len(seen_fields) == len(self.fields), 'Orphan fields')
        self.defaults = {}
        blob = self.section(18)
        for field_id, type_index, offset in self.rows(16, FIELD):
            require(field_id < len(self.fields), 'Invalid field default owner')
            require(field_id not in self.defaults, 'Duplicate field default')
            if offset == 0xFFFFFFFF:
                continue
            require(offset < len(blob), 'Field default offset outside blob')
            self.defaults[field_id] = {
                'type_index': type_index, 'offset': self.header[18]+offset,
                # Lookahead bytes, NOT all part of this value. No guessed type decoding.
                'lookahead_16_hex': bytes(blob[offset:offset+16]).hex(),
            }

    def section(self, pair):
        offset, size = self.header[pair:pair+2]
        return self.data[offset:offset+size]

    def rows(self, pair, layout):
        section = self.section(pair)
        require(len(section) % layout.size == 0, f'Unexpected row layout in header pair {pair}')
        return layout.iter_unpack(section)

    def name(self, index):
        require(index < len(self.strings), 'String index outside metadata string table')
        end = self.strings.find(0, index)
        require(end >= index and end-index <= 4096, 'Invalid or unterminated metadata name')
        try:
            value = self.strings[index:end].decode('utf-8')
        except UnicodeDecodeError as exc:
            raise MetadataError('Invalid UTF-8 metadata name') from exc
        require(not any(ord(c) < 32 for c in value), 'Unexpected control characters in metadata name')
        return value

    def write(self, out):
        out.mkdir(parents=True, exist_ok=False)
        db = sqlite3.connect(out/'symbols.sqlite')
        try:
            db.executescript('''
                CREATE TABLE types(id INTEGER PRIMARY KEY, namespace TEXT, name TEXT, offset INTEGER,
                    type_index INTEGER, field_start INTEGER, method_start INTEGER, method_count INTEGER,
                    field_count INTEGER, unknown_word_64 INTEGER, token INTEGER);
                CREATE TABLE methods(id INTEGER PRIMARY KEY, type_id INTEGER, name TEXT, offset INTEGER, token INTEGER);
                CREATE TABLE fields(id INTEGER PRIMARY KEY, type_id INTEGER, name TEXT, offset INTEGER,
                    field_type_index INTEGER, token INTEGER);
                CREATE INDEX types_name ON types(namespace, name);
                CREATE INDEX methods_type ON methods(type_id);
                CREATE INDEX fields_type ON fields(type_id);
            ''')
            for table, rows in [('types', self.types), ('methods', self.methods), ('fields', self.fields)]:
                placeholders = ','.join('?' for _ in rows[0])
                db.executemany(f'INSERT INTO {table} VALUES ({placeholders})', (tuple(r.values()) for r in rows))
            db.commit()
        finally:
            db.close()
        selected = []
        names = {'BattleController', 'WangStoneTriggerManager', 'WangS3CastSkillWithLimitTimes',
                 'WangVisualStoneCtrlAbility', 'WangStoneHitBehaviour', 'DeterministicUtil', 'FP',
                 'Scheduler', 'SchedulerDriver', 'BattleConfig', 'BattleConsts', 'BattleDefines',
                 'GlobalConsts', 'Consts', 'Defaults'}
        for typ in self.types:
            if typ['name'] not in names or not typ['namespace'].startswith('Torappu'):
                continue
            item = dict(typ)
            start = typ['method_start']
            item['methods'] = self.methods[start:start+typ['method_count']]
            start = typ['field_start']
            item['fields'] = [dict(f, default=self.defaults.get(f['id']))
                              for f in self.fields[start:start+typ['field_count']]
                              if not f['name'].startswith(('__Hotfix', '_c__Hotfix'))]
            item['hotfix_fields'] = sum(f['name'].startswith(('__Hotfix', '_c__Hotfix'))
                                       for f in self.fields[start:start+typ['field_count']])
            selected.append(item)
        (out/'battle-symbols.json').write_text(json.dumps(selected, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        report = {
            'source_sha256': self.sha256, 'tool_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'counts': {'types': len(self.types), 'methods': len(self.methods), 'fields': len(self.fields)},
            'validation': ['all header sections bounded', 'all names valid UTF-8 and terminated',
                           'all method declarations match type ranges', 'all fields have unique owning types',
                           'all member tokens have expected kinds'],
            'layout': {'header_bytes': HEADER_SIZE, 'type_bytes': TYPE.size, 'method_bytes': METHOD.size, 'field_bytes': FIELD.size},
            'limits': ['metadata magic/version not recovered', 'literal block 0x1000..0x5000 still unresolved',
                       'type word at +64 has unknown meaning', 'no method bodies or native method addresses recovered',
                       'hotfix fields indicate hooks only; actual hotfix overrides not checked'],
        }
        (out/'manifest.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = MetadataIndex(args.input.read_bytes()).write(args.out)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
