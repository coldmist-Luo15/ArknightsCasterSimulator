"""Replay the CV-EX-7 drone routes, native trigger geometry and two Arts damage sources."""
import argparse
from collections import defaultdict
import hashlib
import json
from math import dist
from pathlib import Path
import sqlite3
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.enemy_aura import DRONE, ResistanceAura, resistance_aura
from arkengine.mystic_projectiles import ordinary_projectiles_for_releases
from arkengine.opening_replay import _instance_motion_events, _motion_profiles, run_opening
from arkengine.opening_scene import PinnedTables, load_opening_scene
from arkengine.volley_damage import first_volley_damage
from tools.verify_mystic_rounding import DIGEST, LIB
from tools.v079_instructions import check_sites


def finish_dispatch(image):
    base = LIB.parents[3]
    metadata = bytearray((base/"extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat").read_bytes())
    assert hashlib.sha256(metadata).hexdigest() == "cfb33cca91580e3aa19372b965fad93e184cb8e3bb3c2fef1a61c3100c89d0c0"
    xor = bytes(i^0x66 for i in range(256))
    metadata[:4096] = metadata[:4096].translate(xor)
    for start in range(4096,len(metadata),65536):
        metadata[start:start+16384] = metadata[start:start+16384].translate(xor)
    header = struct.unpack_from("<68I",metadata)
    virtual = {"Enemy":{0x8a0:"Entity.ClearAbilities",0x8f0:"Enemy.OnFinish",0x3c0:"Entity.get_alive"},
               "AuraAbility":{0x350:"AuraAbility.DoDetach"}}
    with sqlite3.connect((base/"native-index/symbols.sqlite").resolve().as_uri()+"?mode=ro",uri=True) as db:
        for name,slots in virtual.items():
            (offset,), = db.execute("select source_offset from types where name=? and namespace like 'Torappu.Battle%'",(name,))
            row = struct.unpack_from("<17I8H2I",metadata,offset)
            for slot,wanted in slots.items():
                tag, = struct.unpack_from("<I",metadata,header[36]+4*(row[14]+(slot-0x140)//16))
                assert tag>>29 == 3
                (method,), = db.execute("select t.name||'.'||m.name from methods m join types t on t.id=m.type_id where m.id=?",
                                         ((tag&0x1fffffff)>>1,))
                assert method == wanted, (method,wanted)
    instructions = {
        "register_aura_on_source":{0x2ff8804:"bl #0x2628c6c",0x2628d04:"bl #0x27625d0",
            0x27625e0:"b #0x2758b38",0x2758bbc:"ldr x0, [x19, #0xe0]",0x2758bd4:"bl #0x70c33a8"},
        "finish_clears_source_abilities":{0x2757854:"bl #0x45f9750",0x2757880:"ldr x9, [x8, #0x8f0]",
            0x2757888:"blr x9",0x2b0fd44:"bl #0x2b51ae0",0x2b51b6c:"bl #0x2759578",
            0x275980c:"ldr x9, [x8, #0x8a0]",0x2759814:"blr x9",0x27582f4:"ldr x0, [x19, #0xe0]",
            0x2758304:"bl #0x70c311c",0x2758310:"bl #0x2628b3c",0x2628bc4:"ldr x2, [x8, #0x350]"},
        "detach_removes_receiver_modifier":{0x2ff9000:"ldrb w8, [x19, #0x12d]",0x2ff9004:"cbz w8, #0x2ff90b4",
            0x2ff90a0:"bl #0x2750e9c",0x2750f34:"b #0x26e9c0c",0x26e9da8:"bl #0x26e9b40",
            0x26e9be8:"bl #0x26dce74",0x26dcef8:"mov w1, wzr",0x26dcefc:"bl #0x26d95f8",
            0x26d96a4:"b #0x26d96a8",0x26d98ec:"b #0x26df838",0x26df8d0:"bl #0x269adbc"},
        "pending_entry_checks_owner_is_alive":{0x2ff9134:"bl #0x2ffa9f8",0x2ff9834:"bl #0x266a444",
            0x2ff9884:"bl #0x2627024",0x2ff98a8:"ldr x9, [x8, #0x3c0]",0x2ff98b4:"tbz w0, #0, #0x2ff99b0",
            0x2747d68:"bl #0x45f9108",0x2747d6c:"tbz w0, #0, #0x2747dd0"}}
    return dict(slots={name:{hex(k):v for k,v in rows.items()} for name,rows in virtual.items()},
                instructions=check_sites(image,instructions,{0x2628000:-0x30000,0x2758000:0,0x26d8000:0,
                    0x26e8000:0x50000,0x2ff8000:0x30000}))


def native_calls():
    image = LIB.read_bytes()
    if hashlib.sha256(image).hexdigest() != DIGEST:
        raise ValueError("护障·P 原生证据版本不符")
    calls = {
        "move_force": (0x29303c4,0x2930560), "air_passability": (0x2930fb8,0x28eeebc),
        "obstacle": (0x29310d4,0x28ef11c), "enter": (0x2ff9f30,0x2ffaa7c),
        "exit": (0x2ffa22c,0x2ffab74), "validate_receiver": (0x2ff9910,0x2ff99c8),
        "add_buffs": (0x2ff9688,0x2750930), "remove_buffs": (0x2ff9740,0x2750e9c),
        "queue_enter": (0x2ffab5c,0x267d928), "deterministic_queue": (0x267dab0,0x6d34e10),
        "next_fixed_frame": (0x6d35038,0x2695a58), "start_coroutine": (0x660a024,0x2688634)}
    for name, (address, expected) in calls.items():
        delta = {0x2ff:0x30000,0x660:0x10000}.get(address>>16,0)
        encoded = 0x8000 <= address % 65536 < 0xc000 and delta
        instruction, = struct.unpack_from("<I", image, address + (delta if encoded else 0))
        if encoded:
            instruction ^= 0x18181818
        target = address + 4 * (((instruction & 0x3ffffff) ^ 0x2000000) - 0x2000000)
        if instruction >> 26 not in (5,37) or target != expected:
            raise ValueError(f"原生分支不符 {name} {address:#x}")
    return {k: [hex(a),hex(b)] for k,(a,b) in calls.items()},finish_dispatch(image)


def verify():
    calls,detach = native_calls()
    tables = PinnedTables()
    source = "runs/2026-11-19-mode-replay/later-buttons-request.json"
    request = json.loads((ROOT / source).read_bytes())
    request["end_frame"] = 2470
    report = run_opening(request,tables=tables)
    scene = load_opening_scene(stage_id=request["stage_id"],tables=tables)
    target, provider = "w0-f1-a2-n1", "w0-f2-a0-n0"
    born = report["final"]["wave_birth_records"]
    assert born[provider]["spawn_frame"] == 2034
    assert not report["movement"]["unresolved_profiles"] and not report["movement"]["pending_route_ends"]
    physical = report["enemy_resistance_aura"]
    assert [r["frame"] for r in physical["physical_contacts"] if r["target"]==target and r["overlap"]] == [2369]
    lin, = [a for a in report["lin_s3"]["activations"][0]["conditional_attacks"] if a["impact_frame"] == 2223]
    options = lin["damage_if_alive_and_selectable"]["w0-f3-a0-n0"]
    assert [r["resistance"] for r in options] == [20,50]

    paths = [dict(kind="spawn",enemy_key=DRONE,route_index=i,instance_id=str(i)) for i in (6,16,17)]
    flights = _motion_profiles(scene,tables,paths,True,native_portals=True,round_position=True)
    travel = {}
    for i in (6,16,17):
        profile = flights["profiles"][flights["instance_profiles"][str(i)]]
        assert profile["route_tail"]["pending"] is None
        legs = [profile["projection"],profile["post_wait_leg"]]
        legs.extend(p["leg"] for p in profile["route_tail"]["parts"] if "leg" in p)
        travel[str(i)] = [leg["arrival_ticks"] for leg in legs]
    assert travel == {"6":[51,203,101,153],"16":[51,203,101,153],"17":[51,153,101,153]}

    # Explicit release fixture using the real native-wave birth and route, independent of the
    # video's target choices. Resolve actual hit mounts and flight instead of supplying a hit frame.
    profiles = _motion_profiles(scene,tables,report["wave_schedule"]["events"],True,native_portals=True,round_position=True)
    history = defaultdict(list)
    for key,birth in born.items():
        profile = profiles["profiles"][profiles["instance_profiles"][key]]
        for f,kind,row in _instance_motion_events(profile,birth["spawn_frame"],None,1):
            if f <= request["end_frame"]:
                history[f].append((kind,dict(instance_id=key,**row)))
    aura = resistance_aura(tables,scene,born,history)
    edge = []
    for frame in (2368,2369,2370,2371):
        edge.append(dict(frame=frame, root_distance=dist(aura.position(target,frame),aura.position(provider,frame)),
                         overlap=aura.overlap(provider,target,frame),bonus_at_objects=aura.bonus_bounds(target,frame)))
    assert 2.5 < edge[1]["root_distance"] < 2.6 and edge[1]["overlap"]
    assert [r["bonus_at_objects"] for r in edge] == [(0,0),(0,0),(0,30),(30,30)]
    assert aura.bonus_bounds(provider,2371) == (0,0)
    assert aura.bonus_bounds(target,2371,source_alive=lambda *_:False) == (0,30)
    assert provider in aura.finish_on_hp_zero
    for phase in ("OBJECTS","COROUTINES"):
        assert aura.bonus_bounds(target,2371,phase=phase,dead_by={provider:2371}) == (0,30)
        assert aura.bonus_bounds(target,2371,phase=phase,finished_before_hit={provider}) == (0,0)
        assert aura.bonus_bounds(target,2372,phase=phase,dead_by={provider:2371}) == (0,0)
        assert aura.bonus_bounds(target,2372,phase=phase,finished_by={provider:2371}) == (0,0)
    # Two identical living providers at the same measured position never double the bonus.
    twin = "duplicate_for_stacking_test"
    with_twin = ResistanceAura(dict(born,**{twin:born[provider]}),history,[provider,twin],aura.radii,aura.radius,aura.bonus)
    with_twin.frames[twin] = with_twin.frames[provider]
    with_twin.positions[twin] = with_twin.positions[provider]
    with_twin.first_move[twin] = with_twin.first_move[provider]
    assert with_twin.bonus_bounds(target,2371) == (30,30)
    assert with_twin.bonus_bounds(provider,2371) == (30,30)

    card = report["initial"]["cards"]["char_4046_ebnhlz"]
    cycle = report["ordinary_attack"]["profile"]
    timing = next(c["animation_seconds_at_key"] for s in report["ordinary_attack"]["scenarios"] for c in s["casts"]
                  if "animation_seconds_at_key" in c)
    release = dict(row=6,col=3,frame=2368,normal_stored=0,animation_seconds_at_key=timing)
    shots = ordinary_projectiles_for_releases(tables,scene,release,cycle,[(target,2368,0,timing)],born,history,2400)
    assert shots["status"] == "conditional_projectile_reach"
    damage = first_volley_damage(tables,scene,card,born,shots,2400,history=history,aura=aura)
    assert damage["status"] == "conditional_target_hp_upper_bounds"
    hits = []
    for scenario in damage["scenarios"]:
        for case in scenario["resistance_cases"]:
            row, = case["frames"]
            assert row["effective_resistance_interval"] == [case["resistance"]+30]*2
            hits.append(dict(face=scenario["face"],frame=row["frame"],base_or_overloaded=case["resistance"],
                             effective_resistance=row["effective_resistance_interval"],hp_upper_after=row["hp_upper_after"]))
    return dict(stage="CV-EX-7",source_request=source,end_frame=request["end_frame"],
        primary_source="https://prts.wiki/w/护障·P",native_library_sha256=DIGEST,native_calls=calls,finish_detach=detach,
        official_prefab={k:tables.source[k][DRONE] for k in ("enemy_aura_circle","enemy_aura_prefab","enemy_aura_validator")},
        flight_leg_active_ticks=travel,first_drone=born[provider],geometry=physical,entry_edge=edge,
        lin=dict(impact_frame=2223,target="w0-f3-a0-n0",options=options),
        controlled_ebenholz_release=dict(input=release,target=target,hits=hits,
            conditions=["selected_ordinary_main_packet_with_no_other_attacker",
                        "projected_route_assuming_no_external_speed_change",
                        "full_health_at_start_of_test_volley_and_no_silence"]),
        boundary="Geometry and HP intervals are projections. Prior deaths, overload and skill-induced motion can branch.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path)
    args = parser.parse_args()
    result = json.dumps(verify(),ensure_ascii=False,indent=2)+"\n"
    if args.output:
        args.output.write_text(result,encoding="utf-8")
    else:
        sys.stdout.write(result)
