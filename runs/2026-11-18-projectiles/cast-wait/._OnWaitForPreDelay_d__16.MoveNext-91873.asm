; candidate: .<OnWaitForPreDelay>d__16.MoveNext
; image=Assembly-CSharp.dll metadata_id=91873 token=0x60166e2
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002eaa1e4  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002eaa1e8  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002eaa1ec  54ff0490  adrp     x20, #0xce92000
0000000002eaa1f0  888e5539  ldrb     w8, [x20, #0x563]
0000000002eaa1f4  f30300aa  mov      x19, x0
0000000002eaa1f8  88010037  tbnz     w8, #0, #0x2eaa228
0000000002eaa1fc  e0c30490  adrp     x0, #0xc726000
0000000002eaa200  003842f9  ldr      x0, [x0, #0x470]
0000000002eaa204  d74fd397  bl       #0x237e160
0000000002eaa208  e0c104f0  adrp     x0, #0xc6e9000
0000000002eaa20c  002c45f9  ldr      x0, [x0, #0xa58]
0000000002eaa210  d44fd397  bl       #0x237e160
0000000002eaa214  60c204b0  adrp     x0, #0xc6f7000
0000000002eaa218  007c47f9  ldr      x0, [x0, #0xef8]
0000000002eaa21c  d14fd397  bl       #0x237e160
0000000002eaa220  28008052  mov      w8, #1
0000000002eaa224  888e1539  strb     w8, [x20, #0x563]
0000000002eaa228  681240b9  ldr      w8, [x19, #0x10]
0000000002eaa22c  e0031f2a  mov      w0, wzr
0000000002eaa230  09050051  sub      w9, w8, #1
0000000002eaa234  3f0d0071  cmp      w9, #3
0000000002eaa238  c2000054  b.hs     #0x2eaa250
0000000002eaa23c  08008012  mov      w8, #-1
0000000002eaa240  681200b9  str      w8, [x19, #0x10]
0000000002eaa244  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002eaa248  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002eaa24c  c0035fd6  ret      
0000000002eaa250  a8ffff35  cbnz     w8, #0x2eaa244
0000000002eaa254  e8c30490  adrp     x8, #0xc726000
0000000002eaa258  083942f9  ldr      x8, [x8, #0x470]
0000000002eaa25c  09008012  mov      w9, #-1
0000000002eaa260  691200b9  str      w9, [x19, #0x10]
0000000002eaa264  741240f9  ldr      x20, [x19, #0x20]
0000000002eaa268  000140f9  ldr      x0, [x8]
0000000002eaa26c  08e040b9  ldr      w8, [x0, #0xe0]
0000000002eaa270  48000035  cbnz     w8, #0x2eaa278
0000000002eaa274  fb4fd397  bl       #0x237e260
0000000002eaa278  e0031faa  mov      x0, xzr
0000000002eaa27c  c7a7db97  bl       #0x2594198 ; Torappu.Battle.BattleController.get_fixedPlayTime
0000000002eaa280  140900b4  cbz      x20, #0x2eaa3a0
0000000002eaa284  809a00f9  str      x0, [x20, #0x130]
0000000002eaa288  e00314aa  mov      x0, x20
0000000002eaa28c  e5f7ff97  bl       #0x2ea8220 ; Torappu.Battle.Abilities.EasyToStartAbility.get_waitForAttackEvent
0000000002eaa290  80010036  tbz      w0, #0, #0x2eaa2c0
0000000002eaa294  829240f9  ldr      x2, [x20, #0x120]
0000000002eaa298  61028052  mov      w1, #0x13
0000000002eaa29c  e00314aa  mov      x0, x20
0000000002eaa2a0  d2fdff97  bl       #0x2ea99e8 ; Torappu.Battle.Abilities.EasyToStartAbility.WaitForNextEvent
0000000002eaa2a4  e10300aa  mov      x1, x0
0000000002eaa2a8  e00313aa  mov      x0, x19
0000000002eaa2ac  018c01f8  str      x1, [x0, #0x18]!
0000000002eaa2b0  994fd397  bl       #0x237e114
0000000002eaa2b4  20008052  mov      w0, #1
0000000002eaa2b8  68008052  mov      w8, #3
0000000002eaa2bc  e1ffff17  b        #0x2eaa240
0000000002eaa2c0  88624439  ldrb     w8, [x20, #0x118]
0000000002eaa2c4  68040034  cbz      w8, #0x2eaa350
0000000002eaa2c8  68c204b0  adrp     x8, #0xc6f7000
0000000002eaa2cc  087d47f9  ldr      x8, [x8, #0xef8]
0000000002eaa2d0  000140f9  ldr      x0, [x8]
0000000002eaa2d4  e84fd397  bl       #0x237e274
0000000002eaa2d8  400600b4  cbz      x0, #0x2eaa3a0
0000000002eaa2dc  e8c104f0  adrp     x8, #0xc6e9000
0000000002eaa2e0  082d45f9  ldr      x8, [x8, #0xa58]
0000000002eaa2e4  e10314aa  mov      x1, x20
0000000002eaa2e8  e3031faa  mov      x3, xzr
0000000002eaa2ec  f50300aa  mov      x21, x0
0000000002eaa2f0  020140f9  ldr      x2, [x8]
0000000002eaa2f4  3f0cee94  bl       #0x6a2d3f0
0000000002eaa2f8  68be04b0  adrp     x8, #0xc677000
0000000002eaa2fc  086943f9  ldr      x8, [x8, #0x6d0]
0000000002eaa300  08014039  ldrb     w8, [x8]
0000000002eaa304  68000034  cbz      w8, #0x2eaa310
0000000002eaa308  800240f9  ldr      x0, [x20]
0000000002eaa30c  357ed497  bl       #0x23c9be0
0000000002eaa310  880240f9  ldr      x8, [x20]
0000000002eaa314  e00314aa  mov      x0, x20
0000000002eaa318  09c143f9  ldr      x9, [x8, #0x780]
0000000002eaa31c  01c543f9  ldr      x1, [x8, #0x788]
0000000002eaa320  20013fd6  blr      x9
0000000002eaa324  e10300aa  mov      x1, x0
0000000002eaa328  e00315aa  mov      x0, x21
0000000002eaa32c  e2031faa  mov      x2, xzr
0000000002eaa330  3642dc97  bl       #0x25bac08 ; Torappu.Battle.AsyncUtil.WaitWhileForFixedSeconds
0000000002eaa334  e10300aa  mov      x1, x0
0000000002eaa338  e00313aa  mov      x0, x19
0000000002eaa33c  018c01f8  str      x1, [x0, #0x18]!
0000000002eaa340  754fd397  bl       #0x237e114
0000000002eaa344  28008052  mov      w8, #1
0000000002eaa348  20008052  mov      w0, #1
0000000002eaa34c  bdffff17  b        #0x2eaa240
0000000002eaa350  68be04b0  adrp     x8, #0xc677000
0000000002eaa354  086943f9  ldr      x8, [x8, #0x6d0]
0000000002eaa358  08014039  ldrb     w8, [x8]
0000000002eaa35c  68000034  cbz      w8, #0x2eaa368
0000000002eaa360  800240f9  ldr      x0, [x20]
0000000002eaa364  1f7ed497  bl       #0x23c9be0
0000000002eaa368  880240f9  ldr      x8, [x20]
0000000002eaa36c  e00314aa  mov      x0, x20
0000000002eaa370  09c143f9  ldr      x9, [x8, #0x780]
0000000002eaa374  01c543f9  ldr      x1, [x8, #0x788]
0000000002eaa378  20013fd6  blr      x9
0000000002eaa37c  e1031faa  mov      x1, xzr
0000000002eaa380  fe41dc97  bl       #0x25bab78 ; Torappu.Battle.AsyncUtil.WaitForFixedSeconds
0000000002eaa384  e10300aa  mov      x1, x0
0000000002eaa388  e00313aa  mov      x0, x19
0000000002eaa38c  018c01f8  str      x1, [x0, #0x18]!
0000000002eaa390  614fd397  bl       #0x237e114
0000000002eaa394  20008052  mov      w0, #1
0000000002eaa398  48008052  mov      w8, #2
0000000002eaa39c  a9ffff17  b        #0x2eaa240
0000000002eaa3a0  b94fd397  bl       #0x237e284
