"""Execute frozen queue-transition/sort bytes with explicit managed-runtime stubs.

This tests queue behavior only; ability outcomes and collection accessors are
controlled inputs, not a complete game runtime.
"""
import hashlib
import json
from pathlib import Path
import random
import struct
import sys

from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, UC_HOOK_CODE
from unicorn import arm64_const as reg

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.wang import BuildRequest, BuildResult, apply_build_result
from disassemble_battle import Elf, LIB_SHA256
from native_code_view import read_code

RUN = ROOT/'runs/2026-11-17-H9-6-independent'


class NativeCheck:
    def __init__(self, elf):
        self.elf = elf
        self.cpu = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
        self.pages = set()
        self.sources = []
        self.map(0x200000, 0x100000)
        self.map(0x100000, 0x1000)
        self.write(0x2FF000, b'\0'*4096)

    def map(self, address, length):
        for page in range(address & ~4095, (address+length+4095) & ~4095, 4096):
            if page not in self.pages:
                self.cpu.mem_map(page, 4096)
                self.pages.add(page)

    def write(self, address, data):
        self.map(address, len(data))
        self.cpu.mem_write(address, data)

    def q(self, address, value):
        self.write(address, struct.pack('<Q', value & ((1 << 64)-1)))

    def code(self, start, end):
        data, spans = read_code(self.elf, start, end-start)
        self.write(start, data)
        self.sources.append({'start': hex(start), 'end_exclusive': hex(end),
                             'sha256': hashlib.sha256(data).hexdigest(), 'source_spans': spans})

    def get(self, index):
        return self.cpu.reg_read(getattr(reg, 'UC_ARM64_REG_X'+str(index)))

    def put(self, index, value):
        self.cpu.reg_write(getattr(reg, 'UC_ARM64_REG_X'+str(index)), value & ((1 << 64)-1))

    def returned(self, value=None):
        if value is not None:
            self.put(0, value)
        self.cpu.reg_write(reg.UC_ARM64_REG_PC, self.cpu.reg_read(reg.UC_ARM64_REG_LR))


def transitions(elf, rng):
    n = NativeCheck(elf)
    n.code(0x2793AB8, 0x2793BAC)
    n.code(0x9510E6C, 0x9510E74)
    n.code(0x9510114, 0x951011C)
    for target in (0x71BA37C, 0x7AF6340, 0x2F1D680):
        n.map(target, 4)
    # Class initialization is already complete; collection method metadata is
    # an opaque argument to a stub, not interpreted as a real IL2CPP object.
    n.q(0x220000, 0x221000)
    n.write(0x2210E0, struct.pack('<I', 1))
    n.q(0xC627C88, 0x222000)
    n.q(0xC637A48, 0x222000)
    state = {}

    def hook(cpu, pc, size, data):
        if pc == 0x71BA37C:
            state['removed'] = True
            n.returned()
        elif pc == 0x7AF6340:
            n.returned(0x250000)
        elif pc == 0x2F1D680:
            state['cancelled'] = True
            n.returned()

    n.cpu.hook_add(UC_HOOK_CODE, hook)
    cases = [(due, count, free, outcome, delay)
             for due in (0, 4, 300, 4059) for count in (0, 1, 3, 8)
             for free in (False, True) for outcome in BuildResult for delay in (0, 4, 30)]
    cases += [(rng.randrange(100000), rng.randrange(10), bool(rng.randrange(2)),
               rng.choice(list(BuildResult)), rng.randrange(31)) for _ in range(3000)]
    for due, count, free, outcome, delay in cases:
        request = BuildRequest('test', (0, 0), due, count, free)
        expected_keep = apply_build_result(request, outcome, delay)
        n.write(0x230018, struct.pack('<q', due << 32))
        n.write(0x230030, struct.pack('<iB', count, free))
        n.write(0x240040, struct.pack('<I', delay))
        n.cpu.reg_write(reg.UC_ARM64_REG_SP, 0x2FF000)
        n.write(0x2FF018, bytes([outcome == BuildResult.CANCEL, 0, 0, 0, 0]))
        n.put(0, outcome == BuildResult.SUCCESS)
        n.put(19, 0x240000)
        n.put(21, 0x260000)
        n.put(22, 0)
        n.put(23, 0x230000)
        n.put(24, 0x230020)
        n.put(28, 0x220000)
        state.update(removed=False, cancelled=False)
        start = 0x2793B14 if outcome == BuildResult.OWNER_GONE else 0x2793AB8
        n.cpu.emu_start(start, 0x2793BA8, count=200)
        assert n.cpu.reg_read(reg.UC_ARM64_REG_PC) == 0x2793BA8
        observed = (struct.unpack('<q', n.cpu.mem_read(0x230018, 8))[0] >> 32,
                    struct.unpack('<i', n.cpu.mem_read(0x230030, 4))[0],
                    bool(n.cpu.mem_read(0x230034, 1)[0]), not state['removed'], state['cancelled'])
        expected = (request.due_frame, request.extra_count, request.is_free,
                    expected_keep, outcome == BuildResult.CANCEL)
        assert observed == expected, (due, count, free, outcome, delay, observed, expected)
    return {'cases': len(cases), 'mismatches': 0, 'code': n.sources,
            'stubs': ['List.RemoveAt', 'valid controller reference resolution', 'RemoveBuildRequest'],
            'entry': 'Post-BuildStone result branch; due checks, target selection and resource consumption excluded.'}


def stable_sort(elf, rng):
    n = NativeCheck(elf)
    n.code(0x63BEF20, 0x63BF40C)
    n.map(0x23C9000, 4096)
    # Runtime interface dispatch exposes only Count/GetItem/SetItem.
    n.q(0x220000, 0x221000)  # list -> class
    n.q(0x230038, 0x231000)  # method -> generic context
    n.q(0x231000, 0x232000)  # Count interface
    n.q(0x231010, 0x233000)  # Item interface
    n.q(0x231028, 0x234000)  # comparison delegate metadata
    n.q(0x234020, 1)
    n.write(0x232136, b'\1')
    n.write(0x233136, b'\1')
    n.q(0xC6776D0, 0x235000)
    n.q(0x240018, 0x100400)  # comparison delegate entry
    for address, target in ((0x250000, 0x100100), (0x250010, 0x100200), (0x250020, 0x100300)):
        n.q(address, target)
    state = {}

    def hook(cpu, pc, size, data):
        if pc == 0x23C9BEC:
            iface, slot = n.get(1), n.get(2)
            assert (iface, slot) in ((0x232000, 0), (0x233000, 0), (0x233000, 1))
            n.returned(0x250000 if iface == 0x232000 else 0x250010+slot*16)
        elif pc == 0x100100:
            n.returned(len(state['items']))
        elif pc == 0x100200:
            n.returned(state['items'][n.get(1)])
        elif pc == 0x100300:
            state['items'][n.get(1)] = n.get(2)
            n.returned()
        elif pc == 0x100400:
            left, right = state['keys'][n.get(1)], state['keys'][n.get(2)]
            n.returned((right > left)-(right < left))

    n.cpu.hook_add(UC_HOOK_CODE, hook)
    cases = [[], [1], [4, 4, 4], [4, 3, 2, 1], [1, 2, 3, 4]]
    cases += [[rng.randrange(6) for _ in range(rng.randrange(25))] for _ in range(200)]
    for values in cases:
        state['keys'] = dict(enumerate(values, 1))
        state['items'] = list(state['keys'])
        expected = sorted(state['items'], key=state['keys'].__getitem__, reverse=True)
        n.put(0, 0x220000)
        n.put(1, 0x240000)
        n.put(2, -1)
        n.put(3, 0x230000)
        n.cpu.reg_write(reg.UC_ARM64_REG_SP, 0x2FF000)
        n.cpu.reg_write(reg.UC_ARM64_REG_LR, 0x100000)
        n.cpu.emu_start(0x63BEF20, 0x100000, count=200000)
        assert n.cpu.reg_read(reg.UC_ARM64_REG_PC) == 0x100000, 'Sort did not return'
        assert state['items'] == expected, (values, state['items'], expected)
    return {'cases': len(cases), 'mismatches': 0, 'code': n.sources,
            'stubs': ['managed collection count/index access', 'descending deadline comparison', 'runtime interface dispatch'],
            'entry': 'Full sort helper directly called by Wang queue methods; managed accessors are controlled stubs.'}


def main():
    elf = Elf((RUN/'apk-native/extracted/lib/arm64-v8a/libil2cpp.so').read_bytes())
    seed = 171119
    rng = random.Random(seed)
    report = {'library_sha256': LIB_SHA256, 'seed': seed,
              'verification_layer': 'native queue branches and sort helper with controlled runtime stubs',
              'game_runtime_validated': False, 'build_transitions': transitions(elf, rng),
              'stable_sort': stable_sort(elf, rng),
              'limits': ['Does not execute complete OnTick or the BuildStone/explosion abilities.',
                         'Does not validate targeting, placement, damage, map allocation order or hotfix behavior.'],
              'source_hashes': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                                for p in [ROOT/'arkengine/wang.py', Path(__file__)]}}
    (RUN/'native-wang-queue-validation.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({k: {'cases': report[k]['cases'], 'mismatches': report[k]['mismatches']}
                      for k in ('build_transitions', 'stable_sort')}))


if __name__ == '__main__':
    main()
