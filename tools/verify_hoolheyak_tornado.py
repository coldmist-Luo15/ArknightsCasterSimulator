"""Check Ho'olheyak's pinned movement/selection clocks and replay the public S3-6 request."""
import hashlib
import json
import struct
from pathlib import Path
from zipfile import ZipFile
from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, arm64_const as reg

from arkengine.baked_mount import single
from arkengine.caster_prefabs import caster_prefab_evidence
from arkengine.fixed import ONE
from arkengine.hoolheyak_curve import tornado_scale
from arkengine.skill_recovery import _divide
from arkengine.volley_damage import _raw_f32
from arkengine.caster_prts import _records
from arkengine.caster_stage import run_caster_stage
from arkengine.opening_scene import PinnedTables
from tools.v079_instructions import check_sites
from tools.verify_mystic_rounding import DIGEST, LIB


def verify_curve(tables):
    package=Path(__file__).resolve().parents[1]/"runs/2026-11-18-core-cn2791/client.apk"
    with ZipFile(package) as archive:
        player=archive.read("lib/arm64-v8a/libunity.so")
    assert hashlib.sha256(player).hexdigest()=="67a42a4222dd35284d77e3b0986e6153a8e893dbc0413d96432b1bca0d80aa30"
    evidence=caster_prefab_evidence(tables,"char_4027_heyak",3)
    parts={r["script"]:r["fields"] for r in evidence["projectiles"]["projectile_chr_heyak_s3"]["logic"]["components"]}
    keys=parts["ScaleAtkScaleViaTimeRatioBehaviour"]["_scaleCurve"]["m_Curve"]
    lifetime=_raw_f32(parts["SimpleProjectile"]["_lifeTime"])
    vm=Uc(UC_ARCH_ARM64,UC_MODE_ARM)
    for page,size in ((0x6fd000,4096),(0x100000,4096),(0x210000,8192),(0x2fe000,8192)):
        vm.mem_map(page,size)
    vm.mem_write(0x6fd000,player[0x6fd000:0x6fe000])
    instance,key_data=0x210000,0x211000
    vm.mem_write(instance,struct.pack("<iff",-1,float("inf"),-float("inf")))
    vm.mem_write(instance+0x38,struct.pack("<Q",key_data))
    vm.mem_write(instance+0x48,struct.pack("<Q",len(keys)))
    vm.mem_write(instance+0x58,struct.pack("<ii",2,2))
    for i,k in enumerate(keys):
        slope=k["outSlope"] if isinstance(k["outSlope"],float) else float("inf")
        vm.mem_write(key_data+28*i,struct.pack("<4fI2f",k["time"],k["value"],k["inSlope"],slope,
                                          k["weightedMode"],k["inWeight"],k["outWeight"]))
    step=_raw_f32(tables.fixed_timestep())
    knee_raw=round(keys[1]["time"]*lifetime)
    ages=[*range(0,lifetime,step),knee_raw-1024,knee_raw,knee_raw+1024]
    for age in ages:
        t=single(_divide(age,lifetime)/ONE)
        vm.reg_write(reg.UC_ARM64_REG_X0,instance)
        vm.reg_write(reg.UC_ARM64_REG_X1,0)
        vm.reg_write(reg.UC_ARM64_REG_S0,struct.unpack("<I",struct.pack("<f",t))[0])
        vm.reg_write(reg.UC_ARM64_REG_LR,0x100000)
        vm.reg_write(reg.UC_ARM64_REG_SP,0x2ff000)
        vm.emu_start(0x6fd0d4,0x100000,count=2000)
        assert vm.reg_read(reg.UC_ARM64_REG_PC)==0x100000
        native=struct.unpack("<f",struct.pack("<I",vm.reg_read(reg.UC_ARM64_REG_S0)))[0]
        actual=tornado_scale(keys,age,lifetime,{"attack@min_atk_scale":0,"attack@max_atk_scale":1})
        assert _raw_f32(native)==actual,(age,t,native,actual)
    return len(ages)


def verify():
    image = LIB.read_bytes()
    if hashlib.sha256(image).hexdigest()!=DIGEST:
        raise ValueError("需要国服 V079 的 ARM64 程序")
    sites = check_sites(image,{
        "attack_scaling_and_parallel_children":{
            0x2ff4db0:"fdiv s0, s0, s9",0x2ff4e74:"fmul s0, s8, s9",
            0x2fec834:"blr x9",0x262ca5c:"bl #0x262aefc",0x262ca8c:"bl #0x2688634",
            0x2ff3494:"sub w9, w8, #2",0x2ff349c:"b.lo #0x2ff3624",0x2ff3628:"ldr s8, [x19, #0x178]",
            0x2ff3db8:"str x0, [x19, #0x120]",0x2ff769c:"ldr x2, [x20, #0x120]",
            0x2ff76a0:"mov w1, #0x13",0x2ff76a8:"bl #0x2ff6df0",0x2ff7560:"bl #0x26957f0",
            0x26967bc:"cmp w0, #1",0x26967c0:"csinc w8, w0, wzr, gt",0x2696838:"b.lt #0x26967c8"},
        "projectile_rng_age_and_behaviour_order":{
            0x2940f04:"bl #0x292aacc",0x294102c:"b #0x2695948",0x2938958:"bl #0x293f3fc",
            0x293896c:"bl #0x98a7bcc",0x2938a5c:"ldr x8, [x20, #0x150]",0x2938a80:"ldr x21, [x8, x25, lsl #3]"},
        "box_hit_then_linear_position":{
            0x2e477cc:"bl #0x3e385a4",0x2e49b10:"bl #0x3e389a8",0x2e483dc:"bl #0x2e47f50",
            0x2a1bf0c:"bl #0x9b9b42c",0x2a1bf28:"bl #0x9b16524",0x2a1bf5c:"bl #0x9b16594",0x2a1bfb4:"bl #0x9b9a3c4",
            0x2e65e74:"bl #0x27494d0",0x2e66304:"bl #0x2a319b8",0x2e66414:"bl #0x293951c",
            0x2e5a480:"sub w8, w8, #1",0x2e5a860:"bl #0x29394b4",0x2e5a88c:"fmul s2, s13, s0",
            0x2e5a898:"fadd s14, s10, s2",0x2e5c0d8:"bl #0x29396c4"},
        "first_hit_limit_and_damage_curve":{
            0x2936664:"cmp w8, w9",0x2936668:"b.ge #0x2936650",0x2936698:"add w8, w8, #1",
            0x2938fb8:"bl #0x2936d74",0x2939038:"bl #0x29499d8",0x2933c70:"bl #0x2933d24",
            0x2933c90:"bl #0x9b0b87c",0x2933cfc:"bl #0x98a2988",0x2933e04:"bl #0x98a6fa4"},
        "invalid_source_uses_cached_attack_and_still_attaches_buffs":{
            0x316b9b4:"tbz w0, #0, #0x316b9f0",0x316b9fc:"ldr x22, [x21, #0x28]",
            0x316ba54:"bl #0x316b198",0x316ba7c:"bl #0x2b7cc40",0x2b7cd48:"mov x1, xzr",
            0x2b7cd54:"bl #0x26ab34c",0x2949e44:"bl #0x2935638",0x2949e78:"mov x3, x25",
            0x2949e84:"bl #0x2750314"},
    },{0x2938000:0x10000,0x2e48000:-0x40000,0x2e58000:0,0x2a18000:-0x30000,0x2628000:-0x30000,
       0x3168000:0x50000,0x2948000:-0x40000})
    # Jump table for _moveType=4 (linear motion in its initialized direction).
    assert 0x2e5a4c0+4*image[0x9d87205+4-1]==0x2e5a81c
    root = Path(__file__).resolve().parents[1]
    request = json.loads((root/"examples/S3-6-hoolheyak-s3-x.json").read_text(encoding="utf-8"))
    result = run_caster_stage(PinnedTables(),request)
    assert result["stop"]=="horizon" and result["through_frame"]==request["end_frame"]
    hits = [e for e in result["events"] if e["kind"]=="tornado_hit"]
    assert [(e["frame"],e["target"],e["hp_after_q32"],e["levitate_applied"]) for e in hits]==[
        (1240,"w0-f0-a0-n0",0,True),(1332,"w0-f0-a0-n1",0,True)]
    assert all(e["projected_damage_q32"][0]>=e["hp_lost_q32"] for e in hits)
    return dict(library_sha256=DIGEST,prts=_records()["char_4027_heyak"]["source"]["permalink"],
                instructions=sites,native_curve_comparisons=verify_curve(PinnedTables()),request=request,replay=result)


if __name__=="__main__":
    print(json.dumps(verify(),ensure_ascii=False,indent=2))
