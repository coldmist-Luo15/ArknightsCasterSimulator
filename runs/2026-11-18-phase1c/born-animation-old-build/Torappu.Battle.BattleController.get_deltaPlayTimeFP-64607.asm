; candidate: Torappu.Battle.BattleController.get_deltaPlayTimeFP
; image=Assembly-CSharp.dll metadata_id=64607 token=0x600fc60
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
000000000259a3dc  f40f1ef8  str      x20, [sp, #-0x20]!
000000000259a3e0  f37b01a9  stp      x19, x30, [sp, #0x10]
000000000259a3e4  944705d0  adrp     x20, #0xce8c000
000000000259a3e8  730c0590  adrp     x19, #0xc726000
000000000259a3ec  88a67b39  ldrb     w8, [x20, #0xee9]
000000000259a3f0  733a42f9  ldr      x19, [x19, #0x470]
000000000259a3f4  c8000037  tbnz     w8, #0, #0x259a40c
000000000259a3f8  600c0590  adrp     x0, #0xc726000
000000000259a3fc  003842f9  ldr      x0, [x0, #0x470]
000000000259a400  588ff797  bl       #0x237e160
000000000259a404  28008052  mov      w8, #1
000000000259a408  88a63b39  strb     w8, [x20, #0xee9]
000000000259a40c  600240f9  ldr      x0, [x19]
000000000259a410  08e040b9  ldr      w8, [x0, #0xe0]
000000000259a414  68000035  cbnz     w8, #0x259a420
000000000259a418  928ff797  bl       #0x237e260
000000000259a41c  600240f9  ldr      x0, [x19]
000000000259a420  095c40f9  ldr      x9, [x0, #0xb8]
000000000259a424  28bd42f9  ldr      x8, [x9, #0x578]
000000000259a428  c80000b4  cbz      x8, #0x259a440
000000000259a42c  f37b41a9  ldp      x19, x30, [sp, #0x10]
000000000259a430  e00308aa  mov      x0, x8
000000000259a434  e1031faa  mov      x1, xzr
000000000259a438  f40742f8  ldr      x20, [sp], #0x20
000000000259a43c  a9b3a814  b        #0x4fc72e0 ; XLua.DelegateBridge.__Gen_Delegate_Imp2742
000000000259a440  08e040b9  ldr      w8, [x0, #0xe0]
000000000259a444  88000035  cbnz     w8, #0x259a454
000000000259a448  868ff797  bl       #0x237e260
000000000259a44c  680240f9  ldr      x8, [x19]
000000000259a450  095d40f9  ldr      x9, [x8, #0xb8]
000000000259a454  202540f9  ldr      x0, [x9, #0x48]
000000000259a458  f37b41a9  ldp      x19, x30, [sp, #0x10]
000000000259a45c  f40742f8  ldr      x20, [sp], #0x20
000000000259a460  c0035fd6  ret      
