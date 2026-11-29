; candidate: Torappu.Battle.WangS3CastSkillWithLimitTimes.GatherBuffs
; image=Assembly-CSharp.dll metadata_id=73247 token=0x6011e20
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002905da8  f60f1df8  str      x22, [sp, #-0x30]!
0000000002905dac  f55301a9  stp      x21, x20, [sp, #0x10]
0000000002905db0  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000002905db4  552c05b0  adrp     x21, #0xce8e000
0000000002905db8  16ee04d0  adrp     x22, #0xc6c7000
0000000002905dbc  a84a7139  ldrb     w8, [x21, #0xc52]
0000000002905dc0  d6d643f9  ldr      x22, [x22, #0x7a8]
0000000002905dc4  f30301aa  mov      x19, x1
0000000002905dc8  f40300aa  mov      x20, x0
0000000002905dcc  28010037  tbnz     w8, #0, #0x2905df0
0000000002905dd0  00ec04f0  adrp     x0, #0xc688000
0000000002905dd4  004447f9  ldr      x0, [x0, #0xe88]
0000000002905dd8  e2e0e997  bl       #0x237e160
0000000002905ddc  00ee04d0  adrp     x0, #0xc6c7000
0000000002905de0  00d443f9  ldr      x0, [x0, #0x7a8]
0000000002905de4  dfe0e997  bl       #0x237e160
0000000002905de8  28008052  mov      w8, #1
0000000002905dec  a84a3139  strb     w8, [x21, #0xc52]
0000000002905df0  c80240f9  ldr      x8, [x22]
0000000002905df4  085d40f9  ldr      x8, [x8, #0xb8]
0000000002905df8  001940f9  ldr      x0, [x8, #0x30]
0000000002905dfc  000100b4  cbz      x0, #0x2905e1c
0000000002905e00  e10314aa  mov      x1, x20
0000000002905e04  e20313aa  mov      x2, x19
0000000002905e08  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002905e0c  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002905e10  e3031faa  mov      x3, xzr
0000000002905e14  f60743f8  ldr      x22, [sp], #0x30
0000000002905e18  77489514  b        #0x4e57ff4 ; XLua.DelegateBridge.__Gen_Delegate_Imp23
0000000002905e1c  e00314aa  mov      x0, x20
0000000002905e20  e10313aa  mov      x1, x19
0000000002905e24  e2031faa  mov      x2, xzr
0000000002905e28  2194ff97  bl       #0x28eaeac ; Torappu.Battle.BasicSkill.GatherBuffs
0000000002905e2c  530100b4  cbz      x19, #0x2905e54
0000000002905e30  08ec04f0  adrp     x8, #0xc688000
0000000002905e34  084547f9  ldr      x8, [x8, #0xe88]
0000000002905e38  81ce40f9  ldr      x1, [x20, #0x198]
0000000002905e3c  e00313aa  mov      x0, x19
0000000002905e40  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002905e44  020140f9  ldr      x2, [x8]
0000000002905e48  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002905e4c  f60743f8  ldr      x22, [sp], #0x30
0000000002905e50  21c92215  b        #0x71b82d4
0000000002905e54  0ce1e997  bl       #0x237e284
