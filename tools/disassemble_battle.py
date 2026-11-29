"""Extract candidate ARM64 method listings from the frozen local APK library.

Module matching uses metadata method counts and ELF relocation tables. Module
names in native rodata remain protected, so this is a candidate symbol mapping,
not a claim that every native mapping or runtime hotfix has been validated.
"""
import argparse
from bisect import bisect_right
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import struct

import capstone
from index_metadata import MetadataIndex, require
from native_code_view import read_code, validate_call_pattern


LIB_SHA256 = '53c12224664f6fd4265905d12f5aaf74e315bc76584a5399d68c68defee14d2b'


class Elf:
    def __init__(self, data):
        self.data = data
        require(hashlib.sha256(data).hexdigest() == LIB_SHA256, 'Unsupported native library snapshot')
        require(data[:6] == b'\x7fELF\x02\x01' and struct.unpack_from('<H', data, 18)[0] == 183,
                'Expected little-endian AArch64 ELF64')
        po = struct.unpack_from('<Q', data, 32)[0]
        ps, pn = struct.unpack_from('<HH', data, 54)
        self.segments = [struct.unpack_from('<II6Q', data, po+i*ps) for i in range(pn)]
        so = struct.unpack_from('<Q', data, 40)[0]
        ss, sn, st = struct.unpack_from('<HHH', data, 58)
        sections = [struct.unpack_from('<II4QII2Q', data, so+i*ss) for i in range(sn)]
        strings = sections[st]
        self.relocations = {}
        for section in sections:
            at = strings[4]+section[0]
            name = data[at:data.find(b'\0', at)].decode('ascii')
            if name != '.rela.dyn':
                continue
            require(section[9] == 24, 'Unexpected RELA entry size')
            for offset in range(section[4], section[4]+section[5], 24):
                target, info, addend = struct.unpack_from('<QQq', data, offset)
                if info & 0xFFFFFFFF == 1027:  # R_AARCH64_RELATIVE, load base = 0
                    self.relocations[target] = addend

    def offset(self, address, size=1):
        for typ, flags, off, va, _, filesz, _, _ in self.segments:
            if typ == 1 and va <= address and address+size <= va+filesz:
                return off+address-va
        return None

    def address(self, offset):
        for typ, flags, off, va, _, filesz, _, _ in self.segments:
            if typ == 1 and off <= offset < off+filesz:
                return va+offset-off
        return None

    def pointer(self, address):
        if address in self.relocations:
            return self.relocations[address]
        offset = self.offset(address, 8)
        require(offset is not None, 'Pointer slot outside mapped file')
        return struct.unpack_from('<Q', self.data, offset)[0]

    def executable(self, address):
        return address % 4 == 0 and any(typ == 1 and flags & 1 and va <= address < va+size
                                       for typ, flags, _, va, _, size, _, _ in self.segments)

    def module_candidates(self, count):
        candidates, start = [], 0
        needle = struct.pack('<Q', count)
        while True:
            offset = self.data.find(needle, start)
            if offset == -1:
                return candidates
            start = offset+1
            if offset < 8 or offset % 8:
                continue
            address = self.address(offset-8)
            if address is None or self.offset(address, 24) is None:
                continue
            name, methods = self.pointer(address), self.pointer(address+16)
            if self.offset(name) is not None and self.offset(methods, count*8) is not None:
                candidates.append({'address': address, 'name_pointer': name, 'methods_pointer': methods, 'count': count})


def selected(typ, method):
    if typ['namespace'] == 'Torappu.Battle':
        if typ['name'] == 'BattleController':
            return method['name'] in {'ManualFrameTick', 'FixedUpdate', 'OnTick', '_UpdatePlayerOrReplayInput',
                                      'get_fixedPlayTime', 'get_fixedFrameCnt', 'get_deltaPlayTimeFP', '.cctor'}
        return typ['name'] in {'WangStoneTriggerManager', 'WangS3CastSkillWithLimitTimes'} and not method['name'].startswith('<')
    if typ['namespace'] == 'Torappu':
        if typ['name'] == 'GlobalConsts':
            return method['name'] == '.cctor'
        if typ['name'] == 'FP':
            return method['name'] in {'.cctor', 'op_Addition', 'op_Subtraction', 'op_Multiply', 'op_Division',
                                      'op_Implicit', 'op_Explicit', 'FromRaw', 'AsFloat', 'AsInt', 'RawMul'}
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--library', type=Path, required=True)
    parser.add_argument('--metadata', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--restore-code-slices', action='store_true', help='Use documented static XOR/permutation reconstruction; not a runtime dump')
    parser.add_argument('--method', action='append', default=[], help='Additional Type.Method to export')
    parser.add_argument('--image', action='append', default=[], help='Additional metadata image to map')
    args = parser.parse_args()
    metadata = MetadataIndex(args.metadata.read_bytes())
    elf = Elf(args.library.read_bytes())
    slice_validation = validate_call_pattern(elf) if args.restore_code_slices else None
    images = list(struct.iter_unpack('<10I', metadata.section(42)))
    symbols, modules = [], []
    for image in images:
        name = metadata.name(image[0])
        if name not in {'Assembly-CSharp.dll', 'Torappu.Common.dll', *args.image}:
            continue
        methods = [m for m in metadata.methods if image[2] <= m['type_id'] < image[2]+image[3]]
        count = max(m['token'] & 0xFFFFFF for m in methods)
        candidates = elf.module_candidates(count)
        name_bytes = name.encode('utf-8')+b'\0'
        named = [c for c in candidates if elf.data[elf.offset(c['name_pointer']):
                   elf.offset(c['name_pointer'])+len(name_bytes)] == name_bytes]
        if named:
            candidates = named
        require(len(candidates) == 1, f'{name}: ambiguous/missing module match')
        module = dict(candidates[0], image=name, name_binding='plain_native_name' if named else 'method_count_candidate')
        if name == 'Assembly-CSharp.dll':
            # This one recovered string supports the match but is not a general
            # rodata reconstruction; retain the candidate qualification.
            source = 0x9C6F804
            require(module['name_pointer'] == 0x9C7F804, 'Unexpected protected module name pointer')
            offset = elf.offset(source, len(name_bytes))
            raw = elf.data[offset:offset+len(name_bytes)]
            require(bytes(b ^ 0xAD for b in raw) == name_bytes, 'Protected module name mismatch')
            module['candidate_name_evidence'] = {'source_virtual_address': hex(source), 'xor': 0xAD,
                                                 'source_sha256': hashlib.sha256(raw).hexdigest()}
        modules.append(module)
        for method in methods:
            token_index = (method['token'] & 0xFFFFFF)-1
            slot = module['methods_pointer']+token_index*8
            pointer = elf.pointer(slot)
            if not pointer:
                continue
            require(elf.executable(pointer), f"Non-executable method pointer {name}:{method['id']}")
            typ = metadata.types[method['type_id']]
            symbols.append(dict(method, image=name, type_name=typ['namespace']+'.'+typ['name'],
                                address=pointer, slot=slot,
                                selected=selected(typ, method) or typ['name']+'.'+method['name'] in args.method))
    by_address = defaultdict(list)
    for symbol in symbols:
        by_address[symbol['address']].append(symbol['type_name']+'.'+symbol['name'])
    addresses = sorted(by_address)
    args.out.mkdir(parents=True, exist_ok=False)
    disassembler = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
    listings = []
    for symbol in symbols:
        if not symbol['selected']:
            continue
        address = symbol['address']
        index = bisect_right(addresses, address)
        end = addresses[index] if index < len(addresses) else address+16384
        end = min(end, address+16384)
        offset = elf.offset(address, end-address)
        require(offset is not None, 'Listing outside mapped code')
        if args.restore_code_slices:
            data, source_spans = read_code(elf, address, end-address)
        else:
            data, source_spans = elf.data[offset:offset+end-address], []
        filename = re.sub(r'[^a-zA-Z0-9_.-]', '_', symbol['type_name']+'.'+symbol['name'])+f"-{symbol['id']}.asm"
        lines = [f"; candidate: {symbol['type_name']}.{symbol['name']}",
                 f"; image={symbol['image']} metadata_id={symbol['id']} token={hex(symbol['token'])}",
                 '; end is next mapped method entry or 16 KiB cap; not proven function boundary',
                 '; code view: '+('static protected-slice reconstruction' if args.restore_code_slices else 'original file bytes')]
        instructions = list(disassembler.disasm(data, address))
        for ins in instructions:
            line = f'{ins.address:016x}  {ins.bytes.hex():8}  {ins.mnemonic:8} {ins.op_str}'
            if ins.mnemonic in {'bl', 'b'} and ins.op_str.startswith('#0x'):
                names = by_address.get(int(ins.op_str[1:], 16), [])
                if names:
                    line += ' ; '+' | '.join(names[:3])
            lines.append(line)
        (args.out/filename).write_text('\n'.join(lines)+'\n', encoding='utf-8')
        listings.append(dict(symbol, file=filename, code_sha256=hashlib.sha256(data).hexdigest(),
                             file_offset=offset, bytes=len(data), decoded_bytes=sum(i.size for i in instructions),
                             source_spans=source_spans))
    require(all(any(s['type_name'].split('.')[-1]+'.'+s['name'] == wanted for s in listings)
                for wanted in args.method), 'A requested method was not exported')
    report = {'status': 'candidate_native_symbol_mapping', 'library_sha256': LIB_SHA256,
              'metadata_sha256': metadata.sha256, 'tool_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'capstone_version': capstone.__version__, 'modules': modules,
              'mapped_nonzero_methods': len(symbols), 'listings': listings,
              'code_reconstruction': slice_validation,
              'code_view_tool_sha256': hashlib.sha256(Path(__file__).with_name('native_code_view.py').read_bytes()).hexdigest(),
              'limits': ['Assembly-CSharp name mapping is statically inferred, not confirmed by runtime dump',
                         'hotfix overrides not checked', 'assembly listing is not a validated behavioral model']}
    (args.out/'manifest.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'modules': modules, 'mapped_nonzero_methods': len(symbols), 'listings': len(listings)}))


if __name__ == '__main__':
    main()
