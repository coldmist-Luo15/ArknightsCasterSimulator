; candidate: Torappu.Battle.AbilityStandard.OnLevitateChanged
; image=Assembly-CSharp.dll metadata_id=63175 token=0x600f6c8
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000025599ec  f60f1df8  str      x22, [sp, #-0x30]!
00000000025599f0  f55301a9  stp      x21, x20, [sp, #0x10]
00000000025599f4  f37b02a9  stp      x19, x30, [sp, #0x20]
00000000025599f8  954905f0  adrp     x21, #0xce8c000
00000000025599fc  b60705f0  adrp     x22, #0xc650000
0000000002559a00  a8866e39  ldrb     w8, [x21, #0xba1]
0000000002559a04  d61246f9  ldr      x22, [x22, #0xc20]
0000000002559a08  f40301aa  mov      x20, x1
0000000002559a0c  f30300aa  mov      x19, x0
0000000002559a10  28010037  tbnz     w8, #0, #0x2559a34
0000000002559a14  a00705f0  adrp     x0, #0xc650000
0000000002559a18  001046f9  ldr      x0, [x0, #0xc20]
0000000002559a1c  d191f897  bl       #0x237e160
0000000002559a20  600605b0  adrp     x0, #0xc626000
0000000002559a24  000044f9  ldr      x0, [x0, #0x800]
0000000002559a28  ce91f897  bl       #0x237e160
0000000002559a2c  28008052  mov      w8, #1
0000000002559a30  a8862e39  strb     w8, [x21, #0xba1]
0000000002559a34  c80240f9  ldr      x8, [x22]
0000000002559a38  085d40f9  ldr      x8, [x8, #0xb8]
0000000002559a3c  00b540f9  ldr      x0, [x8, #0x168]
0000000002559a40  000100b4  cbz      x0, #0x2559a60
0000000002559a44  e10313aa  mov      x1, x19
0000000002559a48  e20314aa  mov      x2, x20
0000000002559a4c  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002559a50  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002559a54  e3031faa  mov      x3, xzr
0000000002559a58  f60743f8  ldr      x22, [sp], #0x30
0000000002559a5c  66f9a314  b        #0x4e57ff4 ; XLua.DelegateBridge.__Gen_Delegate_Imp23
0000000002559a60  f40200b4  cbz      x20, #0x2559abc
0000000002559a64  680605b0  adrp     x8, #0xc626000
0000000002559a68  080144f9  ldr      x8, [x8, #0x800]
0000000002559a6c  890240f9  ldr      x9, [x20]
0000000002559a70  e00314aa  mov      x0, x20
0000000002559a74  010140f9  ldr      x1, [x8]
0000000002559a78  282140f9  ldr      x8, [x9, #0x40]
0000000002559a7c  292040f9  ldr      x9, [x1, #0x40]
0000000002559a80  1f0109eb  cmp      x8, x9
0000000002559a84  e1010054  b.ne     #0x2559ac0
0000000002559a88  f991f897  bl       #0x237e26c
0000000002559a8c  08004039  ldrb     w8, [x0]
0000000002559a90  a8000034  cbz      w8, #0x2559aa4
0000000002559a94  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002559a98  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002559a9c  f60743f8  ldr      x22, [sp], #0x30
0000000002559aa0  c0035fd6  ret      
0000000002559aa4  e00313aa  mov      x0, x19
0000000002559aa8  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002559aac  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002559ab0  41008052  mov      w1, #2
0000000002559ab4  f60743f8  ldr      x22, [sp], #0x30
0000000002559ab8  3afdff17  b        #0x2558fa0 ; Torappu.Battle.AbilityStandard.DoUpdatePlaybackSpeed
0000000002559abc  f291f897  bl       #0x237e284
0000000002559ac0  a092f897  bl       #0x237e540
