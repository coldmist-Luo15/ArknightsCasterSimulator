"""Differentially check FP float32 conversion against the frozen ARM64 bytes."""
import argparse
import hashlib
import json
from pathlib import Path
import random
import struct
import sys

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
import unicorn
from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, UC_PROT_READ, UC_PROT_EXEC
from unicorn.arm64_const import UC_ARM64_REG_S0, UC_ARM64_REG_X0, UC_ARM64_REG_LR, UC_ARM64_REG_PC, UC_ARM64_REG_FPCR

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.fixed import from_float32_bits, MASK64
from disassemble_battle import Elf, LIB_SHA256
from native_code_view import read_code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, default=ROOT/'runs/2026-11-17-H9-6-independent')
    args = parser.parse_args()
    run = args.run.resolve()
    elf = Elf((run/'apk-native/extracted/lib/arm64-v8a/libil2cpp.so').read_bytes())
    manifest = json.loads((run/'native-time-v1/manifest.json').read_text(encoding='utf-8'))
    assert manifest['library_sha256'] == LIB_SHA256
    record = next(m for m in manifest['listings'] if m['address'] == 0x950FFE8)
    assert record['type_name'] == 'Torappu.FP' and record['name'] == 'op_Implicit'
    assert next(m for m in manifest['modules'] if m['image'] == record['image'])['name_binding'] == 'plain_native_name'
    code, spans = read_code(elf, record['address'], record['bytes'])
    assert len(code) == 40 and hashlib.sha256(code).hexdigest() == record['code_sha256']
    instructions = list(Cs(CS_ARCH_ARM64, CS_MODE_ARM).disasm(code, record['address']))
    assert [i.mnemonic for i in instructions] == ['mov', 'mov', 'fmov', 'fcvtzs', 'fmul', 'fmov', 'fcmp', 'mov', 'csel', 'ret']
    cpu = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
    page = record['address'] & ~0xFFF
    cpu.mem_map(page, 0x2000)
    cpu.mem_write(record['address'], code)
    cpu.mem_protect(page, 0x2000, UC_PROT_READ | UC_PROT_EXEC)
    stop = 0x10000
    cpu.mem_map(stop, 0x1000, UC_PROT_READ | UC_PROT_EXEC)
    seed = 171118
    rng = random.Random(seed)
    values = {rng.getrandbits(32) for _ in range(10000)}
    # Boundaries for every sign/exponent and representative mantissas, including
    # signalling/quiet NaNs, signed zero, subnormals, saturation and +inf override.
    values.update((sign << 31) | (exponent << 23) | fraction
                  for sign in (0, 1) for exponent in range(256)
                  for fraction in (0, 1, 0x3FFFFF, 0x400000, 0x7FFFFE, 0x7FFFFF))
    time_step = 0.03333330154418945
    step_bits = struct.unpack('<I', struct.pack('<f', time_step))[0]
    values.add(step_bits)
    for bits in sorted(values):
        cpu.reg_write(UC_ARM64_REG_S0, bits)
        cpu.reg_write(UC_ARM64_REG_FPCR, 0)
        cpu.reg_write(UC_ARM64_REG_LR, stop)
        cpu.emu_start(record['address'], stop, count=32)
        assert cpu.reg_read(UC_ARM64_REG_PC) == stop
        native = cpu.reg_read(UC_ARM64_REG_X0)
        expected = from_float32_bits(bits) & MASK64
        assert native == expected, {'input_bits': hex(bits), 'native': native, 'python': expected}
    report = {'verification_layer': 'frozen APK float32 conversion bytes in isolated ARM64 emulation',
              'game_runtime_validated': False, 'library_sha256': LIB_SHA256,
              'unicorn_version': unicorn.__version__, 'fpcr': 0, 'seed': seed,
              'method_id': record['id'], 'address': hex(record['address']),
              'code_sha256': record['code_sha256'], 'source_spans': spans,
              'cases': len(values), 'mismatches': 0,
              'serialized_time_step_example': {'float32_bits': hex(step_bits), 'float_value': time_step,
                                               'raw_fp': from_float32_bits(step_bits),
                                               'runtime_time_step_confirmed': False},
              'source_hashes': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                                for p in [ROOT/'arkengine/fixed.py', Path(__file__)]},
              'limits': ['Default ARM64 FPCR only; game FP environment not measured.',
                         'This is a numerical conversion test, not proof of actual runtime step or hotfix behavior.']}
    (run/'native-float-validation.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
