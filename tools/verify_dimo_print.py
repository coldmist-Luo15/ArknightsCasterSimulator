"""离线核对国服 V079 的拓印、字形态与鱼的跳格。正式计算不导入本文件。"""
import hashlib
import json
import sqlite3
import struct

from arkengine import dimo_carp
from arkengine.caster_prefabs import _prefab
from arkengine.dimo_battle import DimoBattle
from arkengine.dimo_hostiles import clip_time
from arkengine.dimo_scene import FISH
from arkengine.opening_scene import PinnedTables
from tools.index_caster_audit_sources import BASE, LIB, LIB_HASH, ROOT
from tools.package_inputs import PackageTables
from tools.v079_instructions import check_sites


RUN = ROOT / "runs/2026-12-17-dimo-835"
META = BASE / "extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat"
TEMPLATES = ROOT / "runs/2026-11-18-cn2791-gamedata/zh_CN/gamedata/battle/buff_template_data.json"
META_HASH = "cfb33cca91580e3aa19372b965fad93e184cb8e3bb3c2fef1a61c3100c89d0c0"
BUFF_HASH = "32433ece981914cb108e9095b5cd8050342f7e87680d9e01404eba0edbf504dc"


def checked(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"V079 来源不符 {path}")
    return data


def expect(actual, expected):
    if actual != expected:
        raise ValueError(f"V079 核对不符 {actual!r} != {expected!r}")


def constants():
    data = checked(META, META_HASH)

    def part(at, count):
        return bytes(data[k] ^ (102 if k < 4096 or (k - 4096) % 65536 < 16384 else 0)
                     for k in range(at, at + count))

    header = struct.unpack("<68I", part(0, 68 * 4))
    rows = {idx: header[18] + offset for idx, _, offset in
            struct.iter_unpack("<3I", part(header[16], header[17]))}
    db = sqlite3.connect((BASE / "native-index/symbols.sqlite").as_uri() + "?mode=ro", uri=True)
    try:
        names = dict(db.execute("SELECT id,name FROM fields WHERE type_id=10597 AND id BETWEEN 77455 AND 77459"))
    finally:
        db.close()
    expect(sorted(names), list(range(77455, 77460)))
    out = {}
    for idx, name in names.items():
        if idx == 77455:
            # IL2CPP 压缩的正有符号整数 0x87d0。
            raw = part(rows[idx], 2)
            expect(raw, bytes.fromhex("87d0"))
            value = (int.from_bytes(raw, "big") & 0x3fff) >> 1
        else:
            value, = struct.unpack("<f", part(rows[idx], 4))
        expect(value, getattr(dimo_carp, name))
        out[name] = value
    return out


def fish(battle):
    templates = json.loads(checked(TEMPLATES, BUFF_HASH))

    def actions(name, event):
        return templates[name]["eventToActions"]["ON_BUFF_" + event]

    enter = actions("enemy_tjgly_dive", "FINISH")
    diving = enter[0]["_buff"]
    expect((diving["buffKey"], diving["waitFirstTriggerInterval"], enter[2]["_tileType"]),
           ("enemy_tjgly_diving", True, "Carp"))
    expect(enter[-1]["$type"].split(",")[0].split("+")[-1], "Act49SideEnemyTjglyLockSelfWithTile")
    trigger, = actions(diving["buffKey"], "TRIGGER")
    expect(trigger["$type"].split(",")[0].split("+")[-1], "Act49SideEnemyTjglyTryFindNextTile")
    leave = actions("enemy_tjgly_surface", "LATE_ENABLE")
    expect((leave[0]["_buffKey"], leave[1]["_tileType"]), (diving["buffKey"], "Empty"))
    stun = actions("enemy_tjgly_surface", "FINISH")[1]["_buff"]
    expect((stun["attributes"]["abnormalFlags"], stun["durationKey"]), (["STUNNED"], "stun_duration"))
    enemy = battle.spawn_extra(FISH, 22, "audit")
    for suffix, cd, mark in (("", "cd_normal", False), ("_print", "cd_print", True)):
        start = actions("act49side_buff_to_tjgly" + suffix, "START")
        keys = [step["_buff"]["buffKey"] for step in start if "_buff" in step]
        expect((start[2]["_valueKey"], start[-1]["_skillName"], "enemy_tjgly[stun_mark]" in keys),
               (cd, "surface", mark))
    times = dict(dive_frames=clip_time(battle, FISH, "Skill_Begin"),
                 surface_frames=clip_time(battle, FISH, "Skill_End"),
                 template_interval=diving["triggerInterval"],
                 interval=enemy.skills["dive"]["enemy_tjgly_diving.interval"],
                 cd_normal=enemy.board["1.cd_normal"], cd_print=enemy.board["1.cd_print"],
                 stun=enemy.skills["surface"][stun["durationKey"]],
                 resistance=bool(enemy.attr("statusResistance")))
    expect(times, dict(dive_frames=8, surface_frames=17, template_interval=5, interval=4,
                       cd_normal=1, cd_print=40, stun=10, resistance=True))
    return times


def verify():
    sites = json.loads((RUN / "v079-print-sites.json").read_bytes())
    groups = {key: {int(k, 16): v for k, v in entries.items()} for key, entries in sites.items()}
    check_sites(checked(LIB, LIB_HASH), groups, {0x2848000: -0x40000, 0x2858000: 0,
                                               0x28e8000: 0x50000, 0x3e38000: 0x10000})
    tables = PackageTables()
    tables.allow_download = False
    b = DimoBattle(PinnedTables(), json.loads((RUN / "requests/A05.json").read_bytes()))
    fields = b.fields
    prefab = _prefab(tables, "[uc]envsystems", fields.env["key"])
    manager, = (c["fields"] for c in prefab["components"] if c["script"] == "Act49SidePrintingManager")
    for key, count in (("_printFuncDelay", fields.effect_delay), ("_enemyCampTileSummonInterval", fields.interval)):
        expect(fields.frames(manager[key]), count)
    # 构造函数在 +0x270 同时写入两个 float，第二个是 +0x274 的印程。
    duration, = struct.unpack("<f", struct.pack("<I", 0x40000000))
    expect(fields.frames(duration), fields.duration)
    return dict(lib_sha256=LIB_HASH, metadata_sha256=META_HASH, buff_template_sha256=BUFF_HASH,
                instruction_sites=sum(map(len, groups.values())), constants=constants(), fish=fish(b),
                print_duration=duration, effect_delay=manager["_printFuncDelay"],
                camp_delay=manager["_enemyCampTileSummonInterval"],
                charge=fields.env["print_sp"], initial=fields.env["print_initial_sp"])


if __name__ == "__main__":
    print(json.dumps(verify(), ensure_ascii=False, indent=2))
