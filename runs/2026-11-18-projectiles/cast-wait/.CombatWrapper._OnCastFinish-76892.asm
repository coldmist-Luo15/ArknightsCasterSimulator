; candidate: .CombatWrapper._OnCastFinish
; image=Assembly-CSharp.dll metadata_id=76892 token=0x6012c5d
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002a26c94  f80f1cf8  str      x24, [sp, #-0x40]!
0000000002a26c98  f75b01a9  stp      x23, x22, [sp, #0x10]
0000000002a26c9c  f55302a9  stp      x21, x20, [sp, #0x20]
0000000002a26ca0  f37b03a9  stp      x19, x30, [sp, #0x30]
0000000002a26ca4  572305b0  adrp     x23, #0xce8f000
0000000002a26ca8  98e304b0  adrp     x24, #0xc697000
0000000002a26cac  e8c26039  ldrb     w8, [x23, #0x830]
0000000002a26cb0  180747f9  ldr      x24, [x24, #0xe08]
0000000002a26cb4  f503032a  mov      w21, w3
0000000002a26cb8  f403022a  mov      w20, w2
0000000002a26cbc  f30301aa  mov      x19, x1
0000000002a26cc0  f60300aa  mov      x22, x0
0000000002a26cc4  28010037  tbnz     w8, #0, #0x2a26ce8
0000000002a26cc8  80e304b0  adrp     x0, #0xc697000
0000000002a26ccc  000447f9  ldr      x0, [x0, #0xe08]
0000000002a26cd0  245de597  bl       #0x237e160
0000000002a26cd4  c0e30490  adrp     x0, #0xc69e000
0000000002a26cd8  00b042f9  ldr      x0, [x0, #0x560]
0000000002a26cdc  215de597  bl       #0x237e160
0000000002a26ce0  28008052  mov      w8, #1
0000000002a26ce4  e8c22039  strb     w8, [x23, #0x830]
0000000002a26ce8  080340f9  ldr      x8, [x24]
0000000002a26cec  085d40f9  ldr      x8, [x8, #0xb8]
0000000002a26cf0  005140f9  ldr      x0, [x8, #0xa0]
0000000002a26cf4  600100b4  cbz      x0, #0x2a26d20
0000000002a26cf8  a4020012  and      w4, w21, #1
0000000002a26cfc  e10316aa  mov      x1, x22
0000000002a26d00  e20313aa  mov      x2, x19
0000000002a26d04  e303142a  mov      w3, w20
0000000002a26d08  f37b43a9  ldp      x19, x30, [sp, #0x30]
0000000002a26d0c  f55342a9  ldp      x21, x20, [sp, #0x20]
0000000002a26d10  f75b41a9  ldp      x23, x22, [sp, #0x10]
0000000002a26d14  e5031faa  mov      x5, xzr
0000000002a26d18  f80744f8  ldr      x24, [sp], #0x40
0000000002a26d1c  eb219714  b        #0x4fef4c8 ; XLua.DelegateBridge.__Gen_Delegate_Imp3021
0000000002a26d20  d8e30490  adrp     x24, #0xc69e000
0000000002a26d24  18b342f9  ldr      x24, [x24, #0x560]
0000000002a26d28  e00316aa  mov      x0, x22
0000000002a26d2c  dfa20039  strb     wzr, [x22, #0x28]
0000000002a26d30  1f8c01f8  str      xzr, [x0, #0x18]!
0000000002a26d34  e1031faa  mov      x1, xzr
0000000002a26d38  f75ce597  bl       #0x237e114
0000000002a26d3c  e00316aa  mov      x0, x22
0000000002a26d40  1f0c02f8  str      xzr, [x0, #0x20]!
0000000002a26d44  e1031faa  mov      x1, xzr
0000000002a26d48  f35ce597  bl       #0x237e114
0000000002a26d4c  e00316aa  mov      x0, x22
0000000002a26d50  cefbff97  bl       #0x2a25c88 ; .CombatWrapper.get_mainCombat
0000000002a26d54  080340f9  ldr      x8, [x24]
0000000002a26d58  f70300aa  mov      x23, x0
0000000002a26d5c  09e140b9  ldr      w9, [x8, #0xe0]
0000000002a26d60  69000035  cbnz     w9, #0x2a26d6c
0000000002a26d64  e00308aa  mov      x0, x8
0000000002a26d68  3e5de597  bl       #0x237e260
0000000002a26d6c  e00313aa  mov      x0, x19
0000000002a26d70  e10317aa  mov      x1, x23
0000000002a26d74  e2031faa  mov      x2, xzr
0000000002a26d78  d8e5b595  bl       #0x97a04d8
0000000002a26d7c  a0020036  tbz      w0, #0, #0x2a26dd0
0000000002a26d80  e00316aa  mov      x0, x22
0000000002a26d84  c1fbff97  bl       #0x2a25c88 ; .CombatWrapper.get_mainCombat
0000000002a26d88  080340f9  ldr      x8, [x24]
0000000002a26d8c  f70300aa  mov      x23, x0
0000000002a26d90  09e140b9  ldr      w9, [x8, #0xe0]
0000000002a26d94  69000035  cbnz     w9, #0x2a26da0
0000000002a26d98  e00308aa  mov      x0, x8
0000000002a26d9c  315de597  bl       #0x237e260
0000000002a26da0  e00317aa  mov      x0, x23
0000000002a26da4  e1031faa  mov      x1, xzr
0000000002a26da8  e2031faa  mov      x2, xzr
0000000002a26dac  cbe5b595  bl       #0x97a04d8
0000000002a26db0  00010036  tbz      w0, #0, #0x2a26dd0
0000000002a26db4  e00316aa  mov      x0, x22
0000000002a26db8  b4fbff97  bl       #0x2a25c88 ; .CombatWrapper.get_mainCombat
0000000002a26dbc  c00100b4  cbz      x0, #0x2a26df4
0000000002a26dc0  a2020012  and      w2, w21, #1
0000000002a26dc4  e103142a  mov      w1, w20
0000000002a26dc8  e3031faa  mov      x3, xzr
0000000002a26dcc  05abec97  bl       #0x25519e0 ; Torappu.Battle.Ability.UpdateCooldownWhenFinish
0000000002a26dd0  330100b4  cbz      x19, #0x2a26df4
0000000002a26dd4  7f0e02f8  str      xzr, [x19, #0x20]!
0000000002a26dd8  e00313aa  mov      x0, x19
0000000002a26ddc  f37b43a9  ldp      x19, x30, [sp, #0x30]
0000000002a26de0  f55342a9  ldp      x21, x20, [sp, #0x20]
0000000002a26de4  f75b41a9  ldp      x23, x22, [sp, #0x10]
0000000002a26de8  e1031faa  mov      x1, xzr
0000000002a26dec  f80744f8  ldr      x24, [sp], #0x40
0000000002a26df0  c95ce517  b        #0x237e114
0000000002a26df4  245de597  bl       #0x237e284
