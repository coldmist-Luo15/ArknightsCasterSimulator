; candidate: Torappu.Battle.BattleController.RestoreDeltaTimeScale
; image=Assembly-CSharp.dll metadata_id=64751 token=0x600fcf0
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000025ae428  f40f1ef8  str      x20, [sp, #-0x20]!
00000000025ae42c  f37b01a9  stp      x19, x30, [sp, #0x10]
00000000025ae430  f44605d0  adrp     x20, #0xce8c000
00000000025ae434  d30b0590  adrp     x19, #0xc726000
00000000025ae438  88d67d39  ldrb     w8, [x20, #0xf75]
00000000025ae43c  733a42f9  ldr      x19, [x19, #0x470]
00000000025ae440  28010037  tbnz     w8, #0, #0x25ae464
00000000025ae444  c00b0590  adrp     x0, #0xc726000
00000000025ae448  003842f9  ldr      x0, [x0, #0x470]
00000000025ae44c  453ff797  bl       #0x237e160
00000000025ae450  200405b0  adrp     x0, #0xc633000
00000000025ae454  004c46f9  ldr      x0, [x0, #0xc98]
00000000025ae458  423ff797  bl       #0x237e160
00000000025ae45c  28008052  mov      w8, #1
00000000025ae460  88d63d39  strb     w8, [x20, #0xf75]
00000000025ae464  600240f9  ldr      x0, [x19]
00000000025ae468  08e040b9  ldr      w8, [x0, #0xe0]
00000000025ae46c  68000035  cbnz     w8, #0x25ae478
00000000025ae470  7c3ff797  bl       #0x237e260
00000000025ae474  600240f9  ldr      x0, [x19]
00000000025ae478  085c40f9  ldr      x8, [x0, #0xb8]
00000000025ae47c  08fd44f9  ldr      x8, [x8, #0x9f8]
00000000025ae480  c80000b4  cbz      x8, #0x25ae498
00000000025ae484  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000025ae488  e00308aa  mov      x0, x8
00000000025ae48c  e1031faa  mov      x1, xzr
00000000025ae490  f40742f8  ldr      x20, [sp], #0x20
00000000025ae494  4e9fa214  b        #0x4e561cc ; XLua.DelegateBridge.__Gen_Delegate_Imp2
00000000025ae498  340405b0  adrp     x20, #0xc633000
00000000025ae49c  944e46f9  ldr      x20, [x20, #0xc98]
00000000025ae4a0  880240f9  ldr      x8, [x20]
00000000025ae4a4  09e140b9  ldr      w9, [x8, #0xe0]
00000000025ae4a8  a9000035  cbnz     w9, #0x25ae4bc
00000000025ae4ac  e00308aa  mov      x0, x8
00000000025ae4b0  6c3ff797  bl       #0x237e260
00000000025ae4b4  880240f9  ldr      x8, [x20]
00000000025ae4b8  600240f9  ldr      x0, [x19]
00000000025ae4bc  085d40f9  ldr      x8, [x8, #0xb8]
00000000025ae4c0  09e040b9  ldr      w9, [x0, #0xe0]
00000000025ae4c4  142140f9  ldr      x20, [x8, #0x40]
00000000025ae4c8  69000035  cbnz     w9, #0x25ae4d4
00000000025ae4cc  653ff797  bl       #0x237e260
00000000025ae4d0  600240f9  ldr      x0, [x19]
00000000025ae4d4  085c40f9  ldr      x8, [x0, #0xb8]
00000000025ae4d8  142500f9  str      x20, [x8, #0x48]
00000000025ae4dc  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000025ae4e0  f40742f8  ldr      x20, [sp], #0x20
00000000025ae4e4  c0035fd6  ret      
