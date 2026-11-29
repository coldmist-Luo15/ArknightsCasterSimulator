"""Recheck the V079 tile listener and S1 snow propagation against the pinned ARM64 image."""
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.v079_instructions import check_sites
from tools.verify_mystic_rounding import LIB, DIGEST
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.caster_stage import run_caster_stage
from arkengine.opening_scene import PinnedTables
from arkengine.sbell_snow import run_s2_snow_outward


def _quota(tables):
    card=resolve_caster_loadout(tables,"圣聆初雪",2,None)
    # 19 distinct temporary tiles are already occupied. Source order is reversed
    # for each pair so neither direction iteration nor insertion order breaks ties.
    cases=[((0,2),[(5,5)],[(5,6),(5,4),(4,5)],(4,5)),
           ((0,4),[(4,5),(4,3)],[(3,5),(3,3)],(3,3))]
    for owner,sources,candidates,winner in cases:
        fillers=[(11,c) for c in range(19-len(sources))]
        for order in (sources,sources[::-1]):
            initial=[dict(row=r,col=c,layers=5) for r,c in order]+[dict(row=r,col=c,layers=1) for r,c in fillers]
            event=dict(rows=12,cols=20,placement=dict(row=owner[0],col=owner[1],direction="UP"),
                       snow_eligible_tiles=fillers+sources+candidates,initial_snow=initial,end_tiles=[])
            result=run_s2_snow_outward(tables,card,event)
            chosen={(p["row"],p["col"]) for p in result["tiles"]}.intersection(candidates)
            assert chosen=={winner},chosen
    return len(cases)*2


def verify():
    image = LIB.read_bytes()
    if hashlib.sha256(image).hexdigest()!=DIGEST:
        raise ValueError("圣聆积雪核验需要已固定的 V079 ARM64 程序")
    checks = {
        "talent_group_synchronous_attach": {0x2aeb814:"bl #0x29f9094",0x29f7484:"b #0x2628a7c",
                0x2fec950:"bl #0x2628c6c",0x2fec988:"bl #0x2628a7c",0x262a700:"bl #0x2750434",
                0x26e8a18:"bl #0x26df92c",0x275cf54:"bl #0x26f3b70",0x26f3d88:"bl #0x26dfb60"},
        "tile_listener": {0x2b105bc:"bl #0x293155c",0x2b105c8:"bl #0x2b01efc",0x29204bc:"bl #0x30d8c5c",0x30d8d40:"b #0x30d8b74",
                          0x30d8c24:"bl #0x30d90b8",0x30d8c58:"b #0x30d8354",
                          0x30d8e28:"bl #0x30d8e4c",0x30d8e48:"b #0x30d8354",
                          0x30d88b4:"bl #0x2914018",0x30d89f4:"bl #0x30d8b74"},
        "s1_cast_buff_and_forward_action": {0x3078848:"bl #0x2750930",0x30789e0:"b #0x3078868",
                0x31ddb60:"bl #0x2fdd094",0x31ddba0:"bl #0x2fdaa90",0x2fdab10:"bl #0x2fdab40",
                0x2fdab18:"bl #0x2fdadd8",0x2fdab20:"bl #0x2fdb3f0",0x2fdac04:"bl #0x2fda10c"},
        "forward_grid_and_snapshot": {0x2fdafe0:"bl #0x27494d0",0x2fdb00c:"bl #0x2b5b324",
                0x2fdb02c:"bl #0x2b5b334",0x2fdb040:"add w22, w22, w23",0x2fdb044:"add w23, w0, w8",
                0x2fdb070:"bl #0x28e4eb8",0x2fdb098:"bl #0x2fda5f4",0x2fdb09c:"tbz w0, #0, #0x2fdaf9c",
                0x2fdb1e0:"bl #0x98a41b0",0x2fdb270:"bl #0x7517990",0x2fdb5b4:"bl #0x98a41b0",
                0x98a4214:"b #0x90e0bd4",0x90e0bd4:"cmp w0, w1",0x90e0bd8:"csel w0, w1, w0, lt",
                0x2fdb620:"bl #0x291b1e4",0x2fdb788:"bl #0x2fcbf40"},
        "s2_neighbours_quota_and_goal_token": {0x31ddb84:"bl #0x2fdb914",0x2fdb994:"bl #0x2fdba1c",
                0x2fdc470:"bl #0x7a84da0",0x2fdc48c:"bl #0x7a8372c",
                0x2fdd24c:"sub w22, w22, w21",0x2fdd268:"cneg w22, w22, mi",0x2fdd2b4:"cneg w8, w21, mi",
                0x2fdd69c:"b.ne #0x2fdd708",0x2fdd6e4:"b.ne #0x2fdd718",0x2fdd6fc:"lsr x1, x0, #0x20",
                0x2fdbd14:"bl #0x90dd378",0x90dd380:"cset w0, eq",0x2fdc1bc:"bl #0x2fda5f4",
                0x2fdc374:"mov x8, #0x100000000",0x2fdc378:"add x3, x1, x8",0x2fdd2b8:"add w8, w8, w22",
                0x2fdd690:"cmp w2, w4",0x2fdd6dc:"cmp w21, w22",0x2fdd730:"bl #0x90dd2e4",
                0x2fdc524:"subs w19, w8, #1",0x2fdc900:"add w0, w23, w22",0x2fdc90c:"bl #0x98a42e8",
                0x98a434c:"b #0x90e0c20",0x2fdcdfc:"tbz w0, #2, #0x2fdcdd4",0x2fdce20:"bl #0x2910cd0",
                0x2fdce58:"bl #0x2fcbb5c",0x2fdce64:"bl #0x2fdcf18",0x2fdd078:"bl #0x26815ac"},
        "overridden_timer_skips_the_whole_tick": {0x26dfc50:"bl #0x26d9580",0x26dfc54:"tbz w0, #0, #0x26dfce0",
                0x26dfc6c:"bl #0x3e38244",0x26dfca8:"blr x9",0x26dfcdc:"bl #0x26dccd8"},
        "s3_reset_range_preserves_listeners": {0x2fdd1a0:"ldr x8, [x19, #0x308]",0x2fdd1b4:"stp wzr, w9, [x8, #0x18]",
                0x2fda240:"bl #0x2b4b1b0",0x2fda4f0:"bl #0x2fda10c",0x2fda538:"bl #0x2fda5f4",0x2fda808:"bl #0x2a8b17c"},
        "s2_discard_applies_back_switch_and_stops_the_ability": {0x29e9fe4:"tbz w0, #0, #0x29ea160",
                0x29ea090:"bl #0x2750434",0x29ea0d8:"blr x9",0x29ea114:"blr x9",
                0x2fc4394:"bl #0x262ce58",0x2fc43e0:"bl #0x2750f3c"},
        "s3_nearest_reachable_anchor": {0x327c848:"bl #0x27534a4",0x327c90c:"bl #0x2b5b284",
                0x327ca44:"bl #0x7519e3c",0x327ca98:"bl #0x2b24da8",0x327ca9c:"tbz w0, #0, #0x327ca68",
                0x327cac0:"bl #0x2b24958",0x327cc48:"fadd s0, s0, s1",0x327cc88:"fadd s0, s0, s1",
                0x327cc94:"bl #0x90f2370",0x2b24e68:"bl #0x2b24d14",0x2b24e8c:"b #0x29071d0",
                0x2b249f4:"b #0x2b15f6c",0x2b24950:"b #0x2901748",
                0x2b0203c:"bl #0x2b56b7c",0x2b020c8:"bl #0x291e24c",0x2b02120:"bl #0x291e140",
                0x291e230:"ldr x3, [x8, #0x380]"}}
    t=PinnedTables()
    examples=Path(__file__).resolve().parents[1]/"examples"
    no_module={}
    for p in examples.glob("*sbell-s*-y.json"):
        request=json.loads(p.read_bytes())
        pick,=request["squad"]
        pick.update(module=None,module_level=None)
        result=run_caster_stage(t,request)
        if pick["skill"]==2:
            key_frame,=(e["frame"] for e in result["events"] if e.get("tokens"))
        else:
            key_frame,=(e["frame"] for e in result["events"] if e["kind"]=="area_arts_damage")
        no_module[pick["skill"]]=result["stop"],result["through_frame"],key_frame
    assert no_module=={1:("horizon",615,611),2:("horizon",1866,1851),3:("horizon",640,633)}
    return dict(native_sha256=DIGEST,quota_cases=_quota(t),unmodded=no_module,sites=check_sites(image,checks,
                {0x2628000:-0x30000,0x26e8000:0x50000,0x29e8000:0x50000,0x2ae8000:0x50000,
                 0x2fd8000:0,0x3078000:0x30000,0x30d8000:0}))


if __name__=="__main__":
    print(json.dumps(verify(),indent=2))
