"""Check the V079 calls and timer branches behind Nymph's receiver and Marcille's card."""
from hashlib import sha256

from tools.verify_mystic_rounding import DIGEST, LIB
from tools.v079_instructions import check_sites


def verify():
    image = LIB.read_bytes()
    if sha256(image).hexdigest() != DIGEST:
        raise ValueError("V079 libil2cpp.so 文件摘要不匹配")
    groups = {
        "marcil_owner_check_before_later_projectile": {
            0x26f3c40:"bl #0x8b56668",0x26f3d88:"bl #0x26dfb60",
            0x26f3e2c:"bl #0x8b56668",0x26f3f4c:"bl #0x26e0074",
            0x26e0110:"mov w1, #0x20",0x26e0120:"bl #0x26df51c",
            0x26dab14:"bl #0x431f254",0x26dab64:"bl #0x3e385a4",0x26dabf8:"bl #0x3e38870",
            0x3079dfc:"bl #0x3079e20",0x3079f9c:"bl #0x2750434",
            0x2fd9e70:"ldrb w8, [x20, #0x244]",0x2fd9e74:"cbz w8, #0x2fda07c",
            0x2fda084:"bl #0x2ff6fbc",0x2ff7860:"bl #0x2695760",
            0x26965f0:"cmp w0, #1",0x26965f4:"csinc w8, w0, wzr, gt"},
        "buff_first_tick_and_precise_advance": {
            0x26da15c: "bl #0x3e38bc8", 0x26dab58: "ldrb w2, [x8, #0xa0]", 0x26dab64: "bl #0x3e385a4",
            0x3e3855c: "tbz w20, #0, #0x3e38568", 0x3e38590: "str x0, [x19, #0x18]",
            0x26f3c40: "bl #0x8b56668", 0x26f3d88: "bl #0x26dfb60",
            0x26dfca4: "ldp x9, x2, [x8, #0x190]", 0x26dfcd0: "ldp x9, x1, [x8, #0x1b0]",
            0x26dfcdc: "bl #0x26dccd8", 0x3e38d44: "bl #0x98a6d98",
        },
        "derived_buff_attachment": {
            0x31450a0: "bl #0x26ebe98", 0x3145104: "bl #0x26ded64", 0x3145108: "mov w19, #1",
            0x31450ac: "cbnz x0, #0x31450d4", 0x31450b0: "ldrb w8, [x19, #0x23]",
            0x31450b4: "cbz w8, #0x31450d4", 0x31450cc: "bl #0x26dce74",
            0x26dedf0: "cbz x20, #0x26dee2c",
        },
        "nymph_buff_reads_recycled_source_before_elemental_packet": {
            0x2ae2cb8:"mov w9, #6", 0x2ae2cbc:"mov w10, #4", 0x2ae2cc0:"csel w22, w10, w9, ne",
            0x2ae6f60:"b #0x27577a4", 0x27578f0:"b #0x2cf68a0",
            0x2cf693c:"bl #0x275986c", 0x2cf695c:"tbnz w8, #0, #0x2cf6970",
            0x2cf697c:"b #0x27579f0", 0x2757a68:"b #0x26d70d8",
            0x26d72c8:"str wzr, [x19, #0x18]", 0x26e4ff0:"bl #0x26d8278",
            0x26e5000:"bl #0x271c038", 0x26d82f4:"add x0, x19, #0x18",
            0x26d8304:"b #0x7e7b624", 0x7e7b214:"cmp w0, w8", 0x7e7b218:"cset w0, eq",
            0x7e7b644:"bl #0x7e7b018", 0x7e7b648:"tbz w0, #0, #0x7e7b654",
            0x7e7b654:"mov x0, xzr", 0x316da94:"bl #0x30e0768", 0x316db54:"bl #0x9b4518c",
            0x316db58:"tbz w0, #0, #0x316db94", 0x316db60:"ldr x23, [x20, #0x68]",
            0x316db70:"mov w0, wzr", 0x316db88:"bl #0x98a7bc0",
            0x98a7bc4:"cset w0, lt", 0x316db90:"tbnz w0, #0, #0x316db10",
            0x316e4c0:"mov w0, #-1", 0x316e4cc:"str x0, [x19, #0x68]",
            0x3130de0:"ldr w1, [x19, #0x24]", 0x3130dec:"bl #0x30e0768",
            0x3130e14:"bl #0x9b4518c", 0x3130e18:"tbnz w0, #0, #0x3130cd8",
            0x3130cd8:"mov w0, #1", 0x3130e34:"bl #0x2751358"},
        "nymph_card_override_and_source_filtered_break_finish": {
            0x26daf74:"bl #0x2adc4b0", 0x26daf98:"mov w2, w21", 0x26dafa0:"bl #0x98be2a0",
            0x26dafac:"bl #0x26d7e7c", 0x26dafc8:"bl #0x26dbd54",
            0x26d9f70:"cmp w21, w0", 0x26d9f7c:"bl #0x26d7f10", 0x26d9fc4:"neg w0, w0",
            0x26e80e4:"bl #0x26d98f4", 0x26e80ec:"mov w1, wzr", 0x26e80f4:"mov w1, #1",
            0x26e8100:"bl #0x26d95f8", 0x26fc95c:"bl #0x26d9adc",
            0x26fc960:"tbnz w0, #0, #0x26fc860", 0x26fc968:"bl #0x26e3708",
            0x26ea760:"bl #0x26d8278", 0x26ea788:"and w8, w0, w22", 0x26ea78c:"tbnz w8, #0, #0x26ea7c0",
            0x26ea7e4:"bl #0x8f1e034", 0x26ea7f4:"bl #0x26dce74"},
        "nymph_y_aura_retimes_its_source": {
            0x327746c:"bl #0x30e0768",0x32774b0:"bl #0x27483bc",0x32774bc:"cbz w8, #0x32774e4",
            0x3131e74:"bl #0x26dcf3c",0x275d554:"bl #0x2749f74",0x275d57c:"b #0x275d7b8",
            0x275d874:"bl #0x275d094",0x275d880:"bl #0x2749e88",0x275d130:"tbnz w0, #0, #0x275d1b4",
            0x275d8d0:"b #0x3e38658"},
        "nymph_attack_speed_rescales_cooldown": {
            0x275d508:"bl #0x274ca04",0x275d530:"ldr x9, [x8, #0x500]",0x2fbebe0:"bl #0x2ff36c0",
            0x274ca84:"bl #0x274cac4",0x274ca90:"bl #0x274cb50",0x274cac0:"b #0x26ac594",
            0x2ff3780:"bl #0x3e38724",0x3e38734:"bl #0x3e38348",0x3e38738:"str x19, [x20, #0x10]",
            0x3e387fc:"str x0, [x19, #0x18]",0x2ff6cd4:"bl #0x2627868"},
        "deck_shared_data": {
            0x2a076e8: "bl #0x3e385a4", 0x2a0772c: "bl #0x431d988", 0x2722fb4: "bl #0x2a078c4",
            0x2a07954: "bl #0x27258e4", 0x2a07970: "cmp w21, #2", 0x2a07998: "b #0x3e38810",
            0x2a07a20: "bl #0x3e385a4", 0x2a07a38: "bl #0x3e389a8", 0x3e38a6c: "bl #0x98a2800",
            0x2a07a78: "bl #0x3e385a4", 0x2a07a90: "b #0x2a07aac", 0x2a07b5c: "bl #0x431d988",
        },
        "marcil_power_attack_search": {
            0x2acbc24:"ldrb w8, [x19, #0x60]", 0x2acbc44:"bl #0x274bfd0", 0x2acbc78:"bl #0x98a7bb4",
            0x98a7bb8:"cset w0, gt", 0x2acbcfc:"bl #0x2ac43e4",
        },
        "natural_sp_base_and_aura": {
            0x2755ecc:"bl #0x2698580", 0x2755ef0:"bl #0x44fa684", 0x2755efc:"mov w0, wzr",
            0x2755f00:"bl #0x66af6c0", 0x2755f20:"ldr s11, [x9, #0x20]", 0x2755f4c:"mov w1, #0xe",
            0x2755f50:"mov w3, #1", 0x2755f5c:"bl #0x2698d2c", 0x274a004:"bl #0x2698f08",
            0x274a010:"bl #0x274d85c", 0x274a040:"b #0x98a6ee4", 0x275d848:"bl #0x3e38244",
            0x275d874:"bl #0x275d094", 0x275d880:"bl #0x2749e88", 0x275d8fc:"bl #0x98a6fa4",
            0x275d914:"mov w2, #1", 0x275d920:"b #0x3e385a4", 0x275d934:"b #0x275f7d0",
            0x3e38854:"mov w0, #-1", 0x3e38860:"stp x0, x0, [x19, #0x10]",
            0x275d12c:"bl #0x274dee0", 0x275d150:"bl #0x3e38d64", 0x275d1b0:"b #0x275f8bc",
            0x275f9b0:"b #0x274c06c", 0x275c0ec:"tbnz w0, #0, #0x275c274",
        },
    }
    return check_sites(image, groups, {0x26d8000:0,0x26e8000:0x50000,0x3e38000:0x10000,0x2ac8000:-0x40000,0x2748000:-0x40000,
                                      0x3078000:0x30000,0x2fd8000:0,0x7e78000:0x30000})


if __name__ == "__main__":
    for name, checked in verify().items():
        print(name, len(checked))
