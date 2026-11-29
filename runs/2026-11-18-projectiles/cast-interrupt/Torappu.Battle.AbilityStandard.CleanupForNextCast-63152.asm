; candidate: Torappu.Battle.AbilityStandard.CleanupForNextCast
; image=Assembly-CSharp.dll metadata_id=63152 token=0x600f6b1
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002555170  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002555174  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002555178  b44905f0  adrp     x20, #0xce8c000
000000000255517c  d50705f0  adrp     x21, #0xc650000
0000000002555180  88366e39  ldrb     w8, [x20, #0xb8d]
0000000002555184  b51246f9  ldr      x21, [x21, #0xc20]
0000000002555188  f30300aa  mov      x19, x0
000000000255518c  28010037  tbnz     w8, #0, #0x25551b0
0000000002555190  c00705f0  adrp     x0, #0xc650000
0000000002555194  001046f9  ldr      x0, [x0, #0xc20]
0000000002555198  f2a3f897  bl       #0x237e160
000000000255519c  e00c0590  adrp     x0, #0xc6f1000
00000000025551a0  006c42f9  ldr      x0, [x0, #0x4d8]
00000000025551a4  efa3f897  bl       #0x237e160
00000000025551a8  28008052  mov      w8, #1
00000000025551ac  88362e39  strb     w8, [x20, #0xb8d]
00000000025551b0  a80240f9  ldr      x8, [x21]
00000000025551b4  085d40f9  ldr      x8, [x8, #0xb8]
00000000025551b8  006540f9  ldr      x0, [x8, #0xc8]
00000000025551bc  c00000b4  cbz      x0, #0x25551d4
00000000025551c0  e10313aa  mov      x1, x19
00000000025551c4  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000025551c8  e2031faa  mov      x2, xzr
00000000025551cc  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000025551d0  270da414  b        #0x4e5866c ; XLua.DelegateBridge.__Gen_Delegate_Imp27
00000000025551d4  e00313aa  mov      x0, x19
00000000025551d8  cdf2ff97  bl       #0x2551d0c ; Torappu.Battle.Ability.CleanupForNextCast
00000000025551dc  686e40f9  ldr      x8, [x19, #0xd8]
00000000025551e0  c80100b4  cbz      x8, #0x2555218
00000000025551e4  02254329  ldp      w2, w9, [x8, #0x18]
00000000025551e8  29050011  add      w9, w9, #1
00000000025551ec  5f040071  cmp      w2, #1
00000000025551f0  1f250329  stp      wzr, w9, [x8, #0x18]
00000000025551f4  ab000054  b.lt     #0x2555208
00000000025551f8  000940f9  ldr      x0, [x8, #0x10]
00000000025551fc  e1031f2a  mov      w1, wzr
0000000002555200  e3031faa  mov      x3, xzr
0000000002555204  ed94a095  bl       #0x8d7a5b8
0000000002555208  7f5a0439  strb     wzr, [x19, #0x116]
000000000255520c  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002555210  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002555214  c0035fd6  ret      
0000000002555218  1ba4f897  bl       #0x237e284
