"""Check CN V079 natural deployment cost on the ordinary, non-hotfix code path."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.v079_instructions import check_sites
from verify_mystic_rounding import DIGEST, LIB
from verify_skill_recovery import verify as exercise_timer


def verify():
    image = LIB.read_bytes()
    if hashlib.sha256(image).hexdigest() != DIGEST:
        raise ValueError("V079 原生库哈希不符")
    base = ROOT / "runs/2026-11-18-cn2791-base-index"
    metadata = (base / "extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat").read_bytes()
    metadata_hash = hashlib.sha256(metadata).hexdigest()
    if metadata_hash != "cfb33cca91580e3aa19372b965fad93e184cb8e3bb3c2fef1a61c3100c89d0c0":
        raise ValueError("V079 元数据哈希不符")
    db = sqlite3.connect((base / "native-index/symbols.sqlite").as_uri() + "?mode=ro", uri=True)
    # Contiguous Assembly-CSharp method pointer array in this image. Both ends of
    # the span are independently anchored by direct calls in the instruction groups.
    pointers = {}
    methods = [
        ("BattleCostManager", "get_isCostLocked", 0x26a8d44), ("BattleCostManager", "GetCost", 0x26a9018),
        ("BattleCostManager", "GetMaxCost", 0x26a9150), ("BattleCostManager", "SetCost", 0x26a92e4),
        ("BattleCostManager", "GetCostTimer", 0x26a9d94),
        ("BattleCostManager", "GetNegativeRecoveryMultiplier", 0x26aa2e8),
        ("BattleCostManager", "UpdateCost", 0x26aab28), ("BattleCostManager", "InitCostForSide", 0x26aacec),
        ("PeriodicTimer", "get_isValid", 0x3e38244), ("PeriodicTimer", "Reset", 0x3e385a4),
        ("PrecisePeriodicTimer", ".ctor", 0x3e38bc8), ("PrecisePeriodicTimer", "get_isReady", 0x3e38b30),
        ("PrecisePeriodicTimer", "Update", 0x3e38c2c), ("PrecisePeriodicTimer", "Next", 0x3e38cc4),
    ]
    for owner, name, body in methods:
        rows = db.execute("SELECT m.id,m.token,m.source_offset FROM methods m JOIN types t "
                          "ON m.type_id=t.id WHERE t.name=? AND m.name=?", (owner, name))
        for mid, token, offset in rows:
            pointer = 0xcd53918 + 8 * (mid - 65900)
            if struct.unpack_from("<Q", image, pointer)[0] != body:
                continue
            decoded = bytes(b ^ (0x66 if at < 4096 or (at-4096) % 65536 < 16384 else 0)
                            for at, b in enumerate(metadata[offset:offset+32], offset))
            row = struct.unpack("<6I4H", decoded)
            if row[5] != token:
                raise ValueError("方法 token 不符")
            key = f"{owner}.{name}"
            entry = dict(token=hex(token), method_id=mid, native_pointer_file_offset=hex(pointer), body=hex(body))
            if owner == "PrecisePeriodicTimer" and name != ".ctor":
                slot = row[8]
                if slot != {"get_isReady": 4, "Update": 5, "Next": 7}[name]:
                    raise ValueError("虚表槽位不符")
                entry.update(virtual_slot=slot, klass_offset=hex(0x140 + slot * 16))
            pointers[key] = entry
            break
        else:
            raise ValueError(f"未能核对 {owner}.{name} {body:#x}")
    db.close()
    groups = {
        "ordinary_tick_and_early_returns": {
            0x267e1d4: "bl #0x26aab28", 0x267e300: "bl #0x268f258",
            0x26aabb8: "bl #0x26a8d44", 0x26a8d9c: "ldr w8, [x19, #0x3c]",
            0x26a8da8: "cset w0, ne", 0x26aabbc: "tbnz w0, #0, #0x26aacd0",
            0x26aabc8: "bl #0x26a9018", 0x26aabcc: "mov w23, w0", 0x26aabd8: "bl #0x26a9150",
            0x26aabdc: "cmp w23, w0", 0x26aabe0: "b.ge #0x26aacd0",
            0x26aabec: "bl #0x26a9d94", 0x26aabfc: "bl #0x3e38244",
            0x26aac00: "tbz w0, #0, #0x26aacd0", 0x26aace4: "ret",
        },
        "negative_cost_delta": {
            0x26aac04: "tbz w23, #0x1f, #0x26aac44", 0x26aac10: "ldr s8, [x20, #0x40]",
            0x26aa340: "ldr s0, [x19, #0x40]", 0x26aac2c: "bl #0x98a6c6c",
            0x98a6c78: "fcvtzs x9, s0, #0x20", 0x26aac34: "mov x0, x22",
            0x26aac3c: "bl #0x98a6ee4", 0x26aac40: "mov x22, x0",
        },
        "virtual_update_ready_next_loop": {
            0x26aac64: "mov x1, x22", 0x26aac68: "ldp x9, x2, [x8, #0x190]", 0x26aac6c: "blr x9",
            0x26aac70: "add w22, w23, #1", 0x26aac8c: "ldp x9, x1, [x8, #0x180]",
            0x26aac90: "blr x9", 0x26aac94: "tbz w0, #0, #0x26aacd0",
            0x26aaca4: "bl #0x26a92e4", 0x26aacc0: "ldp x9, x1, [x8, #0x1b0]",
            0x26aacc4: "blr x9", 0x26aacc8: "add w22, w22, #1", 0x26aaccc: "b #0x26aac74",
        },
        "side_timer_constructor_dictionary_reset": {
            0x26aaf24: "ldr x21, [x19, #0x28]", 0x26aaf28: "bl #0x243bb10", 0x26aaf34: "mov x22, x0",
            0x26aaf38: "bl #0x3e38bc8", 0x26aaf4c: "mov w1, w20", 0x26aaf50: "mov x2, x22",
            0x26aaf58: "bl #0x7054fa4", 0x26aaf60: "str s8, [x19, #0x18]", 0x26aaf80: "bl #0x7054f00",
            0x26aafa8: "bl #0x98a6c6c", 0x26aafb0: "mov x1, x0", 0x26aafb4: "mov w2, #1",
            0x26aafc0: "bl #0x3e385a4", 0x26a9e08: "ldr x0, [x20, #0x28]",
            0x26a9e2c: "b #0x7054f00",
        },
    }
    evidence = check_sites(image, groups, {0x26a8000: -0x30000})
    # This fixture executes these same three single-period method bodies on ARM64,
    # including strict readiness and carry. The cost manager calls Next in a loop.
    timer = exercise_timer(buff_trigger=True)
    return dict(build="国服 2.7.91 V079", native_sha256=DIGEST, metadata_sha256=metadata_hash,
                method_bindings=pointers, instructions=evidence, timer_arm64_cases=timer["checks"],
                tick_q32=timer["step_q32"], ready_epsilon_q32=timer["epsilon_q32"],
                conclusions=["锁费或当前费用大于等于上限时，在更新计时器前返回；保留计时器余量。",
                             "费用为负时先将本帧步长乘负费回复倍率；再更新精确计时器一次。",
                             "每次就绪请求余额加一并 Next，直到不再就绪；InitCostForSide 按阵营构造相同类型并以所给周期 Reset。"],
                scope="费用管理器普通非热修分支经静态指令和同版方法槽位验证；ARM64 用例执行计时器体，未执行完整战斗管理器。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    data = json.dumps(verify(), indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.write_text(data, encoding="utf8")
    else:
        print(data, end="")
