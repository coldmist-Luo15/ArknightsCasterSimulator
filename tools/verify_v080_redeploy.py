"""Run a visible ordinary card's cooldown transitions in the CN 2.8.01 ARM64 code."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
from zipfile import ZipFile

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM
from unicorn import arm64_const as reg

from arkengine.deployment import redeploy_frames
from tools.package_v080 import V080PackageTables


LIBRARY = "lib/arm64-v8a/libil2cpp.so"
SHA256 = "5fc9093352c4d1aa83c8183a374360cdad7a38270ec4ab8455e4abbf72789c34"
METADATA = "assets/bin/Data/Managed/Metadata/global-metadata.dat"
METADATA_SHA256 = "bec7733070d3c621fe90723d5c5d44eb47199e69323323d04d1b4ae9070d22fd"
# Card state changes, the one-argument PeriodicTimer.Update and its FP operations.
CODE = (
    (0x278979C, 0x2789860), (0x278C2D0, 0x278C3B4), (0x278D2DC, 0x278D35C),
    (0x278F078, 0x278F184), (0x279BE8C, 0x279BEF4), (0x3E6EBD4, 0x3E6ED00),
    (0x3E6EF8C, 0x3E6F050), (0x99EDD40, 0x99EDD68), (0x99EDF04, 0x99EDF0C),
    (0x99EECAC, 0x99EECB8), (0x99EF0A4, 0x99EF0AC), (0x99F10DC, 0x99F1140),
)


def verify():
    tables = V080PackageTables()
    dt = tables.fixed_timestep()
    with ZipFile(tables.player_archive) as apk:
        library = apk.read(LIBRARY)
        if sha256(library).hexdigest() != SHA256 or sha256(apk.read(METADATA)).hexdigest() != METADATA_SHA256:
            raise ValueError("V080 ARM64 原生库或方法元数据哈希不符")

    # These code ranges all belong to the first executable PT_LOAD at file offset = VA.
    phoff, = struct.unpack_from("<Q", library, 32)
    typ, flags, offset, va, _, size, _, _ = struct.unpack_from("<II6Q", library, phoff)
    assert (typ, flags, offset, va) == (1, 5, 0, 0) and max(b for _, b in CODE) <= size
    # BL sites identify the timestep source, actual battle phase order and spawn gate.
    calls = {
        0x99DD50C: 0x9C9B800,  # GlobalConsts reads Unity Time.fixedDeltaTime
        0x99DD52C: 0x99EDD40,  # float -> FP
        0x26D9374: 0x26CF6E4,  # BattleController.OnTick reads deltaPlayTimeFP
        0x26D9560: 0x2789354,  # Deck.OnFixedUpdate, before the input queue
        0x26D9618: 0x26EAD3C,  # _UpdatePlayerOrReplayInput
        0x2789454: 0x278965C,  # Deck -> Card.OnTick
        0x278F0C0: 0x3E6EC4C,  # Card.OnRecycle -> PeriodicTimer.Reset(period, true)
        0x278D534: 0x278D278,  # readyToSpawn -> isAvailable
    }
    for address, target in calls.items():
        word, = struct.unpack_from("<I", library, address)
        disp = ((word & 0x3FFFFFF) ^ 0x2000000) - 0x2000000
        assert word >> 26 == 37 and address + 4 * disp == target, hex(address)

    # Audit the synchronous withdrawal callbacks and default clock binding. For
    # the two listed V080 slices the physical offset differs from the method VA.
    dispatch = {
        0x26DD068: "ldr x6, [x8, #0xfd0]",  # Character.Withdraw
        0x26DD070: "mov w3, #1", 0x26DD084: "br x6",  # manual withdrawal
        0x2B608FC: "csel w22, w10, w9, ne",  # manual reason 4
        0x2B60918: "ldr x9, [x8, #0x890]", 0x2B60920: "blr x9",  # Character.FinishMe
        0x2B64C20: "b #0x27be374",  # Entity.FinishMe
        0x27BE450: "ldr x9, [x8, #0x8f0]", 0x27BE458: "blr x9",  # Character.OnFinish
        0x2B6A4F4: "b #0x26e6c08",  # BattleController.OnCharacterFinished
        0x26E6D54: "bl #0x2b5a788", 0x26E6D64: "bl #0x278715c",  # Deck.RecycleCard(cardUid)
        0x2787220: "ldr x9, [x8, #0x2d0]", 0x2787228: "blr x9",  # Card.OnRecycle, slot 25
        0x99DD53C: "str x0, [x9, #0x40]",  # GlobalConsts.FIXED_DELTA_TIME_FP
        0x26E45FC: "ldr x20, [x8, #0x40]", 0x26E4610: "str x20, [x8, #0x48]",
        0x26CF75C: "ldr x0, [x9, #0x48]",  # BattleController.get_deltaPlayTimeFP
    }
    source_offsets = {0x26E6D54: 0x26B6D54, 0x26E6D64: 0x26B6D64,
                      0x2787220: 0x2797220, 0x2787228: 0x2797228}
    decoder = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    for address, instruction in dispatch.items():
        offset = source_offsets.get(address, address)
        raw = library[offset:offset + 4]
        if offset != address:
            raw = bytes(b ^ 0x9B for b in raw)
        line, = decoder.disasm(raw, address)
        assert f"{line.mnemonic} {line.op_str}" == instruction, hex(address)

    cpu = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
    pages = set()

    def write(address, data):
        for page in range(address & ~4095, (address + len(data) + 4095) & ~4095, 4096):
            if page not in pages:
                cpu.mem_map(page, 4096)
                pages.add(page)
        cpu.mem_write(address, data)

    def pointer(address, value):
        write(address, struct.pack("<Q", value))

    def run(start, end):
        cpu.reg_write(reg.UC_ARM64_REG_SP, 0x10FF00)
        cpu.reg_write(reg.UC_ARM64_REG_LR, stop)
        cpu.emu_start(start, end, count=600)
        assert cpu.reg_read(reg.UC_ARM64_REG_PC) == end, hex(start)

    for start, end in CODE:
        write(start, library[start:end])
    card, timer, card_type, timer_type = 0x100000, 0x101000, 0x102000, 0x103000
    type_cell, klass, statics, debug_flag, stop = 0x104000, 0x105000, 0x106000, 0x107000, 0x108000
    write(0x10F000, bytes(4096))
    write(stop, bytes(4))
    write(statics, bytes(4096))  # default game code; override delegates absent
    write(debug_flag, bytes(1))
    pointer(type_cell, klass)
    pointer(klass + 0xB8, statics)
    write(klass + 0xE0, b"\x01")
    for slot in (0xCCC36B0, 0xCD7BEF8, 0xCCB1E48, 0xCC52650):
        pointer(slot, type_cell)
    pointer(0xCCD1D58, debug_flag)
    for initialized in (0xD5277A3, 0xD5277A4, 0xD527872, 0xD537D47, 0xD537D48, 0xD537D4D, 0xD55B37E):
        write(initialized, b"\x01")
    pointer(card, card_type)
    pointer(card + 0x30, timer)
    pointer(timer, timer_type)
    pointer(card_type + 0x1F0, 0x279BE8C)   # CharacterCard.get_cardPolicy, slot 11
    pointer(timer_type + 0x190, 0x3E6EF8C)  # PeriodicTimer.Update(FP), slot 5

    cpu.reg_write(reg.UC_ARM64_REG_S0, int.from_bytes(struct.pack("<f", dt), "little"))
    run(0x99EDD40, stop)
    step = cpu.reg_read(reg.UC_ARM64_REG_X0)
    results = []
    for seconds in (70, 122.5, dt * 2, 0):
        raw = int(seconds * 2**32)
        pointer(card + 0x1D0, raw)
        write(card + 0x1C0, struct.pack("<I", 2))  # IN_FIELD
        cpu.reg_write(reg.UC_ARM64_REG_X19, card)
        run(0x278F078, 0x278F184)  # OnRecycle through the cooldown reset, before notifications
        expected = redeploy_frames(raw, step)
        first_available = None
        frames = []
        for frame in range(expected + 2):
            if frame:
                cpu.reg_write(reg.UC_ARM64_REG_X19, card)
                cpu.reg_write(reg.UC_ARM64_REG_X20, step)
                run(0x278979C, 0x2789860)  # OnTick through the state change, before buff processing
            cpu.reg_write(reg.UC_ARM64_REG_X19, card)
            run(0x278D2DC, 0x278D35C)  # isAvailable after confirming the card is visible
            available = bool(cpu.reg_read(reg.UC_ARM64_REG_X0))
            if available and first_available is None:
                first_available = frame
            state, = struct.unpack("<I", cpu.mem_read(card + 0x1C0, 4))
            remaining, = struct.unpack("<q", cpu.mem_read(timer + 0x18, 8))
            assert available == (frame >= expected) and state == (1 if available else 3), (seconds, frame)
            assert remaining == max(0, raw - frame * step), (seconds, frame, remaining)
            if frame in (0, 1, expected - 2, expected - 1, expected, expected + 1):
                frames.append(dict(frame=frame, remaining_q32=remaining, state=state, available=available))
        results.append(dict(respawn_seconds=seconds, first_available_frame=first_available, frames=frames))
    return dict(client="zh_CN Android 2.8.01 / V080", library_sha256=SHA256, metadata_sha256=METADATA_SHA256,
                time_manager=tables.source["time_manager"], timestep_seconds=dt, timestep_q32=step,
                frame_zero="successful manual withdrawal after this frame's deck update",
                scope="visible ordinary card, normal battle timestep, no card modifiers or Lua overrides",
                native_calls={hex(k): hex(v) for k, v in calls.items()},
                withdrawal_and_clock={hex(k): v for k, v in dispatch.items()}, cases=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    output = parser.parse_args().output
    payload = json.dumps(verify(), ensure_ascii=False, indent=2) + "\n"
    if output:
        output.write_text(payload, encoding="utf-8")
    else:
        print(payload, end="")
