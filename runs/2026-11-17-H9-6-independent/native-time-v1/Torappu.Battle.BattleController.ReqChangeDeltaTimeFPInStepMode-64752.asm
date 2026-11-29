; candidate: Torappu.Battle.BattleController.ReqChangeDeltaTimeFPInStepMode
; image=Assembly-CSharp.dll metadata_id=64752 token=0x600fcf1
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000025ae4e8  f553bea9  stp      x21, x20, [sp, #-0x20]!
00000000025ae4ec  f37b01a9  stp      x19, x30, [sp, #0x10]
00000000025ae4f0  f54605d0  adrp     x21, #0xce8c000
00000000025ae4f4  d40b0590  adrp     x20, #0xc726000
00000000025ae4f8  a8da7d39  ldrb     w8, [x21, #0xf76]
00000000025ae4fc  943a42f9  ldr      x20, [x20, #0x470]
00000000025ae500  f30300aa  mov      x19, x0
00000000025ae504  c8000037  tbnz     w8, #0, #0x25ae51c
00000000025ae508  c00b0590  adrp     x0, #0xc726000
00000000025ae50c  003842f9  ldr      x0, [x0, #0x470]
00000000025ae510  143ff797  bl       #0x237e160
00000000025ae514  28008052  mov      w8, #1
00000000025ae518  a8da3d39  strb     w8, [x21, #0xf76]
00000000025ae51c  800240f9  ldr      x0, [x20]
00000000025ae520  08e040b9  ldr      w8, [x0, #0xe0]
00000000025ae524  68000035  cbnz     w8, #0x25ae530
00000000025ae528  4e3ff797  bl       #0x237e260
00000000025ae52c  800240f9  ldr      x0, [x20]
00000000025ae530  095c40f9  ldr      x9, [x0, #0xb8]
00000000025ae534  280145f9  ldr      x8, [x9, #0xa00]
00000000025ae538  e80000b4  cbz      x8, #0x25ae554
00000000025ae53c  e10313aa  mov      x1, x19
00000000025ae540  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000025ae544  e00308aa  mov      x0, x8
00000000025ae548  e2031faa  mov      x2, xzr
00000000025ae54c  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000025ae550  b4afa814  b        #0x4fda420 ; XLua.DelegateBridge.__Gen_Delegate_Imp2868
00000000025ae554  08e040b9  ldr      w8, [x0, #0xe0]
00000000025ae558  88000035  cbnz     w8, #0x25ae568
00000000025ae55c  413ff797  bl       #0x237e260
00000000025ae560  880240f9  ldr      x8, [x20]
00000000025ae564  095d40f9  ldr      x9, [x8, #0xb8]
00000000025ae568  332500f9  str      x19, [x9, #0x48]
00000000025ae56c  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000025ae570  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000025ae574  c0035fd6  ret      
