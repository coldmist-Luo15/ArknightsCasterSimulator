"""Verify Lin's skill clocks, hit talent and PLX-X dual-defense poll on CN V079."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
from unicorn import arm64_const as reg

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from arkengine.fixed import ONE
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.caster_runtime import default_attack
from arkengine.lin_equipment import lin_defense_profile
from arkengine.opening_scene import PackageTables, bundle_environment
from arkengine.skill_recovery import RecoveryTimer
from arkengine.skill_assets import lin_attack_modes, lin_begin, lin_hit_talent, suspendable_buff
from verify_mystic_rounding import LIB, DIGEST
from verify_skill_recovery import verify as verify_timer
from verify_wang_queues import NativeCheck


def verify():
    image = LIB.read_bytes()
    if hashlib.sha256(image).hexdigest() != DIGEST:
        raise ValueError("V079 程序 SHA-256 不符")
    windows = {0x2628000: -0x30000, 0x2688000: 0x10000, 0x2748000: -0x40000,
               0x2758000: 0, 0x26f8000: 0x30000, 0x29d8000: 0, 0x29e8000: 0x50000,
               0x2ae8000: 0x50000, 0x3158000: 0, 0x31f8000: 0x30000, 0x3208000: 0x10000,
               0x45f8000: 0x30000, 0x3e38000: 0x10000, 0x98a8000: -0x30000,
               0x44f8000: 0x30000, 0x26e8000: 0x50000, 0x2b18000: -0x30000,
               0x2a38000: 0x10000, 0x66e8000: 0x50000, 0x2e78000:0x30000,
               0x2938000:0x10000, 0x2948000:-0x40000, 0x26a8000:-0x30000, 0x2a78000:0x30000,
               0x26d8000:0, 0x7e78000:0x30000,0x29b8000:0x10000}

    def read(address, length):
        window = (address & ~65535) + 0x8000
        if window <= address < window + 0x4000:
            pos = address + windows[window]
            return bytes(x ^ 0x18 for x in image[pos:pos + length])
        return image[address:address + length]

    groups = {
        "ordinary_physical_hit_without_defense_ignore": {
            0x26aba1c:"bl #0x98a6ee4",0x26aba40:"bl #0x274cf54",0x26aba4c:"bl #0x98a6e30",
            0x26aba74:"bl #0x98aa008",0x26aba90:"bl #0x98a6e30",0x26abaa0:"bl #0x98a6ee4",
            0x26abab0:"bl #0x98a6e30",0x26abab4:"b #0x26abcfc",0x26abd20:"b #0x98aa008"},
        "ekulsr_planar_speed_then_reach_then_area_hit": {
            0x2e78c5c:"ldr w8, [x22, #0xac]",0x2e78c6c:"str w8, [x22, #0xf0]",
            0x2e78cf8:"bl #0x2e78d10",0x2e78d0c:"b #0x293b4c8",
            0x2e78e80:"fmul s0, s14, s14",0x2e78e88:"fadd s0, s0, s2",
            0x2e78e8c:"fsqrt s13, s0",0x2e78e90:"fmul s0, s1, s8",
            0x2e78ed8:"fdiv s0, s14, s13",0x2e78f24:"fmul s0, s0, s8",
            0x2e78f30:"fmul s0, s0, s2",0x2e78f38:"fadd s9, s9, s0",
            0x2e79348:"bl #0x2e78d10",0x2e79354:"bl #0x29396c4",
            0x2e793b4:"ldr x9, [x8, #0x320]",0x2e79458:"bl #0x293ba70",
            0x2e79b6c:"bl #0x29395b8",0x2e79b8c:"ldr s4, [x8, #0x6cc]",
            0x2e79ba4:"bl #0x98a4dd0",0x98a4de0:"fadd s0, s0, s1",0x98a4dec:"cset w0, ls",
            0x293b970:"b #0x2948e64",0x2948ed4:"b #0x29460a0",0x29461a4:"bl #0x2946310",
            0x2946410:"blr x9",0x2e1450c:"ldrb w8, [x19, #0x91]",0x2e145c0:"bl #0x2a1b548",
            0x2e14740:"bl #0x275b5a4",0x2e147cc:"ldr x9, [x8, #0x230]"},
        "duration_in_skill_blackboard": {0x44fae8c: "ldr s8, [x19, #0x58]", 0x44faeac: "bl #0x98a369c",
            0x44faebc: "adrp x8, #0xcb5f000", 0x44faec0: "ldr x8, [x8, #0x2e0]",
            0x44faec4: "ldr s0, [x19, #0x58]", 0x44faed0: "bl #0x431d988"},
        "disarmed": {0x2ae9d44: "bl #0x274a564", 0x274a5dc: "bl #0x274a5fc",
            0x274a670: "mov w1, #0x12", 0x274a678: "bl #0x269c6b0"},
        "button_and_skill_state": {0x29e54d8: "bl #0x2ae2788", 0x2ae2848: "mov w1, #4",
            0x6e1e43c: "b #0x45f97b4", 0x45f9494: "cmp w20, w1", 0x45f9498: "b.eq #0x45f9590",
            0x2af7278: "b #0x29d92bc", 0x29d93cc: "bl #0x29d75b8", 0x29d9520: "bl #0x29d9084",
            0x29d9548: "bl #0x2688634", 0x29dbff8: "ldr x9, [x8, #0x7b0]",
            0x29dc03c: "bl #0x2695428", 0x29dc070: "bl #0x29d8ff0",
            0x29d905c: "blr x9", 0x2af7848: "bl #0x2af75f8", 0x2af7780: "bl #0x29d0088",
            0x29e5060: "ldr x9, [x8, #0x380]", 0x29e50c4: "bl #0x29d31d8",
            0x29d386c: "bl #0x29d704c", 0x2fc4274: "mov w0, #1"},
        "scheduler": {0x2697250: "bl #0x2696da0", 0x269729c: "str x21, [x0, #0x20]!",
            0x267e300: "bl #0x268f258", 0x267e44c: "bl #0x2696c48", 0x2696cf4: "ldr x1, [x19, #0x20]",
            0x2696cfc: "bl #0x7517990", 0x2696d00: "ldr x0, [x19, #0x28]", 0x2696d44: "bl #0x2696da0",
            0x2696ffc: "cmp x9, x8", 0x2697000: "b.eq #0x269705c",
            0x2695bd0: "bl #0x26746b8", 0x2695c00: "fdiv s9, s9, s8",
            0x2695c54: "cmp w8, w9", 0x2695c5c: "b.lt #0x2695cc8"},
        "spell_and_cooldown": {0x262ca5c: "bl #0x262aefc", 0x262ca8c: "bl #0x2688634",
            0x2fc5534: "ldrb w8, [x0, #0x140]", 0x2fc5538: "cbz w8, #0x2fc5560",
            0x2fc5584: "ldr x1, [x8]", 0x2fc56b8: "cbz w8, #0x2fc57c4", 0x2fc57e8: "ldr x1, [x8]",
            0x2fc4f88: "bl #0x2750434", 0x2fc5038: "mov w1, #1", 0x2fc5048: "bl #0x26293a8",
            0x2629460: "b #0x3e385a4", 0x2fc416c: "ldr x19, [x19, #0x70]",
            0x2fc419c: "eor w8, w0, #1", 0x3e38334: "b #0x98a2e68",
            0x26dfd40: "bl #0x98a6e30", 0x26dfd64: "bl #0x98a7bd8",
            0x275cf54: "bl #0x26f3b70", 0x275cfac: "bl #0x275d094", 0x275d054: "ldr x9, [x8, #0x4e0]",
            0x2aeb208: "b #0x29d7cf4", 0x29ea0d0: "ldr x9, [x8, #0x3f0]", 0x2fc43e0: "bl #0x2750f3c"},
        "kill_refresh_attachment_and_expiry": {0x3282d20: "ldrb w9, [x19, #0x21]", 0x3282d28: "cbz w9, #0x3282d70",
            0x3282d48: "ldr x9, [x8, #0x380]", 0x3282d50: "blr x9", 0x262ca64: "bl #0x262c6e8",
            0x98a7bd8: "cmp x0, x1", 0x98a7bdc: "cset w0, le", 0x26dfd7c: "bl #0x26dd190",
            0x26dd2e0: "b #0x26dce74", 0x26f3d88: "bl #0x26dfb60", 0x26f3f4c: "bl #0x26e0074",
            0x26f3fe8: "bl #0x26e8ae4", 0x26e8d18: "bl #0x26e9a68", 0x26f4ad4: "bl #0x26dfa20",
            0x26dfad4: "bl #0x26df51c", 0x26e8a18: "bl #0x26df92c",
            0x26e0110: "mov w1, #0x20", 0x26e0120: "bl #0x26df51c"},
        "shatter_rescans_before_attaching_receiver_buff": {
            0x31435dc: "bl #0x27534a4", 0x3143778: "bl #0x2a79ae4", 0x314384c: "bl #0x2750434",
            0x31438dc: "bl #0x2a79ae4", 0x31439b0: "bl #0x2750434"},
        "kill_mark_and_selector_live_across_mode_inactivation":{
            0x29d0394:"ldr x8, [x19, #0x50]",0x29d0410:"bl #0x2628a7c",
            0x29d2c48:"ldr x0, [x20, #0x50]",0x29d2d2c:"ldr x1, [sp, #0x98]",
            0x29d2d34:"str x1, [sp, #0x80]",0x29d2d8c:"bl #0x2628354",
            0x2b4ef30:"bl #0x2628b3c",0x2628f6c:"ldrb w8, [x19, #0x48]",
            0x2628f70:"cbz w8, #0x2628f98",0x262902c:"bl #0x2629090"},
        "ordinary_barrier_receiver_uses_retained_source_after_death":{
            0x275a444:"bl #0x275a8ec",0x275a538:"blr x9",
            0x26d8304:"b #0x7e7b624",0x7e7b0c0:"ldr w0, [x20, #0x18]",0x7e7b214:"cmp w0, w8",
            0x316db54:"bl #0x9b4518c",0x316de30:"bl #0x274cec8",0x316df90:"bl #0x275a25c",
            0x2cf693c:"bl #0x275986c",0x2cf696c:"b #0x2757a6c",0x2757b10:"b #0x26d7130",
            0x2af2364:"mov w8, #0x3f800000",0x2af236c:"str w8, [x19, #0x460]",
            0x2af5108:"ldrb w8, [x0, #0x36a]",0x2af510c:"cbz w8, #0x2af5128",
            0x2af5124:"str w8, [x0, #0x460]",0x2adf5e8:"ldr s0, [x19, #0x460]"},
        "s3_death_clears_sorted_buffs_before_detaching_abilities":{
            0x27597e8:"mov w1, #1",0x27597f0:"bl #0x26f4304",0x2759814:"blr x9",0x2ae8080:"b #0x2758220",
            0x26e869c:"bl #0x26e7820",0x26e7798:"b.le #0x26e77e8",0x26f4538:"bl #0x26f4a10",
            0x26f4ac8:"bl #0x26dce74",0x26dcefc:"bl #0x26d95f8",0x26eeb28:"bl #0x26d9580",
            0x26eeb2c:"tbz w0, #0, #0x26eea10",0x26f4ad4:"bl #0x26dfa20",0x26dfad4:"bl #0x26df51c",
            0x268873c:"bl #0x26971a0",0x2697254:"tbz w0, #0, #0x2697320",0x2fc5588:"str x1, [x0, #0x18]!"},
        "checkpoint_deadlines_use_wave_and_fragment_spawn_snapshots":{
            0x29b683c:"bl #0x29b224c",0x29b22bc:"ldr q0, [x20, #0x90]",0x29b22c4:"str q0, [x19]",
            0x29bb8c4:"bl #0x266d844",0x29bb8d0:"str x0, [x20, #0x90]",
            0x29bc548:"bl #0x266d844",0x29bc560:"ldr s8, [x8, #0x10]",0x29bc58c:"bl #0x98a6d98",
            0x29bc5a0:"str x0, [x21, #0x78]",0x28fdff4:"bl #0x266d844",0x28fe00c:"bl #0x28fafdc",
            0x28fe020:"ldr x19, [sp, #8]",0x28fe050:"bl #0x98a6d98",0x28fe070:"b #0x98a7bcc",
            0x28fe124:"bl #0x266d844",0x28fe13c:"bl #0x28fafdc",0x28fe150:"ldr x19, [sp, #0x10]",
            0x28fe180:"bl #0x98a6d98",0x28fe1a0:"b #0x98a7bcc",0x98a7bd0:"cset w0, ge"},
        "damage_resistance_filters_and_scales_current_modifier": {
            0x3176438: "bl #0x292b48c", 0x3176480: "bl #0x292b8b4",
            0x3176490: "tbz w0, #0, #0x3176568", 0x3176724: "bl #0x431f254",
            0x3176730: "cbz w8, #0x31767bc", 0x3176774: "bl #0x98aa008",
            0x31767fc: "bl #0x98a6ee4", 0x317680c: "bl #0x292c678"},
        "natural_mode_buff_expires_and_dispatches_finish_in_owner_update": {
            0x26dfd6c: "mov w1, #1", 0x26dcefc: "bl #0x26d95f8",
            0x26dcf28: "b #0x26dd0ec", 0x26dd168: "bl #0x26de09c",
            0x26f3fe8: "bl #0x26e8ae4", 0x26e8d18: "bl #0x26e9a68",
            0x26e9b38: "b #0x26f4a10", 0x26f4ad4: "bl #0x26dfa20",
            0x26dfad4: "bl #0x26df51c"},
        "s2_shatter_uses_buff_owner_position_in_source_attack_selector": {
            0x31433b8:"ldr w1, [x20, #0x14]",0x31433c4:"bl #0x30e0768",0x31433cc:"mov x24, x0",
            0x31435dc:"bl #0x27534a4",0x3143770:"mov x1, x24",0x3143778:"bl #0x2a79ae4",
            0x2a79b04:"mov x20, x1",0x2a79b8c:"mov x0, x20",0x2a79b94:"bl #0x2b5b284",
            0x2a79bcc:"mov v0.16b, v8.16b",0x2a79bd0:"mov v1.16b, v9.16b",0x2a79bd8:"br x2"},
        "walking_enemy_stun_state": {0x2b10324: "bl #0x2b52eac", 0x2b52f34: "bl #0x275ce70",
            0x2b157fc: "bl #0x2b05464", 0x2b158b8: "b #0x82b2548", 0x2b159d4: "bl #0x274a27c",
            0x2b159e0: "mov w1, #4", 0x2b1942c: "bl #0x274a27c", 0x2b19430: "tbz w0, #0, #0x2b19444",
            0x2b19498: "mov w1, wzr", 0x29315fc: "bl #0x2931610",
            0x2a04e48: "bl #0x274eca8", 0x2a04ea4: "bl #0x2749b60", 0x2a04ecc: "bl #0x2627a70",
            0x2a04f0c: "b #0x2628a7c", 0x2a04f30: "b #0x2628b3c"},
        "damage_event": {0x275e2e8: "bl #0x26fb378", 0x26fb5b8: "bl #0x26e15c0", 0x26e1654: "mov w1, #0xa",
            0x31f8838: "ldrb w0, [x19, #0x58]", 0x320812c: "bl #0x431f254", 0x320814c: "bl #0x266d908",
            0x320818c: "b #0x292b098", 0x31582e4: "bl #0x292e2d8", 0x31583a0: "bl #0x275a25c"},
    }
    groups["group_receiver_order"] = {
        0x2fa4574:"bl #0x2631ff0", 0x2a63f0c:"bl #0x2a34c74", 0x2a6403c:"ldr x9, [x8, #0x3c0]",
        0x2a38cac:"cbz w8, #0x2a38cb8", 0x2a38cb8:"mov w8, #0x80", 0x2a38cbc:"str w8, [x19, #0x118]",
        0x2a37634:"ldr w0, [x19, #0x118]", 0x2a38980:"bl #0x2a3efd4", 0x2a3f138:"bl #0x66e8a58",
        0x2a3f1b0:"bl #0x66e90a4", 0x66e8e34:"bl #0x7eeec84", 0x66e8e58:"cmp w0, w21",
        0x66e8e8c:"bl #0x7eeef1c", 0x66e8f4c:"bl #0x7eee84c", 0x66e904c:"add w21, w21, #1",
        0x66e9488:"bl #0x7eeec84", 0x66e95a0:"bl #0x7eee84c", 0x7eeed5c:"bl #0x84c1d0c",
        0x7eeed60:"cmp w0, #0", 0x7eeed64:"b.le #0x7eeedf4", 0x7eeee40:"bl #0x72b0c64",
        0x2631d98:"mov w23, wzr", 0x2631da4:"b.ge #0x2631ecc", 0x2631db0:"bl #0x727a8cc",
        0x2631dbc:"tbz w0, #0, #0x2631ebc", 0x2631e14:"ldr x9, [x8, #0x620]", 0x2631e24:"blr x9"}
    cs = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    for group in groups.values():
        for address, target in group.items():
            ins, = cs.disasm(read(address, 4), address)
            if f"{ins.mnemonic} {ins.op_str}" != target:
                raise ValueError(f"{address:#x} {ins.mnemonic} {ins.op_str}")
    if struct.unpack_from("<f",image,0x9d7e6cc)[0] != 0.10000000149011612:
        raise ValueError("轰击者炮弹的平面到达半径变动")
    tables = PackageTables()
    skins = tables.read("excel/skin_table.json")["charSkins"]
    key = "char_4080_lin"
    skin_names = sorted({s["battleSkin"]["skinOrPrefabId"].lower() for s in skins.values()
                         if s["charId"] == key and not s["battleSkin"]["overwritePrefab"]})
    profiles = {skin: lin_begin(tables, dict(operator_id=key, battle_skin=skin)) for skin in skin_names}
    binding = suspendable_buff(tables, "skchr_lin_3")
    modes = lin_attack_modes(tables)
    default_attack(tables,key)
    actor=tables.source["caster_prefabs"][key]
    actor_raw,_=tables.verified_bundle(actor["member"])
    root=bundle_environment(actor_raw).container[actor["container"]].deref()
    actor_components=[obj.read_typetree() for obj in root.assets_file.objects.values()
                      if obj.type.name=="MonoBehaviour"]
    character,=(f for f in actor_components if "_useSpecificDeadAnim" in f)
    if character["_useSpecificDeadAnim"]:
        raise ValueError("林的阵亡回收时间已改用专属死态动画")
    active_talent={f["_metadata"]["namedAsAlias"]:f for f in actor_components
                   if isinstance(f.get("_metadata"),dict) and "_waitForCasting" in f}
    for alias in ("lin_t_1_s_3","lin_t_1_s_3[common]"):
        ability=active_talent[alias]
        if ability["_waitForCasting"] or ability["_preDelay"] or ability["_waitForAttackEvent"]:
            raise ValueError("林 S3 的天赋施法等待路径已变化")
    card = dict(operator_id=key, elite=2, level=90, module_ids=["uniequip_002_lin"], module="PLX-X", module_level=3)
    talent = {p: lin_hit_talent(tables, {**card, "potential": p}) for p in [2, 3]}
    unit=tables.read("excel/character_table.json")[key]
    s1=resolve_caster_loadout(tables,key,1,"X")
    idle,half,interval=lin_defense_profile(tables,unit,s1["module_phase"],s1)
    clock=verify_timer(buff_trigger=True,buff_period_seconds=interval)
    expected=clock["checks"][0]["trigger_ticks"]
    poll=RecoveryTimer(clock["period_q32"])
    actual=[n for n in range(1,341) if poll.advance(clock["step_q32"])]
    if (idle!=(2.15,25) or half!=(1,10) or expected[:4]!=[3,6,9,12]
            or expected[102:106]!=[309,313,316,319] or actual!=expected):
        raise ValueError("林 S1 的 X 双抗或者 30 Hz 轮询顺序已变化")
    raw, source = tables.verified_bundle("config/buff_template_holder.ab")
    holder, = (o for o in bundle_environment(raw).objects if o.type.name == "MonoBehaviour")
    shields = {}
    for temp in holder.read_typetree()["_templates"]:
        if temp["templateKey"].startswith("lin_t_1"):
            events = temp["eventToActions"]["_items"]
            if temp["templateKey"] in ("lin_t_1_s_3[refresh]","lin_t_1[disable]") and temp["onEventPriority"]!=0:
                raise ValueError("林的击杀刷新与破盾状态不再同优先级")
            if any("+ModifySp" in e["value"]["SerializedState"] for e in events):
                raise ValueError("林的护盾模板存在独立技力节点")
            shields[temp["templateKey"]] = [e["key"] for e in events]
    vm = NativeCheck(None)
    for page in [0x2695000, 0x3e38000, 0x98a6000, 0x98a7000, 0x98a2000, 0x98aa000]:
        vm.write(page, read(page, 4096))
    for page in (0xd360000, 0xd383000):
        vm.write(page, b"\1" * 4096)
    for index, slot in enumerate([0xcaf1350, 0xcad4290, 0xca92a08]):
        addr, klass = 0x220000 + 8 * index, 0x221000 + 0x1000 * index
        vm.q(slot, addr)
        vm.q(addr, klass)
        vm.q(klass + 0xe0, 1)
        vm.q(klass + 0xb8, 0x226000)
    vm.q(0x226000, 42950)
    vm.q(0xcb10d68, 0x228000)
    vm.q(0x228000, 0)
    timer, waiter, stop = 0x230000, 0x231000, 0x100000
    def execute(start, end, **registers):
        vm.cpu.reg_write(reg.UC_ARM64_REG_SP, 0x2ff000)
        vm.cpu.reg_write(reg.UC_ARM64_REG_LR, stop)
        for name, value in registers.items():
            vm.put(int(name[1:]), value)
        vm.cpu.emu_start(start, end, count=750)
        if vm.cpu.reg_read(reg.UC_ARM64_REG_PC) != end:
            raise ValueError(f"V079 计时器未到预期位置 {start:#x}")
        return vm.get(0)
    # Run the eight float-wait iterator resumes. The eighth completes the stack.
    vm.cpu.mem_write(waiter + 0x24, struct.pack("<II", 8, 0))
    for i in range(1, 9):
        execute(0x2695c44, 0x2695cc8 if i < 8 else 0x2695c60, x19=waiter)
    step = int(tables.fixed_timestep() * ONE)
    vm.q(timer + 0x10, 30 * ONE)
    vm.q(timer + 0x18, 30 * ONE)
    regular = []
    for n in range(1, 902):
        execute(0x3e388e4, stop, x0=timer, x1=step)
        if n >= 899:
            raw_value, = struct.unpack("<q", vm.cpu.mem_read(timer + 0x18, 8))
            ready = execute(0x3e382dc, stop, x0=timer)
            regular.append(dict(tick=n, remaining_q32=raw_value, ready=ready == 1))
    if regular[-2:] != [dict(tick=900, remaining_q32=122880, ready=False),
                          dict(tick=901, remaining_q32=0, ready=True)]:
        raise ValueError("林 S3 普通冷却器的30秒到期边界错误")
    return dict(library_sha256=DIGEST, checked={g: {hex(a): v for a, v in row.items()} for g, row in groups.items()},
                profiles=profiles, binding=binding, attack_modes=modes, hit_talent=talent,
                s1_x_defense=dict(idle=idle,half=half,period_seconds=interval,trigger_local_ticks=expected),
                shield_template_event_keys=shields, buff_source=source, prefab_source=tables.source,
                begin_iterator_resumes=8, regular_cooldown=regular,
                relative_frames=dict(input=0, cast_and_sp_cost=7, self_mode_buff=8, natural_end=909),
                conditions=["uninterrupted deterministic normal battle", "living and available owner", "no time scaling"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    value = json.dumps(verify(), ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(value, encoding="utf8")
    else:
        print(value)
