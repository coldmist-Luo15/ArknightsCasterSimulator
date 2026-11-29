"""Compare Python arithmetic with APK machine code in an isolated ARM64 CPU.

Runs only four tiny arithmetic leaf functions; no game process or OS is started.
This validates those bytes' behavior, not the complete game or hotfix bindings.
"""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import random
import sys

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
import unicorn
from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, UC_PROT_READ, UC_PROT_EXEC
from unicorn.arm64_const import UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2, UC_ARM64_REG_LR, UC_ARM64_REG_PC

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine import fixed
from disassemble_battle import LIB_SHA256


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, default=ROOT/'runs/2026-11-17-H9-6-independent')
    parser.add_argument('--samples', type=int, default=10000)
    parser.add_argument('--seed', type=int, default=171117)
    args = parser.parse_args()
    if args.samples < 1:
        parser.error('--samples must be positive')
    run = args.run.resolve()
    library = (run/'apk-native/extracted/lib/arm64-v8a/libil2cpp.so').read_bytes()
    assert hashlib.sha256(library).hexdigest() == LIB_SHA256
    manifest = json.loads((run/'native-methods/manifest.json').read_text(encoding='utf-8'))
    assert manifest['library_sha256'] == LIB_SHA256
    funcs = {'add': (220487, fixed.add), 'sub': (220490, fixed.sub),
             'mul': (220494, fixed.mul), 'from_int': (220519, fixed.from_int)}
    edges = sorted({0, 1, -1, 2, -2, (1 << 31)-1, -(1 << 31),
                    fixed.ONE, -fixed.ONE, fixed.ONE-1, fixed.ONE+1,
                    fixed.ONE//2, -fixed.ONE//2, fixed.SIGN64-1, -fixed.SIGN64,
                    fixed.MASK64, 1 << 32, 1 << 63})
    rng = random.Random(args.seed)
    pairs = list(itertools.product(edges, repeat=2))
    pairs += [(rng.getrandbits(64), rng.getrandbits(64)) for _ in range(args.samples)]
    integers = edges+[rng.getrandbits(64) for _ in range(args.samples)]
    disassembler = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    report = {'library_sha256': LIB_SHA256, 'unicorn_version': unicorn.__version__,
              'seed': args.seed, 'random_samples_per_operation': args.samples,
              'verification_layer': 'APK arithmetic leaf bytes executed in ARM64 emulation',
              'game_runtime_validated': False, 'operations': []}
    for name, (method_id, fn) in funcs.items():
        record = next(m for m in manifest['listings'] if m['id'] == method_id)
        assert record['image'] == 'Torappu.Common.dll' and record['type_name'] == 'Torappu.FP'
        offset, length, address = record['file_offset'], record['bytes'], record['address']
        code = library[offset:offset+length]
        assert hashlib.sha256(code).hexdigest() == record['code_sha256']
        instructions = list(disassembler.disasm(code, address))
        assert sum(i.size for i in instructions) == len(code)
        assert instructions[-1].mnemonic == 'ret'
        assert all(i.mnemonic in {'add', 'sub', 'mul', 'and', 'asr', 'madd', 'lsl', 'ret'} for i in instructions)
        assert not any(i.mnemonic == 'ret' for i in instructions[:-1])
        cpu = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
        page = address & ~0xFFF
        size = ((address+len(code)-page+0xFFF)//0x1000)*0x1000
        cpu.mem_map(page, size)
        cpu.mem_write(address, code)
        cpu.mem_protect(page, size, UC_PROT_READ | UC_PROT_EXEC)
        stop = 0x10000
        cpu.mem_map(stop, 0x1000, UC_PROT_READ | UC_PROT_EXEC)
        samples = [(a,) for a in integers] if name == 'from_int' else pairs
        for values in samples:
            cpu.reg_write(UC_ARM64_REG_X0, values[0] & fixed.MASK64)
            cpu.reg_write(UC_ARM64_REG_X1, values[1] & fixed.MASK64 if len(values) > 1 else 0)
            cpu.reg_write(UC_ARM64_REG_X2, 0)
            cpu.reg_write(UC_ARM64_REG_LR, stop)
            cpu.emu_start(address, stop, count=64)
            assert cpu.reg_read(UC_ARM64_REG_PC) == stop, 'Function did not return within instruction limit'
            native = cpu.reg_read(UC_ARM64_REG_X0)
            python = fn(*values) & fixed.MASK64
            assert native == python, {'operation': name, 'input': values, 'native': native, 'python': python}
        report['operations'].append({'name': name, 'cases': len(samples), 'mismatches': 0,
                                     'method_id': method_id, 'address': hex(address), 'code_sha256': record['code_sha256']})
    report['source_hashes'] = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                               for p in [ROOT/'arkengine/fixed.py', Path(__file__)]}
    report['limits'] = ['symbol mapping uses method counts and needs further binding confirmation',
                        'only add/sub/mul/integer conversion; no division or floating conversion coverage',
                        'native game execution, hotfix overrides, and battle-level use are not validated']
    (run/'native-fixed-validation.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
