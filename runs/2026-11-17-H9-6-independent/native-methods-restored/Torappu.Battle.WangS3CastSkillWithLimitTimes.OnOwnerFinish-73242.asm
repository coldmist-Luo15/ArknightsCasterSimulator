; candidate: Torappu.Battle.WangS3CastSkillWithLimitTimes.OnOwnerFinish
; image=Assembly-CSharp.dll metadata_id=73242 token=0x6011e1b
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002905928  f60f1df8  str      x22, [sp, #-0x30]!
000000000290592c  f55301a9  stp      x21, x20, [sp, #0x10]
0000000002905930  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000002905934  552c05b0  adrp     x21, #0xce8e000
0000000002905938  16ee04d0  adrp     x22, #0xc6c7000
000000000290593c  a8367139  ldrb     w8, [x21, #0xc4d]
0000000002905940  d6d643f9  ldr      x22, [x22, #0x7a8]
0000000002905944  f303012a  mov      w19, w1
0000000002905948  f40300aa  mov      x20, x0
000000000290594c  c8000037  tbnz     w8, #0, #0x2905964
0000000002905950  00ee04d0  adrp     x0, #0xc6c7000
0000000002905954  00d443f9  ldr      x0, [x0, #0x7a8]
0000000002905958  02e2e997  bl       #0x237e160
000000000290595c  28008052  mov      w8, #1
0000000002905960  a8363139  strb     w8, [x21, #0xc4d]
0000000002905964  c80240f9  ldr      x8, [x22]
0000000002905968  085d40f9  ldr      x8, [x8, #0xb8]
000000000290596c  000540f9  ldr      x0, [x8, #8]
0000000002905970  000100b4  cbz      x0, #0x2905990
0000000002905974  e10314aa  mov      x1, x20
0000000002905978  e203132a  mov      w2, w19
000000000290597c  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002905980  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002905984  e3031faa  mov      x3, xzr
0000000002905988  f60743f8  ldr      x22, [sp], #0x30
000000000290598c  5aa99b14  b        #0x4fefef4 ; XLua.DelegateBridge.__Gen_Delegate_Imp3026
0000000002905990  80a20691  add      x0, x20, #0x1a8
0000000002905994  e1031faa  mov      x1, xzr
0000000002905998  9fd600f9  str      xzr, [x20, #0x1a8]
000000000290599c  dee1e997  bl       #0x237e114
00000000029059a0  e00314aa  mov      x0, x20
00000000029059a4  e103132a  mov      w1, w19
00000000029059a8  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000029059ac  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000029059b0  e2031faa  mov      x2, xzr
00000000029059b4  f60743f8  ldr      x22, [sp], #0x30
00000000029059b8  ce76ff17  b        #0x28e34f0 ; Torappu.Battle.BasicSkill.OnOwnerFinish
