; candidate: Torappu.Battle.Enemy.InterruptLastAbilityIfNot
; image=Assembly-CSharp.dll metadata_id=76422 token=0x6012a87
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002a04cbc  f80f1cf8  str      x24, [sp, #-0x40]!
0000000002a04cc0  f75b01a9  stp      x23, x22, [sp, #0x10]
0000000002a04cc4  f55302a9  stp      x21, x20, [sp, #0x20]
0000000002a04cc8  f37b03a9  stp      x19, x30, [sp, #0x30]
0000000002a04ccc  572405f0  adrp     x23, #0xce8f000
0000000002a04cd0  d6e80490  adrp     x22, #0xc71c000
0000000002a04cd4  e82a5b39  ldrb     w8, [x23, #0x6ca]
0000000002a04cd8  d64646f9  ldr      x22, [x22, #0xc88]
0000000002a04cdc  f50302aa  mov      x21, x2
0000000002a04ce0  f403012a  mov      w20, w1
0000000002a04ce4  f30300aa  mov      x19, x0
0000000002a04ce8  28010037  tbnz     w8, #0, #0x2a04d0c
0000000002a04cec  c0e80490  adrp     x0, #0xc71c000
0000000002a04cf0  004446f9  ldr      x0, [x0, #0xc88]
0000000002a04cf4  1be5e597  bl       #0x237e160
0000000002a04cf8  c0e404d0  adrp     x0, #0xc69e000
0000000002a04cfc  00b042f9  ldr      x0, [x0, #0x560]
0000000002a04d00  18e5e597  bl       #0x237e160
0000000002a04d04  28008052  mov      w8, #1
0000000002a04d08  e82a1b39  strb     w8, [x23, #0x6ca]
0000000002a04d0c  c00240f9  ldr      x0, [x22]
0000000002a04d10  08e040b9  ldr      w8, [x0, #0xe0]
0000000002a04d14  68000035  cbnz     w8, #0x2a04d20
0000000002a04d18  52e5e597  bl       #0x237e260
0000000002a04d1c  c00240f9  ldr      x0, [x22]
0000000002a04d20  085c40f9  ldr      x8, [x0, #0xb8]
0000000002a04d24  004942f9  ldr      x0, [x8, #0x490]
0000000002a04d28  400100b4  cbz      x0, #0x2a04d50
0000000002a04d2c  82020012  and      w2, w20, #1
0000000002a04d30  e10313aa  mov      x1, x19
0000000002a04d34  e30315aa  mov      x3, x21
0000000002a04d38  f37b43a9  ldp      x19, x30, [sp, #0x30]
0000000002a04d3c  f55342a9  ldp      x21, x20, [sp, #0x20]
0000000002a04d40  f75b41a9  ldp      x23, x22, [sp, #0x10]
0000000002a04d44  e4031faa  mov      x4, xzr
0000000002a04d48  f80744f8  ldr      x24, [sp], #0x40
0000000002a04d4c  c4c89114  b        #0x4e7705c ; XLua.DelegateBridge.__Gen_Delegate_Imp277
0000000002a04d50  e00313aa  mov      x0, x19
0000000002a04d54  05eaff97  bl       #0x29ff568 ; Torappu.Battle.Enemy.get_combatWrapper
0000000002a04d58  201400b4  cbz      x0, #0x2a04fdc
0000000002a04d5c  d8e404d0  adrp     x24, #0xc69e000
0000000002a04d60  18b342f9  ldr      x24, [x24, #0x560]
0000000002a04d64  e1031faa  mov      x1, xzr
0000000002a04d68  ee830094  bl       #0x2a25d20 ; .CombatWrapper.get_lastAbility
0000000002a04d6c  080340f9  ldr      x8, [x24]
0000000002a04d70  f60300aa  mov      x22, x0
0000000002a04d74  09e140b9  ldr      w9, [x8, #0xe0]
0000000002a04d78  69000035  cbnz     w9, #0x2a04d84
0000000002a04d7c  e00308aa  mov      x0, x8
0000000002a04d80  38e5e597  bl       #0x237e260
0000000002a04d84  e00316aa  mov      x0, x22
0000000002a04d88  e1031faa  mov      x1, xzr
0000000002a04d8c  e2031faa  mov      x2, xzr
0000000002a04d90  d26db695  bl       #0x97a04d8
0000000002a04d94  97e304f0  adrp     x23, #0xc677000
0000000002a04d98  f76a43f9  ldr      x23, [x23, #0x6d0]
0000000002a04d9c  80070036  tbz      w0, #0, #0x2a04e8c
0000000002a04da0  000340f9  ldr      x0, [x24]
0000000002a04da4  08e040b9  ldr      w8, [x0, #0xe0]
0000000002a04da8  48000035  cbnz     w8, #0x2a04db0
0000000002a04dac  2de5e597  bl       #0x237e260
0000000002a04db0  e00315aa  mov      x0, x21
0000000002a04db4  e1031faa  mov      x1, xzr
0000000002a04db8  e2031faa  mov      x2, xzr
0000000002a04dbc  d37db695  bl       #0x97a4508
0000000002a04dc0  20020037  tbnz     w0, #0, #0x2a04e04
0000000002a04dc4  e00313aa  mov      x0, x19
0000000002a04dc8  e8e9ff97  bl       #0x29ff568 ; Torappu.Battle.Enemy.get_combatWrapper
0000000002a04dcc  801000b4  cbz      x0, #0x2a04fdc
0000000002a04dd0  e1031faa  mov      x1, xzr
0000000002a04dd4  d3830094  bl       #0x2a25d20 ; .CombatWrapper.get_lastAbility
0000000002a04dd8  080340f9  ldr      x8, [x24]
0000000002a04ddc  f60300aa  mov      x22, x0
0000000002a04de0  09e140b9  ldr      w9, [x8, #0xe0]
0000000002a04de4  69000035  cbnz     w9, #0x2a04df0
0000000002a04de8  e00308aa  mov      x0, x8
0000000002a04dec  1de5e597  bl       #0x237e260
0000000002a04df0  e00316aa  mov      x0, x22
0000000002a04df4  e10315aa  mov      x1, x21
0000000002a04df8  e2031faa  mov      x2, xzr
0000000002a04dfc  c37db695  bl       #0x97a4508
0000000002a04e00  60040036  tbz      w0, #0, #0x2a04e8c
0000000002a04e04  e00313aa  mov      x0, x19
0000000002a04e08  d8e9ff97  bl       #0x29ff568 ; Torappu.Battle.Enemy.get_combatWrapper
0000000002a04e0c  800e00b4  cbz      x0, #0x2a04fdc
0000000002a04e10  e1031faa  mov      x1, xzr
0000000002a04e14  c3830094  bl       #0x2a25d20 ; .CombatWrapper.get_lastAbility
0000000002a04e18  200e00b4  cbz      x0, #0x2a04fdc
0000000002a04e1c  e8024039  ldrb     w8, [x23]
0000000002a04e20  f60300aa  mov      x22, x0
0000000002a04e24  68000034  cbz      w8, #0x2a04e30
0000000002a04e28  c00240f9  ldr      x0, [x22]
0000000002a04e2c  6d13e797  bl       #0x23c9be0
0000000002a04e30  c80240f9  ldr      x8, [x22]
0000000002a04e34  e00316aa  mov      x0, x22
0000000002a04e38  09c141f9  ldr      x9, [x8, #0x380]
0000000002a04e3c  01c541f9  ldr      x1, [x8, #0x388]
0000000002a04e40  20013fd6  blr      x9
0000000002a04e44  54020036  tbz      w20, #0, #0x2a04e8c
0000000002a04e48  e00313aa  mov      x0, x19
0000000002a04e4c  c7e9ff97  bl       #0x29ff568 ; Torappu.Battle.Enemy.get_combatWrapper
0000000002a04e50  600c00b4  cbz      x0, #0x2a04fdc
0000000002a04e54  e1031faa  mov      x1, xzr
0000000002a04e58  b2830094  bl       #0x2a25d20 ; .CombatWrapper.get_lastAbility
0000000002a04e5c  000c00b4  cbz      x0, #0x2a04fdc
0000000002a04e60  e8024039  ldrb     w8, [x23]
0000000002a04e64  f60300aa  mov      x22, x0
0000000002a04e68  68000034  cbz      w8, #0x2a04e74
0000000002a04e6c  c00240f9  ldr      x0, [x22]
0000000002a04e70  5c13e797  bl       #0x23c9be0
0000000002a04e74  c80240f9  ldr      x8, [x22]
0000000002a04e78  e00316aa  mov      x0, x22
0000000002a04e7c  e1031f2a  mov      w1, wzr
0000000002a04e80  09d141f9  ldr      x9, [x8, #0x3a0]
0000000002a04e84  02d541f9  ldr      x2, [x8, #0x3a8]
0000000002a04e88  20013fd6  blr      x9
0000000002a04e8c  e00313aa  mov      x0, x19
0000000002a04e90  c5f9ff97  bl       #0x2a035a4 ; Torappu.Battle.Enemy.get_attackWrapper
0000000002a04e94  400a00b4  cbz      x0, #0x2a04fdc
0000000002a04e98  e1031faa  mov      x1, xzr
0000000002a04e9c  d07f0094  bl       #0x2a24ddc ; .AttackWrapper.get_lastAbility
0000000002a04ea0  080340f9  ldr      x8, [x24]
0000000002a04ea4  f60300aa  mov      x22, x0
0000000002a04ea8  09e140b9  ldr      w9, [x8, #0xe0]
0000000002a04eac  69000035  cbnz     w9, #0x2a04eb8
0000000002a04eb0  e00308aa  mov      x0, x8
0000000002a04eb4  ebe4e597  bl       #0x237e260
0000000002a04eb8  e00316aa  mov      x0, x22
0000000002a04ebc  e1031faa  mov      x1, xzr
0000000002a04ec0  e2031faa  mov      x2, xzr
0000000002a04ec4  856db695  bl       #0x97a04d8
0000000002a04ec8  00080036  tbz      w0, #0, #0x2a04fc8
0000000002a04ecc  000340f9  ldr      x0, [x24]
0000000002a04ed0  08e040b9  ldr      w8, [x0, #0xe0]
0000000002a04ed4  48000035  cbnz     w8, #0x2a04edc
0000000002a04ed8  e2e4e597  bl       #0x237e260
0000000002a04edc  e00315aa  mov      x0, x21
0000000002a04ee0  e1031faa  mov      x1, xzr
0000000002a04ee4  e2031faa  mov      x2, xzr
0000000002a04ee8  887db695  bl       #0x97a4508
0000000002a04eec  20020037  tbnz     w0, #0, #0x2a04f30
0000000002a04ef0  e00313aa  mov      x0, x19
0000000002a04ef4  acf9ff97  bl       #0x2a035a4 ; Torappu.Battle.Enemy.get_attackWrapper
0000000002a04ef8  200700b4  cbz      x0, #0x2a04fdc
0000000002a04efc  e1031faa  mov      x1, xzr
0000000002a04f00  b77f0094  bl       #0x2a24ddc ; .AttackWrapper.get_lastAbility
0000000002a04f04  080340f9  ldr      x8, [x24]
0000000002a04f08  f60300aa  mov      x22, x0
0000000002a04f0c  09e140b9  ldr      w9, [x8, #0xe0]
0000000002a04f10  69000035  cbnz     w9, #0x2a04f1c
0000000002a04f14  e00308aa  mov      x0, x8
0000000002a04f18  d2e4e597  bl       #0x237e260
0000000002a04f1c  e00316aa  mov      x0, x22
0000000002a04f20  e10315aa  mov      x1, x21
0000000002a04f24  e2031faa  mov      x2, xzr
0000000002a04f28  787db695  bl       #0x97a4508
0000000002a04f2c  e0040036  tbz      w0, #0, #0x2a04fc8
0000000002a04f30  e00313aa  mov      x0, x19
0000000002a04f34  9cf9ff97  bl       #0x2a035a4 ; Torappu.Battle.Enemy.get_attackWrapper
0000000002a04f38  200500b4  cbz      x0, #0x2a04fdc
0000000002a04f3c  e1031faa  mov      x1, xzr
0000000002a04f40  a77f0094  bl       #0x2a24ddc ; .AttackWrapper.get_lastAbility
0000000002a04f44  c00400b4  cbz      x0, #0x2a04fdc
0000000002a04f48  e8024039  ldrb     w8, [x23]
0000000002a04f4c  f50300aa  mov      x21, x0
0000000002a04f50  68000034  cbz      w8, #0x2a04f5c
0000000002a04f54  a00240f9  ldr      x0, [x21]
0000000002a04f58  2213e797  bl       #0x23c9be0
0000000002a04f5c  a80240f9  ldr      x8, [x21]
0000000002a04f60  e00315aa  mov      x0, x21
0000000002a04f64  09c141f9  ldr      x9, [x8, #0x380]
0000000002a04f68  01c541f9  ldr      x1, [x8, #0x388]
0000000002a04f6c  20013fd6  blr      x9
0000000002a04f70  d4020036  tbz      w20, #0, #0x2a04fc8
0000000002a04f74  e00313aa  mov      x0, x19
0000000002a04f78  8bf9ff97  bl       #0x2a035a4 ; Torappu.Battle.Enemy.get_attackWrapper
0000000002a04f7c  000300b4  cbz      x0, #0x2a04fdc
0000000002a04f80  e1031faa  mov      x1, xzr
0000000002a04f84  967f0094  bl       #0x2a24ddc ; .AttackWrapper.get_lastAbility
0000000002a04f88  a00200b4  cbz      x0, #0x2a04fdc
0000000002a04f8c  e8024039  ldrb     w8, [x23]
0000000002a04f90  f30300aa  mov      x19, x0
0000000002a04f94  68000034  cbz      w8, #0x2a04fa0
0000000002a04f98  600240f9  ldr      x0, [x19]
0000000002a04f9c  1113e797  bl       #0x23c9be0
0000000002a04fa0  680240f9  ldr      x8, [x19]
0000000002a04fa4  e00313aa  mov      x0, x19
0000000002a04fa8  f37b43a9  ldp      x19, x30, [sp, #0x30]
0000000002a04fac  f55342a9  ldp      x21, x20, [sp, #0x20]
0000000002a04fb0  03d141f9  ldr      x3, [x8, #0x3a0]
0000000002a04fb4  02d541f9  ldr      x2, [x8, #0x3a8]
0000000002a04fb8  f75b41a9  ldp      x23, x22, [sp, #0x10]
0000000002a04fbc  e1031f2a  mov      w1, wzr
0000000002a04fc0  f80744f8  ldr      x24, [sp], #0x40
0000000002a04fc4  60001fd6  br       x3
0000000002a04fc8  f37b43a9  ldp      x19, x30, [sp, #0x30]
0000000002a04fcc  f55342a9  ldp      x21, x20, [sp, #0x20]
0000000002a04fd0  f75b41a9  ldp      x23, x22, [sp, #0x10]
0000000002a04fd4  f80744f8  ldr      x24, [sp], #0x40
0000000002a04fd8  c0035fd6  ret      
0000000002a04fdc  aae4e597  bl       #0x237e284
