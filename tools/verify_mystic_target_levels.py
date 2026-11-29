"""Check target masks, both level tests, and extra projectile retention in CN V079."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import sys

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.mystic_storage import ENEMY_LEVEL_BITS, target_level_masks
from arkengine.opening_scene import PinnedTables
from tools.verify_mystic_rounding import DIGEST, LIB
from tools.v079_instructions import check_sites


def verify():
    base = LIB.parents[3]
    meta = bytearray((base / "extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat").read_bytes())
    digest = hashlib.sha256(meta).hexdigest()
    if digest != "cfb33cca91580e3aa19372b965fad93e184cb8e3bb3c2fef1a61c3100c89d0c0":
        raise ValueError("角色枚举的元数据版本不符")
    xor = bytes(i ^ 0x66 for i in range(256))
    meta[:4096] = meta[:4096].translate(xor)
    for i in range(4096, len(meta), 65536):
        meta[i:i+16384] = meta[i:i+16384].translate(xor)
    h = struct.unpack_from("<68I", meta)
    path = base / "native-index/symbols.sqlite"
    if hashlib.sha256(path.read_bytes()).hexdigest() != "279a4f003005d4f6ef5dc2d1af6c8be2689853f2aa05b2a08e307310fa39c2e9":
        raise ValueError("枚举字段索引版本不符")
    with sqlite3.connect(path.resolve().as_uri()+"?mode=ro", uri=True) as db:
        fields = {i: (typ, field) for i, typ, field in db.execute(
            "SELECT f.id,t.name,f.name FROM fields f JOIN types t ON f.type_id=t.id "
            "WHERE t.namespace='Torappu' AND t.name IN ('EnemyLevelType','EnemyLevelMask')")}
    enums = {"EnemyLevelType": {}, "EnemyLevelMask": {}}
    for index, _, offset in struct.iter_unpack("<III", memoryview(meta)[h[16]:h[16]+h[17]]):
        if index in fields:
            typ, field = fields[index]
            packed = meta[h[18]+offset]
            if packed & 0x81:
                raise ValueError("敌人等级常量超出本版本的小正整数编码")
            enums[typ][field] = packed >> 1
    for grade, bit in ENEMY_LEVEL_BITS.items():
        assert bit == enums["EnemyLevelMask"][grade] == 1 << enums["EnemyLevelType"][grade]
    assert enums["EnemyLevelMask"]["ELITE_AND_BOSS"] == 6
    image = LIB.read_bytes()
    assert hashlib.sha256(image).hexdigest() == DIGEST
    expected = {
        0x2a3cf74: "bl #0x2afbc98", 0x2a3cf7c: "ldr w19, [x0, #0x60]",
        0x2a3cf80: "ldr w23, [x20, #0x138]", 0x2a3cf9c: "lsl w9, w9, w19", 0x2a3cfa0: "tst w9, w23",
        0x2acd54c: "bl #0x2afbc98", 0x2acd554: "ldr w25, [x0, #0x60]",
        0x2acd558: "ldr w27, [x19, #0x94]", 0x2acd574: "lsl w10, w26, w25", 0x2acd580: "tst w10, w27",
        0x2faf8cc: "bl #0x2faba98", 0x2faf910: "bl #0x2faf5f0", 0x2faf914: "tbz w0, #0, #0x2fafb98",
        0x2fafa0c: "bl #0x2683f9c", 0x2fafb84: "ldr w8, [x20, #0x2b8]",
        0x2fafb90: "b.lt #0x2faf958", 0x2fafb94: "str wzr, [x20, #0x2b8]",
    }
    dec = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    for address, asm in expected.items():
        ins, = dec.disasm(image[address:address+4], address)
        if ins.mnemonic + " " + ins.op_str != asm:
            raise ValueError(f"索敌或额外发射分支不符 {address:#x}")
    tables = PinnedTables()
    masks = target_level_masks(tables, "char_4046_ebnhlz")
    assert masks["status"] == "target_level_masks"
    # The managed object starts zeroed. The constructor writes attributes and
    # defaults at +0x28,+0x30,+0x50,+0x5c,+0x80, leaving the grade at +0x60.
    base_grade = check_sites(image, {
        "instantiate_and_apply_rows_through_level": {
            0x43fc27c:"bl #0x243bb10", 0x43fc290:"bl #0x43fc41c", 0x43fc2d4:"cmp w8, w19",
            0x43fc2d8:"b.gt #0x43fc344", 0x43fc2f8:"bl #0x43fc4f0", 0x43fc574:"bl #0x43fc7a8"},
        "runtime_constructor_and_grade": {
            0x43fc438:"mov x19, x0", 0x43fc480:"mov x21, x19", 0x43fc484:"str x20, [x21, #0x28]!",
            0x43fc4a4:"str w8, [x21, #8]", 0x43fc4a8:"str x9, [x21, #0x28]",
            0x43fc4ac:"str w10, [x21, #0x34]", 0x43fc4c4:"mov x0, x19", 0x43fc4c8:"str x20, [x0, #0x80]!",
            0x4402144:"ldr w8, [x0, #0x60]", 0x4402148:"cmp w8, #2"},
        "skip_undefined_or_apply_value": {
            0x43fca0c:"bl #0x8ea9c34", 0x43fca10:"tbz w0, #0, #0x43fcbf4",
            0x43fcbd8:"bl #0x8ea9b64", 0x43fcbf0:"bl #0x8ffa6e0", 0x43fcbf8:"add w26, w26, #1"}
    }, {0x43f8000:0x30000})
    return dict(metadata_sha256=digest, native_sha256=DIGEST, enums=enums, selectors=masks,
                undefined_base_level=dict(value="NORMAL", enum_value=enums["EnemyLevelType"]["NORMAL"],
                                          native_sites=base_grade),
                prefab_sources={k: v for k, v in tables.source.items() if k.startswith(("extra_", "main_selector_"))},
                instructions={hex(k): v for k, v in expected.items()},
                outcome="普通储能弹先走基类发射。额外校验失败时直接跳到退出路径，跳过额外发射循环和额外计数清零。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = json.dumps(verify(), ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(result, encoding="utf8")
    else:
        print(result, end="")
