"""Verify the two native water auras and Harmonie's blocked-only selection on S3-6."""
import hashlib
import json
from pathlib import Path
import sqlite3
import struct

from arkengine.caster_prts import _records
from arkengine.caster_stage import run_caster_stage
from arkengine.opening_scene import PinnedTables
from tools.v079_instructions import check_sites
from tools.verify_mystic_rounding import DIGEST, LIB


def verify():
    image=LIB.read_bytes()
    assert hashlib.sha256(image).hexdigest()==DIGEST
    metadata=(LIB.parents[3]/"extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat").read_bytes()
    def read(fmt,address):
        return struct.unpack(fmt,bytes(metadata[i]^(0x66 if i<4096 or (i-4096)%65536<16384 else 0)
                                       for i in range(address,address+struct.calcsize(fmt))))
    with sqlite3.connect((LIB.parents[3]/"native-index/symbols.sqlite").as_uri()+"?mode=ro",uri=True) as db:
        off,=db.execute("select source_offset from types where namespace='Torappu.Battle' and name='Enemy'").fetchone()
        enemy=read("<17I8H2I",off)
        tag,=read("<I",read("<68I",0)[36]+4*(enemy[14]+(0xad0-0x140)//16))
        method=(tag&0x1fffffff)>>1
        assert tag>>29==3 and db.execute("select name from methods where id=?",(method,)).fetchone()==("get_isInCombat",)
    sites=check_sites(image,{
        "physical_entrant_rejected_until_owner_retry":{
            0x2ff79a0:"mov w8, #0xa",0x2ff7a60:"bl #0x2ff7a90",0x2ff7ba4:"mov w2, wzr",
            0x3e381b8:"csel w8, w20, wzr, ne",0x3e381bc:"stp w20, w8, [x21, #0x10]",
            0x2ff9910:"bl #0x2ff99c8",0x2ff9914:"tbz w0, #0, #0x2ff99b0",
            0x2ffaeb8:"blr x9",0x2ffaebc:"tbz w0, #0, #0x2ffaecc",0x2ffaf10:"b #0x70c1608",
            0x2ffac80:"bl #0x3e38204",0x2ffac94:"bl #0x3e38224",0x2ffaca0:"b #0x2ffacb0",
            0x2ffae00:"blr x9",0x2ffae04:"tbz w0, #0, #0x2ffae38",0x2ffae34:"bl #0x70c1884"},
        "selector_and_talent_query_actual_block_state":{
            0x2a4e068:"bl #0x2a386ac",0x2a4e148:"ldr x9, [x8, #0xad0]",0x2a4e150:"blr x9",
            0x2a4e154:"tbnz w0, #0, #0x2a4e168",0x2a4e164:"bl #0x7519a38",
            0x2afee44:"bl #0x2afd608",0x2afee8c:"bl #0x2b34038",0x2afee94:"cset w0, gt",
            0x32707e8:"ldr x9, [x8, #0xad0]",0x32707f0:"blr x9"},
        "stored_shots_and_charge_action":{
            0x2fb50dc:"bl #0x2fac5e4",0x2fb5100:"b #0x2fe7b6c",
            0x2fb5324:"bl #0x2fb53f8",0x2fb5658:"bl #0x2fe770c",
            0x2fe7774:"ldr w8, [x20, #0x12c]",0x2fe777c:"str w8, [x20, #0x12c]",
            0x2fabc88:"bl #0x2683f9c",0x2fabe0c:"b.lt #0x2fabbb8",
            0x2fabe18:"bl #0x2fabe40",0x2631db8:"bl #0x661d7b8",
            0x2946064:"bl #0x661d7b8"},
        "released_blockee_waits_for_cast_then_requests_move":{
            0x2b15a54:"bl #0x2afd608",0x2b18a84:"bl #0x2afd608",
            0x2b18f0c:"bl #0x2b18a08",0x2b18f30:"bl #0x2afc444",
            0x2b18f80:"bl #0x2627d58",0x2b18f84:"tbnz w0, #0, #0x2b19078",
            0x2b18fc8:"bl #0x266d70c",0x2b18fe8:"ldr x21, [x0, #0x518]",
            0x2b1900c:"bl #0x98a7bcc",0x2b19018:"mov w1, #1"},
        "trigger_enter_attaches_in_coroutines":{
            0x2ff9f30:"b #0x2ffaa7c",0x2ffab5c:"b #0x267d928",0x267dab0:"b #0x6d34e10",
            0x2ff9688:"bl #0x2750930",0x2ff9740:"bl #0x2750e9c"},
        "zero_first_wait_and_receiver_tick":{
            0x26dab58:"ldrb w2, [x8, #0xa0]",0x26dab64:"bl #0x3e385a4",
            0x3e38654:"b #0x3e3852c",0x3e3855c:"tbz w20, #0, #0x3e38568",
            0x3e38580:"mov w0, wzr",0x3e38588:"bl #0x98a7fd0",0x3e38590:"str x0, [x19, #0x18]",
            0x26dfc00:"bl #0x26df92c",0x26dfca8:"blr x9",0x26dfcd4:"blr x9",0x26dfcdc:"bl #0x26dccd8",
            0x26dcd74:"mov w1, #2",0x26dcd80:"bl #0x26df51c"}
    },{0x26d8000:0,0x3e38000:0x10000,0x2ff8000:0x30000,0x2fa8000:-0x30000,0x2b18000:-0x30000})
    root=Path(__file__).resolve().parents[1]
    req=json.loads((root/"examples/S3-6-harmonie-s2-x.json").read_bytes())
    result=run_caster_stage(PinnedTables(),req)
    assert result["stop"]=="horizon" and result["through_frame"]==result["skill_end_frame"]==req["end_frame"]
    assert result["first_unblocked_recovery_tick"]==2252 and result["stored"]==4
    events=result["events"]
    contacts=[e for e in events if e["kind"]=="water_enter"]
    assert len(contacts)==7 and all(not e["primary_eligible"] and not e["blocked"] for e in contacts)
    assert contacts[0]["frame"]==1620 and events[-1]["kind"]=="water_auras_detached"
    hits=[e for e in events if e["kind"]=="water_damage"]
    first=[e for e in hits if e["target"]==contacts[0]["target"]]
    assert [e["frame"] for e in first]==[1621,1650,1680,1710,1740,1770,1800]
    assert first[-1]["hp_q32"]==0 and abs(first[2]["position"][1]-first[1]["position"][1])<.21
    assert sum(e["hp_q32"]==0 for e in hits)==7
    return dict(native_sha256=DIGEST,prts=_records()["char_297_hamoni"]["source"]["permalink"],
                instructions=sites,request=req,replay=result)


if __name__=="__main__":
    print(json.dumps(verify(),ensure_ascii=False,indent=2,allow_nan=False))
