"""Verify Mostima SPC-Y deployment/birth attachments and replay the S3-6 S2 window."""
import hashlib
import json
from pathlib import Path
import sqlite3
import struct

from arkengine.mostima_channel import run_mostima_channel
from arkengine.opening_scene import PinnedTables
from tools.v079_instructions import check_sites
from tools.verify_mystic_rounding import DIGEST, LIB


def verify():
    image=LIB.read_bytes()
    metadata=(LIB.parents[3]/"extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat").read_bytes()
    assert hashlib.sha256(image).hexdigest()==DIGEST
    assert hashlib.sha256(metadata).hexdigest()=="cfb33cca91580e3aa19372b965fad93e184cb8e3bb3c2fef1a61c3100c89d0c0"
    def read(fmt,address):
        return struct.unpack(fmt,bytes(metadata[i]^(0x66 if i<4096 or (i-4096)%65536<16384 else 0)
                                       for i in range(address,address+struct.calcsize(fmt))))
    header=read("<68I",0)
    with sqlite3.connect((LIB.parents[3]/"native-index/symbols.sqlite").as_uri()+"?mode=ro",uri=True) as db:
        off,=db.execute("select source_offset from types where image_id=0 and name='GlobalAuraAbility'").fetchone()
        klass=read("<17I8H2I",off)
        tag,=read("<I",header[36]+4*(klass[14]+(0x7c0-0x140)//16))
        assert tag>>29==3 and ((tag&0x1fffffff)>>1)==94192
        for mid,va in ((94185,0x3004a30),(94193,0x3006c84),(94192,0x3006728),(226278,0x98aa008)):
            token,=db.execute("select token from methods where id=?",(mid,)).fetchone()
            table=221280568-4096 if mid==226278 else 0xccd2db8
            assert struct.unpack_from("<Q",image,table+8*((token&0xffffff)-1))[0]==va
    sites=check_sites(image,{
        "attach_in_real_character_init":{0x2aeb7cc:"bl #0x29f966c",0x2aeb7dc:"bl #0x2b496fc",
            0x2aeb7e0:"tbz w0, #0, #0x2aeb808",0x2aeb814:"bl #0x29f9094",0x2fec988:"bl #0x2628a7c"},
        "present_now_and_later_born":{0x3004d00:"bl #0x266f174",0x3004d08:"ldr x21, [x0, #0x10]",
            0x3004d3c:"bl #0x83bb9a0",0x3004d60:"ldr x9, [x8, #0x7c0]",0x3004d68:"blr x9",
            0x3004d78:"b.lt #0x3004d30",0x3006f24:"ldr x9, [x8, #0x7c0]",0x3006f2c:"blr x9",
            0x30068a0:"bl #0x3006a64",0x300694c:"bl #0x2626ab0",0x3006974:"bl #0x2750930"},
        "priority_by_absolute_blackboard_and_only_one_enabled":{0x26ddfdc:"bl #0x431f254",0x26de000:"bl #0x98aa618",
            0x26de05c:"bl #0x98a6ee4",0x26de094:"b #0x98a2ae4",0x26e80d0:"tbz w24, #0, #0x26e80dc",
            0x26e80ec:"mov w1, wzr",0x26e80f4:"mov w1, #1",0x26e8100:"bl #0x26d95f8"},
        "local_physics_to_same_frame_coroutines":{0x2ff9f30:"b #0x2ffaa7c",0x2ffab5c:"b #0x267d928",
            0x267dab0:"b #0x6d34e10",0x6d35038:"bl #0x2695a58",0x660a024:"b #0x2688634",
            0x2697250:"bl #0x2696da0",0x2696cfc:"bl #0x7517990",0x2696d44:"bl #0x2696da0",
            0x2ff9688:"bl #0x2750930",0x2ff9740:"bl #0x2750e9c"}
    },{0x2ae8000:0x50000,0x26e8000:0x50000,0x2ff8000:0x30000,0x6608000:0x10000})
    request=json.loads((Path(__file__).resolve().parents[1]/"examples/S3-6-mostima-s2-y.json").read_bytes())
    request["squad"][0]["module"]="uniequip_002_mostma"
    request["end_frame"]=1563
    result=run_mostima_channel(PinnedTables(),request)
    assert result["status"]=="channel_finished"
    return dict(library_sha256=DIGEST,prts="https://prts.wiki/index.php?oldid=442621",instructions=sites,
                request=request,replay={k:result[k] for k in ("status","through_frame","first_contact","global_move_speed_delta",
                "local_move_speed_delta","global_attachments","local_aura_contacts","pulse_targets","hits")})


if __name__=="__main__":
    print(json.dumps(verify(),ensure_ascii=False,indent=2))
