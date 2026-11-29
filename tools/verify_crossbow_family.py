"""Rebuild the default crossbow's initialized family, without running client code."""
import argparse
import json
from pathlib import Path
import sys

import capstone

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from extract_operator_timing import small_enum
from verify_crossbow_cache_hp import virtual
from verify_crossbow_hit import Native, need, read_code
from verify_crossbow_spell import resources


# Check the operands which carry the family word; only the base (no hotfix) path.
# Each line is an independent contiguous sequence in the named metadata method.
SEQUENCES = {
    77818: {0x2a59cdc: 'ldr x0, [x0, #0x38];ret'},
    77820: {0x2a59ce4: 'ldr x0, [x0, #0x40];ret'},
    77838: {0x2a4ee70: 'ldr x21, [x19, #0x38]', 0x2a4eef8: 'mov w8, #1;str s9, [sp, #0xa8];str w8, [sp, #0xac];ldp q1, q0, [sp, #0x90];stp q1, q0, [sp, #0x70]',
            0x2a4ef10: 'ldp q0, q1, [sp, #0x70];add x2, sp, #0x50;mov x0, x21;mov x1, x22;mov x3, xzr;stp q0, q1, [sp, #0x50];bl #0x255066c',
            0x2a4ef94: 'ldr x21, [x19, #0x40]', 0x2a4f020: 'str wzr, [sp, #0xac];ldp q1, q0, [sp, #0x90];stp q1, q0, [sp, #0x70]',
            0x2a4f030: 'ldp q0, q1, [sp, #0x70];add x2, sp, #0x30;mov x0, x21;mov x1, x22;mov x3, xzr;stp q0, q1, [sp, #0x30];bl #0x255066c'},
    63059: {0x255068c: 'mov x21, x2', 0x255071c: 'ldp q0, q1, [x21]', 0x2550724: 'stp q0, q1, [sp]',
            0x255073c: 'ldp q1, q0, [sp];add x2, sp, #0x40;mov x0, x20;ldr x9, [x8, #0x2f0];stp q1, q0, [sp, #0x40];ldr x3, [x8, #0x2f8];mov x1, x19;blr x9'},
    90314: {0x2e3d82c: 'mov x21, x2', 0x2e3d8e4: 'ldp q1, q0, [x21]', 0x2e3d8f0: 'mov x2, sp;mov x0, x19;mov x1, x20;mov x3, xzr;stp q1, q0, [sp];bl #0x254e404'},
    63143: {0x254e424: 'mov x21, x2', 0x254e478: 'ldp q1, q0, [x21];mov x2, sp;mov x0, x19;mov x1, x20;stp q1, q0, [sp];bl #0x2550770'},
    63060: {0x2550794: 'mov x20, x2', 0x2550978: 'ldp q1, q0, [x20];mov x1, sp;mov x0, x19;stp q1, q0, [sp];bl #0x2550398'},
    63051: {0x25503b8: 'mov x20, x1;mov x19, x0', 0x2550414: 'ldp q1, q0, [x20]', 0x2550424: 'stur q0, [x19, #0xa8];stur q1, [x19, #0x98]'},
    63050: {0x254f738: 'mov x19, x8', 0x254f744: 'mov x20, x0', 0x254f78c: 'ldur q0, [x20, #0x98];ldur q1, [x20, #0xa8];stp q0, q1, [x19]'},
    63021: {0x254f700: 'mov x8, sp;mov x0, x19;bl #0x254f720;ldr w0, [sp, #0x1c]'},
    76542: {0x2a13f20: 'bl #0x254f6a0;mov w1, #3', 0x2a13f2c: 'bl #0x953bccc;tbz w0, #0, #0x2a13f60'},
}


def check_sequences(v, sequences):
    cs = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
    windows = []
    for mid, checks in sequences.items():
        start, end, method = v.span(mid)
        for a, seq in checks.items():
            n = 4 * len(seq.split(';')); need(start <= a < a+n <= end, method)
            data, _ = read_code(v, a, n)
            got = ';'.join((i.mnemonic+' '+i.op_str).rstrip() for i in cs.disasm(data, a))
            need(got == seq, f'{a:#x}: {got}')
            windows.append(dict(method=method, id=mid, address=hex(a), operands=got))
    return windows


def collect():
    v = Native(); m = v.meta
    assets = resources(); slots = virtual(v, 13118, 27, 90314)
    groups = small_enum(m, 9890); masks = small_enum(m, 9891)
    need((groups['ATTACK']['value'], groups['COMBAT']['value'], masks['ATTACK_OR_COMBAT']['value']) == (0, 1, 3), 'Family enums')
    need([f['name'] for f in m.fields if f['type_id'] == 9888] == ['blackboard', 'signalId', 'rangeId', 'rangeRadius', 'familyGroup'], 'Options fields')
    windows = check_sequences(v, SEQUENCES)
    return dict(scope='CN 78.0 enemy_1003_ncbow Default, after base initialization, before any later option replacement',
                attack=assets['attack'], combat=assets['combat'], resource_hash=assets['bundles'][0],
                initialized_family={'_attack': 0, '_combat': 1}, enum=groups, mask=masks['ATTACK_OR_COMBAT'],
                family_member_offset=28, set_data_override=slots, windows=windows)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__); g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--out', type=Path); g.add_argument('--compare', type=Path); a = p.parse_args()
    data = (json.dumps(collect(), ensure_ascii=False, indent=2)+'\n').encode()
    if a.out:
        with a.out.open('xb') as f: f.write(data)
    else: need(a.compare.read_bytes() == data, 'Family evidence changed')
    print('PASS: distinct attack/combat objects, initialized families 0/1, PALSY mask 3')
