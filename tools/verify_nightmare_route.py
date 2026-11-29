"""Check the CN V079 native odometer, buff timer order and rupture template used by Nightmare."""
import hashlib
import json
import sqlite3
import struct

from arkengine.caster_prefabs import caster_prefab_evidence
from arkengine.opening_scene import PinnedTables
from tools.v079_instructions import check_sites
from tools.verify_mystic_rounding import DIGEST, LIB


def verify():
    image = LIB.read_bytes()
    if hashlib.sha256(image).hexdigest()!=DIGEST:
        raise ValueError("V079 原生文件版本不符")
    methods = {99186:0x31710f8, 77637:0x2afd590, 77790:0x2b0a248, 77792:0x2b0a6d4,
               77850:0x2b1025c, 26419:0x3e38204, 26420:0x3e38224, 226278:0x98aa008}
    with sqlite3.connect((LIB.parents[3]/"native-index/symbols.sqlite").as_uri()+"?mode=ro",uri=True) as db:
        for method,address in methods.items():
            token, = db.execute("select token from methods where id=?",(method,)).fetchone()
            table = 221280568-4096 if method==226278 else 0xccd2db8
            assert struct.unpack_from("<Q",image,table+8*((token&0xffffff)-1))[0]==address
    sites = check_sites(image, {
        "birth_and_sampler":{0x2b11f4c:"mov w1, #5",0x2b11f5c:"bl #0x3e38198",
            0x2b0a3a0:"str wzr, [x19, #0x350]",0x2b0a3a4:"bl #0x2b5b284",
            0x2b0a3ac:"str s0, [x19, #0x418]",0x2b0a3b0:"str s1, [x19, #0x41c]",
            0x2b0a3d0:"mov w1, #1",0x2b0a3d8:"bl #0x3e381dc",0x2b0a790:"str wzr, [x19, #0x350]",
            0x3e381e4:"ldr w8, [x0, #0x10]",0x3e381f4:"str w8, [x0, #0x14]",
            0x3e38208:"subs w9, w8, #1",0x3e3821c:"cset w0, eq",0x3e38238:"str w8, [x0, #0x14]"},
        "movement_then_buff_then_distance":{0x2b10324:"bl #0x2b52eac",0x2b52f34:"bl #0x275ce70",
            0x275cf3c:"bl #0x45f975c",0x275cf54:"bl #0x26f3b70",0x26f3d88:"bl #0x26dfb60",
            0x26da15c:"bl #0x3e38bc8",0x26dfcdc:"bl #0x26dccd8",0x26dfd48:"str x0, [x19, #0x88]",
            0x26dfd64:"bl #0x98a7bd8",0x2b105d8:"bl #0x3e38204",0x2b105ec:"bl #0x3e38224",
            0x2b105f8:"bl #0x2b5b284",0x2b10638:"fsub s13, s8, s11",0x2b1063c:"fsub s11, s9, s12",
            0x2b10658:"fadd s0, s0, s1",0x2b1065c:"fsqrt s0, s0",0x2b10660:"fadd s0, s10, s0",
            0x2b10668:"str s0, [x19, #0x350]"},
        "s1_primary_then_ally_search_and_launch":{0x30584f8:"bl #0x262fccc",0x3058514:"b #0x3058518",
            0x305865c:"bl #0x2a79ae4",0x30586ac:"ldr w25, [x8, #0x18]",0x30586d4:"blr x9",
            0x3058710:"bl #0x2683f9c",0x2a39e24:"orr w8, w8, #2",0x2a39e3c:"b #0x2a63df8"},
        "rupture":{0x2afd5f8:"ldr s0, [x19, #0x350]",0x3171338:"bl #0x2afd590",0x3171340:"bl #0x98a6c6c",
            0x317134c:"bl #0x98a6e30",0x3171374:"bl #0x98aa008",0x31713b0:"bl #0x98a6ee4",
            0x31713d0:"bl #0x431d988",0x31713d8:"cbnz w8, #0x3171410",0x31713ec:"mov w0, #4",
            0x3171404:"bl #0x98a7bb4",0x3171408:"tbz w0, #0, #0x3171438",
            0x31714c0:"bl #0x26abea8",0x3171528:"bl #0x275a25c"}
    },{0x26d8000:0,0x2b08000:0x10000,0x3e38000:0x10000,0x3058000:0,0x2a38000:0x10000})
    data = caster_prefab_evidence(PinnedTables(),"char_164_nightm",2,skill_level=10,
                                  module_id="uniequip_002_nightm",module_level=3)
    ability, = [c["fields"] for c in data["skill"]["components"] if c["script"]=="AnimatedActionToTargetAbility"]
    buff, = ability["_activeBuffs"]
    speed, = buff["attributes"]["attributeModifiers"]
    assert (speed["attributeType"],speed["formulaItem"],speed["loadFromBlackboard"])==(6,3,1)
    assert (buff["overrideKey"],buff["overrideType"],buff["waitFirstTriggerInterval"],
            buff["firstTriggerInterval"],buff["triggerInterval"])==("rupture",3,1,-1,-1)
    actions = data["templates"][buff["templateKey"]]["eventToActions"]
    for event,initialize in (("ON_BUFF_START",True),("ON_BUFF_TRIGGER",False),("ON_BUFF_FINISH",False)):
        rule, = actions[event]
        assert rule["$type"].split("+")[-1].split(",")[0]=="DamageByDistance"
        assert rule["_isInit"] is initialize and rule["_damageType"]=="PURE"
    return dict(library_sha256=DIGEST,method_addresses={str(k):hex(v) for k,v in methods.items()},
                evidence=sites,template=buff["templateKey"],prts="https://prts.wiki/index.php?oldid=446711")


if __name__=="__main__":
    print(json.dumps(verify(),ensure_ascii=False,indent=2))
