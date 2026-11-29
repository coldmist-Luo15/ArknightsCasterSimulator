"""Check the V079 lasso and run S3-6 through the skill's first unblocked SP update."""
import hashlib
import json

from arkengine.caster_prts import _records
from arkengine.caster_stage import run_caster_stage
from arkengine.opening_scene import PinnedTables
from tools.v079_instructions import check_sites
from tools.verify_mystic_rounding import LIB, DIGEST


def verify():
    image=LIB.read_bytes()
    assert hashlib.sha256(image).hexdigest()==DIGEST
    sites=check_sites(image,{
        "s1_single_target_fly_first":{0x2a6d15c:"bl #0x2a3efd4",
            0x2a6d204:"cmp w0, #1",0x2a6d210:"cbz w8, #0x2a6d390",
            0x2a6d3bc:"bl #0x2a6d818",0x2a6d3c4:"tbnz w0, #0, #0x2a6d3d8",
            0x2a6d3f8:"bl #0x2a6d818",0x2a6d3fc:"tbnz w0, #0, #0x2a6d410",
            0x2a6d40c:"bl #0x7519a38",0x2a6d8d4:"bl #0x2748cd4",0x2a6d8d8:"cmp w0, #1"},
        "s1_direct_buff_and_switch_after_attack_finishes":{
            0x29e5060:"ldr x9, [x8, #0x380]",0x29e5068:"blr x9",0x29e50c4:"bl #0x29d31d8",
            0x2ff3780:"bl #0x3e38724",0x2af7068:"bl #0x2aed298",0x2aed4c0:"b #0x270513c",
            0x3158c40:"bl #0x2b4abc4",0x2af7100:"b #0x2af6a08",0x2af6aac:"bl #0x2ae9cbc",
            0x2af6abc:"bl #0x2af6494"},
        "fragility_aura_contact_retry_and_motion":{0x2ff8860:"bl #0x2ad49f4",
            0x2ad4a5c:"b #0x2a79334",0x2a79334:"ldr w0, [x0, #0x48]",0x2a7933c:"b #0x2b7bea4",
            0x2a6cc6c:"ldp w1, w2, [x21, #4]",0x2a6cc7c:"bl #0x2b7c13c",
            0x2b7c1c8:"bl #0x2748cd4",0x2b7c1d0:"lsl w8, w8, w0",0x2b7c1d4:"and w8, w8, w21",
            0x2ff79a0:"mov w8, #0xa",0x2ff7a60:"bl #0x2ff7a90",0x2ff7ba4:"mov w2, wzr",
            0x2ff9f30:"b #0x2ffaa7c",0x2ffab5c:"b #0x267d928",0x2ffa22c:"b #0x2ffab74",
            0x2ff9910:"bl #0x2ff99c8",0x2ff9914:"tbz w0, #0, #0x2ff99b0",
            0x2ffa5b4:"b #0x2ffac6c",0x2ffac80:"bl #0x3e38204",0x2ffac94:"bl #0x3e38224",
            0x2ffaca0:"b #0x2ffacb0",0x2ffae00:"blr x9",0x2ffae04:"tbz w0, #0, #0x2ffae38",
            0x2ff9688:"bl #0x2750930",0x2ff9740:"bl #0x2750e9c",
            0x26da15c:"bl #0x3e38bc8",0x26dab64:"bl #0x3e385a4",0x26dfca4:"ldp x9, x2, [x8, #0x190]",
            0x26dfcd0:"ldp x9, x1, [x8, #0x1b0]",0x26dfcdc:"bl #0x26dccd8",
            0x3e38d44:"bl #0x98a6d98",0x32655cc:"bl #0x2748cd4"},
        "harpoon_move_and_reach":{0x2e6b87c:"fmul s0, s8, s9",0x2e6b888:"fcmp s10, s0",
            0x2e6b894:"cbz w8, #0x2e6b944",0x2e6b8ec:"bl #0x29396c4",0x2e6b8f8:"bl #0x293ba70",
            0x2e6baf8:"b #0x293bb2c",0x293bc78:"bl #0x98a4ea4"},
        "hit_and_link_lifetime":{0x2937198:"bl #0x2938ee4",0x2937230:"b #0x2688634",0x293923c:"strb w9, [x21, #0x1d0]",
            0x2939288:"str x1, [x0, #0x18]!",0x2937c54:"bl #0x2935b24",0x2937c94:"bl #0x29364a4",
            0x2936554:"bl #0x98a6e30",0x2936560:"bl #0x293f3fc",0x293896c:"bl #0x98a7bcc",
            0x2937cec:"bl #0x661d7b8",0x661d8dc:"ldr x9, [x8, #0x3c0]",0x2937d54:"bl #0x29357f8",
            0x29358a8:"b #0x26d70d8",0x26d712c:"b #0x49d2888"},
        "lasso_surviving_receiver_check":{0x2937cfc:"bl #0x661d7b8",0x2937d08:"bl #0x29374e8",
            0x2937638:"b #0x2b3b680",0x29376d4:"bl #0x27484c4",0x29376dc:"mov w1, #0x1c",
            0x29376e4:"bl #0x269c6b0",0x29376e8:"eor w8, w0, #1",0x2937d0c:"tbz w0, #0, #0x2937d50"},
        "receiver_periodic_before_expiry_and_owner_finish":{0x26e8a18:"bl #0x26df92c",0x26dfcdc:"bl #0x26dccd8",
            0x26dfd40:"bl #0x98a6e30",0x26dfd64:"bl #0x98a7bd8",0x27597f0:"bl #0x26f4304",
            0x26f4538:"bl #0x26f4a10",0x26f4ad4:"bl #0x26dfa20",0x26dfad4:"bl #0x26df51c"},
        "coroutines_append_and_ascending_snapshot":{0x2697250:"bl #0x2696da0",0x269729c:"str x21, [x0, #0x20]!",
            0x2696cfc:"bl #0x7517990",0x2696d44:"bl #0x2696da0",0x2696d80:"add w20, w20, #1",
            0x2696f0c:"and x1, x22, #0xffffffffffffff00",0x2696f6c:"tbz w22, #0, #0x2696fdc"},
        "start_order_end_events_and_sp_gate":{0x262c688:"bl #0x262aefc",0x262c6b8:"bl #0x2688634",0x3074144:"bl #0x2688634",
            0x2fbee70:"bl #0x26957f0",0x2fbea94:"bl #0x29355d0",0x2fbeef0:"mov w1, #0x14",0x2fbefc8:"mov w1, #0x15",
            0x2fbefd4:"bl #0x2ff6df0",0x3074c38:"strb w8, [x19, #0xa2]",0x3074cf0:"ldrb w8, [x0, #0xa2]",
            0x3074ec4:"strb wzr, [x20, #0xa2]",0x3074f1c:"bl #0x6cdbde4",0x307555c:"blr x9",
            0x3075564:"bl #0x2695428",0x3074cf8:"cset w0, eq",0x2695ee8:"stp w8, wzr, [x19, #0x30]",
            0x2695f1c:"mov w0, #1",0x2695e68:"blr x9",0x2695e6c:"tbz w0, #0, #0x2695e84",
            0x3075090:"bl #0x26954c0",0x3075338:"str s0, [x19, #0x40]",0x3075498:"bl #0x2695428",
            0x3074ea0:"cbnz x20, #0x30751ec",0x3075214:"mov w1, #0x15",0x2634bcc:"mov w0, w21",
            0x29d9e8c:"bl #0x2aedcb4",0x2627d54:"b #0x2627d58",0x29d3d68:"ldrb w8, [x19, #0x98]"},
    },{0x2e68000:0x50000,0x2938000:0x10000,0x26e8000:0x50000,0x29d8000:0,0x2758000:0,
       0x2ff8000:0x30000,0x2a78000:0x30000,0x2b78000:0x10000,0x26d8000:0,0x3e38000:0x10000,
       0x2ae8000:0x50000,0x3158000:0})
    request=dict(scene_model="caster_combat",stage_id="sub_03-3-1",squad=[dict(operator="雪绒",skill=2,module="Y")],
        actions=[dict(operator_id="char_466_qanik",frame=670,row=6,col=3,direction="DOWN"),
                 dict(kind="skill",operator_id="char_466_qanik",frame=1370,phase="after_tick")],
        clock=dict(fragment_start_frame=490,cost_input_order="cost_before_input",spawn_schedule="native_wave"),
        movement=dict(first_born_tick_delay_frames=1),end_frame=1450)
    result=run_caster_stage(PinnedTables(),request)
    assert result["status"]=="cast_ended"
    assert [e["frame"] for e in result["events"] if e["kind"]=="link_arts"]==[1387,1402,1417]
    assert [e["frame"] for e in result["events"] if e["kind"]=="qanik_fragility_applied"]==[1381]
    assert [k for k,v in result["hp_q32"].items() if not v]==["w0-f1-a0-n0","w0-f1-a0-n1"]
    assert result["first_recovery_tick"]==1427
    return dict(library_sha256=DIGEST,prts=_records()["char_466_qanik"]["source"]["permalink"],
                instructions=sites,request=request,replay=result)


if __name__=="__main__":
    print(json.dumps(verify(),ensure_ascii=False,indent=2))
