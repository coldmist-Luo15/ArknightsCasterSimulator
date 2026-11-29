; candidate: Torappu.Battle.WangS3CastSkillWithLimitTimes.UseSkill
; image=Assembly-CSharp.dll metadata_id=73243 token=0x6011e1c
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000029059bc  f60f1df8  str      x22, [sp, #-0x30]!
00000000029059c0  f55301a9  stp      x21, x20, [sp, #0x10]
00000000029059c4  f37b02a9  stp      x19, x30, [sp, #0x20]
00000000029059c8  552c05b0  adrp     x21, #0xce8e000
00000000029059cc  16ee04d0  adrp     x22, #0xc6c7000
00000000029059d0  a83a7139  ldrb     w8, [x21, #0xc4e]
00000000029059d4  d6d643f9  ldr      x22, [x22, #0x7a8]
00000000029059d8  f303012a  mov      w19, w1
00000000029059dc  f40300aa  mov      x20, x0
00000000029059e0  c8000037  tbnz     w8, #0, #0x29059f8
00000000029059e4  00ee04d0  adrp     x0, #0xc6c7000
00000000029059e8  00d443f9  ldr      x0, [x0, #0x7a8]
00000000029059ec  dde1e997  bl       #0x237e160
00000000029059f0  28008052  mov      w8, #1
00000000029059f4  a83a3139  strb     w8, [x21, #0xc4e]
00000000029059f8  c80240f9  ldr      x8, [x22]
00000000029059fc  085d40f9  ldr      x8, [x8, #0xb8]
0000000002905a00  000940f9  ldr      x0, [x8, #0x10]
0000000002905a04  000100b4  cbz      x0, #0x2905a24
0000000002905a08  e10314aa  mov      x1, x20
0000000002905a0c  e203132a  mov      w2, w19
0000000002905a10  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002905a14  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002905a18  e3031faa  mov      x3, xzr
0000000002905a1c  f60743f8  ldr      x22, [sp], #0x30
0000000002905a20  91249b14  b        #0x4fcec64 ; XLua.DelegateBridge.__Gen_Delegate_Imp2796
0000000002905a24  28008052  mov      w8, #1
0000000002905a28  88b201b9  str      w8, [x20, #0x1b0]
0000000002905a2c  e00314aa  mov      x0, x20
0000000002905a30  e103132a  mov      w1, w19
0000000002905a34  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002905a38  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002905a3c  e2031faa  mov      x2, xzr
0000000002905a40  f60743f8  ldr      x22, [sp], #0x30
0000000002905a44  6ecaff17  b        #0x28f83fc ; Torappu.Battle.CastSkillWithLimitTimes.UseSkill
