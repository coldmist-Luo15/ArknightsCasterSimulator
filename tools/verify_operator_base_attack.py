"""Pin the CN V079 intermediate-level integer ATK write and replay both midpoint directions."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import sys

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from arkengine.fixed import ONE
from arkengine.lin_active import LIN, lin_s3_profile
from arkengine.mystic_damage import ordinary_damage_inputs
from arkengine.opening_cards import resolve_card
from arkengine.opening_replay import run_opening
from arkengine.opening_scene import PinnedTables, load_opening_scene
from tools.verify_mystic_rounding import DIGEST, LIB


def verify():
    native = LIB.read_bytes()
    assert hashlib.sha256(native).hexdigest() == DIGEST
    code = {0x43f5320:"sub w10, w20, w8",0x43f5324:"sub w8, w9, w8",0x43f5338:"fdiv s0, s0, s1",
            0x43f5378:"b #0x431b4c0",0x431b674:"fsub s0, s0, s9",0x431b678:"fmul s0, s0, s8",
            0x431b67c:"fadd s9, s9, s0",0x431b68c:"bl #0x431af00",
            0x431b030:"tbz w0, #0, #0x431b07c",0x431b100:"fmov d1, #0.50000000",
            0x431b108:"b.ne #0x431b208",0x431b11c:"tst x8, #1",0x431b120:"fcsel d8, d0, d1, eq",
            0x431b208:"fadd d0, d9, d1",0x431b20c:"frintm d8, d0",0x431b228:"fcvtzs w9, d8"}
    cs = Cs(CS_ARCH_ARM64,CS_MODE_ARM)
    for address,expected in code.items():
        if 0x4318000 <= address < 0x431c000:
            word = bytes(b^0x18 for b in native[address-0x30000:address-0x30000+4])
        else:
            word = native[address:address+4]
        ins, = cs.disasm(word,address)
        assert ins.mnemonic+" "+ins.op_str == expected
    root = ROOT / "runs/2026-11-18-cn2791-base-index"
    metadata = bytearray((root / "extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat").read_bytes())
    assert hashlib.sha256(metadata).hexdigest() == "cfb33cca91580e3aa19372b965fad93e184cb8e3bb3c2fef1a61c3100c89d0c0"
    xor = bytes(n^0x66 for n in range(256))
    metadata[:4096] = metadata[:4096].translate(xor)
    for start in range(4096,len(metadata),65536):
        metadata[start:start+16384] = metadata[start:start+16384].translate(xor)
    def ptr(address):
        return struct.unpack_from("<Q",native,address-4096)[0]
    with sqlite3.connect((root/"native-index/symbols.sqlite").resolve().as_uri()+"?mode=ro",uri=True) as db:
        (owner,), = db.execute("select id from types where namespace='CodeStage.AntiCheat.ObscuredTypes' and name='ObscuredInt'")
        fields = db.execute("select f.source_offset from fields f join types t on t.id=f.type_id where "
                            "t.name='AttributesData' and t.namespace='Torappu' and f.name in ('atk','def')").fetchall()
    branch = (ptr(ptr(0xcaebea8))&0x1fffffff)>>1
    assert len(fields)==2
    for field, in fields:
        index, = struct.unpack_from("<I",metadata,field+4)
        assert ptr(ptr(0xc93ef38+8*index)) == owner == ptr(ptr(0xc93ef38+8*branch))
    tables = PinnedTables()
    cases = []
    request = json.loads((ROOT/"runs/2026-11-19-caster-runtime/S3-6-splash.json").read_bytes())["cases"][1]["request"]
    for level,half_before_round,expected in ((10,474.5,474),(28,517.5,518)):
        request["squad"][0]["level"] = level
        result = run_opening(request,tables=tables)
        assert result["volley_damage"]["attack_q32"] == (expected+60)*ONE and result["caster_repeat"]["stop"] == "second_impact"
        cases.append(dict(operator="char_121_lava",elite=1,level=level,lerp=half_before_round,base_attack=expected,
                          first_impact=result["volley_damage"]["scenarios"][0]["impact_frame"],attack_with_trust=expected+60))
    request = json.loads((ROOT/"runs/2026-11-19-mode-replay/two-operators-request.json").read_bytes())
    enemy = load_opening_scene(tables=tables,stage_id=request["stage_id"]).enemies["enemy_1353_esabr_2"]
    for config in request["squad"]:
        if config["operator_id"] not in (LIN,"char_4046_ebnhlz"):
            continue
        card = resolve_card(tables,**dict(config,level=65))
        if card["operator_id"] == LIN:
            actual = lin_s3_profile(tables,card)["attack_inputs"]["base"]
            assert actual == 816
        else:
            actual = ordinary_damage_inputs(tables,card,enemy)["attack_terms"]["level"]
            assert actual == 1325
        cases.append(dict(operator=card["operator_id"],elite=2,level=65,base_attack=actual))
    return dict(native_sha256=DIGEST,field="Torappu.AttributesData.atk",field_type="ObscuredInt",
                native_instructions={hex(k):v for k,v in code.items()},cases=cases)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path)
    path = parser.parse_args().output
    payload = json.dumps(verify(),ensure_ascii=False,indent=2)+"\n"
    if path:
        path.write_text(payload,encoding="utf-8")
    else:
        sys.stdout.write(payload)
