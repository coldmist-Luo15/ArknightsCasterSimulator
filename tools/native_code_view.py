"""Non-destructive candidate view of protected slices in the frozen native file.

The XOR/permutation was inferred from repeated relative calls to the same runtime
helpers across 64-KiB blocks. It is a static reconstruction, not a runtime dump.
Only complete eight-block groups in the il2cpp code section are supported.
"""
from collections import Counter
import hashlib
import struct


CODE_GROUP_START = 0x2490000
CODE_SECTION_END = 0x99DB1C8
BLOCK = 0x10000
GROUP = BLOCK*8
WINDOW_START, WINDOW_END = 0xA000, 0xE000
KEY = 0xAD
# For each destination block, which physical block in its group holds its slice.
SOURCE_FOR_DEST = (5, 0, 6, 7, 4, 2, 3, 1)
COMPLETE_GROUP_END = CODE_GROUP_START + ((CODE_SECTION_END-CODE_GROUP_START)//GROUP)*GROUP
HELPERS = {0xE160: 0x237E160, 0xE260: 0x237E260, 0xE274: 0x237E274, 0xE284: 0x237E284}


def source_slice(address):
    block_offset = address & (BLOCK-1)
    if address < CODE_GROUP_START or address >= CODE_SECTION_END or not WINDOW_START <= block_offset < WINDOW_END:
        return address, False
    if address >= COMPLETE_GROUP_END:
        raise ValueError('Protected partial terminal group is not reconstructed')
    relative = address-CODE_GROUP_START
    group = CODE_GROUP_START+(relative//GROUP)*GROUP
    destination = (relative % GROUP)//BLOCK
    return group+SOURCE_FOR_DEST[destination]*BLOCK+block_offset, True


def read_code(elf, address, size):
    output, spans = bytearray(), []
    while size:
        source, transformed = source_slice(address)
        block_offset = address & (BLOCK-1)
        if block_offset < WINDOW_START:
            remaining = WINDOW_START-block_offset
        elif block_offset < WINDOW_END:
            remaining = WINDOW_END-block_offset
        else:
            remaining = BLOCK-block_offset
        count = min(size, remaining)
        offset = elf.offset(source, count)
        if offset is None:
            raise ValueError('Source slice is outside file-backed mapping')
        data = elf.data[offset:offset+count]
        output.extend(bytes(b ^ KEY for b in data) if transformed else data)
        spans.append({'virtual_start': hex(address), 'source_virtual_start': hex(source),
                      'source_file_offset': offset, 'bytes': count, 'xor': KEY if transformed else 0,
                      'source_sha256': hashlib.sha256(data).hexdigest()})
        address += count
        size -= count
    return bytes(output), spans


def validate_call_pattern(elf):
    """Independent consistency check of the inferred permutation, not runtime proof."""
    checks = []
    inverse = {source: destination for destination, source in enumerate(SOURCE_FOR_DEST)}
    for physical in range(CODE_GROUP_START, COMPLETE_GROUP_END, BLOCK):
        start = physical+WINDOW_START
        offset = elf.offset(start, WINDOW_END-WINDOW_START)
        data = elf.data[offset:offset+WINDOW_END-WINDOW_START]
        votes = Counter()
        for i, (raw,) in enumerate(struct.iter_unpack('<I', data)):
            word = raw ^ 0xADADADAD
            if word >> 26 != 37:  # BL imm26
                continue
            immediate = word & 0x3FFFFFF
            if immediate & 0x2000000:
                immediate -= 1 << 26
            target = start+i*4+immediate*4
            if target & 0xFFFF in HELPERS:
                shift = HELPERS[target & 0xFFFF]-target
                if abs(shift) < GROUP:
                    votes[shift] += 1
        relative = physical-CODE_GROUP_START
        source_index = (relative % GROUP)//BLOCK
        expected = (inverse[source_index]-source_index)*BLOCK
        winner, count = votes.most_common(1)[0] if votes else (None, 0)
        # Sparse mathematical code may have no runtime helper calls.
        if count >= 10:
            if winner != expected:
                raise ValueError(f'Permutation contradicts helper calls at {physical:x}: {votes}')
            checks.append({'physical_block': hex(physical), 'shift': expected, 'supporting_calls': count})
    supporting = sum(c['supporting_calls'] for c in checks)
    # This view deliberately supports only the hash-pinned 78.0 native file.
    # An empty/partial match must not silently validate a wrong XOR/window.
    if (len(checks), supporting) != (1832, 316080):
        raise ValueError(f'Unexpected protected-code evidence totals: {len(checks)}, {supporting}')
    return {'checked_blocks_with_at_least_10_calls': len(checks),
            'supporting_calls': supporting, 'blocks': checks}
