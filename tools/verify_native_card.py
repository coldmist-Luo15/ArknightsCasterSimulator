"""Execute native DEFAULT card-draw branches with explicit runtime stubs."""
import hashlib
import json
import struct
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn import arm64_const as reg

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.cards import TokenCard, TokenCardRules
from arkengine.frames import FrameLoop, Phase
from verify_wang_queues import NativeCheck
from disassemble_battle import Elf

RUN = ROOT/'runs/2026-11-17-H9-6-independent'


def main():
    elf = Elf((RUN/'apk-native/extracted/lib/arm64-v8a/libil2cpp.so').read_bytes())
    n = NativeCheck(elf)
    n.code(0x2645920, 0x2645AA0)
    n.write(0xCE8D4B1, b'\1')
    n.q(0xC669680, 0x220000)
    n.q(0x220000, 0x224000)
    n.q(0x2240B8, 0x221000)
    n.q(0xC6776D0, 0x222000)
    n.q(0x230000, 0x223000)
    n.q(0x223180, 0x100100)  # isInfinity virtual getter: false
    n.q(0x2231F0, 0x100104)  # cardPolicy virtual getter: DEFAULT (0)
    n.q(0x230010, 0x250000)
    n.q(0x230030, 0x240000)
    state = {}
    for address in [0x264A754, 0x2649900, 0x3D2402C, 0x2647BF0]:
        n.map(address, 4)

    def hook(cpu, pc, size, data):
        if pc in (0x100100, 0x100104):
            n.returned(0)
        elif pc == 0x264A754:
            n.returned(state['available'])
        elif pc == 0x2649900:
            state['card_state'] = n.get(1)
            n.returned()
        elif pc == 0x3D2402C:
            assert n.get(0) == 0x240000 and n.get(2) == 1
            state['remaining'] = n.get(1) >> 32
            n.returned()
        elif pc == 0x2647BF0:
            state['drawn'] += 1
            n.returned()

    n.cpu.hook_add(UC_HOOK_CODE, hook)
    cases = 0
    for stock in range(1, 9):
        for cooldown in (1, 4, 30, 60, 150):
            for remaining in (0, 1, 20):
                state.clear()
                state.update(available=int(remaining == 0), remaining=remaining,
                             card_state=1 if remaining == 0 else 3, drawn=0)
                n.write(0x230018, struct.pack('<i', stock))
                n.q(0x2301B0, cooldown << 32)
                n.cpu.reg_write(reg.UC_ARM64_REG_SP, 0x2FF000)
                n.cpu.reg_write(reg.UC_ARM64_REG_LR, 0x100000)
                n.put(0, 0x230000)
                for i in range(1, 5):
                    n.put(i, 0)
                n.cpu.emu_start(0x2645920, 0x100000, count=1000)
                native_stock = struct.unpack('<i', n.cpu.mem_read(0x230018, 4))[0]
                loop = FrameLoop()
                card = TokenCard(TokenCardRules(2, cooldown, 8, 7), stock=stock, host_alive=True)
                # Card tick precedes INPUT. Preserve this case's input-phase timer.
                card.remaining_frames = remaining + 1 if remaining else 0
                loop.register(Phase.DECK, card.tick)
                loop.register(Phase.INPUT, lambda loop: card.manual_deploy(
                    loop, unit_id='test', available_cost=2,
                    check_placement=lambda: True, spawn=lambda: True))
                loop.step()
                assert (native_stock, state['remaining'], bool(n.get(0)), state['drawn']) == (
                    card.stock, card.remaining_frames, bool(card.active), len(card.active))
                assert state['card_state'] == 3
                cases += 1
    output = {'verification_layer': 'native Card.Draw branch with controlled runtime dependencies',
              'cases': cases, 'mismatches': 0, 'native_code': n.sources,
              'source_sha256': hashlib.sha256((ROOT/'arkengine/cards.py').read_bytes()).hexdigest(),
              'limitations': ['Availability, default policy, finite stock and timer reset are explicit stubs.',
                             'Does not validate spawn, target legality, full card buffs or actual game playback.']}
    (RUN/'native-card-validation.json').write_text(json.dumps(output, indent=2), 'utf-8')
    print(json.dumps({'cases': cases, 'mismatches': 0}))


if __name__ == '__main__':
    main()
