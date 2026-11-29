; candidate: Torappu.Battle.BattleController.get_deltaPlayTime
; image=Assembly-CSharp.dll metadata_id=64608 token=0x600fc61
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
000000000259a464  f40f1ef8  str      x20, [sp, #-0x20]!
000000000259a468  f37b01a9  stp      x19, x30, [sp, #0x10]
000000000259a46c  944705d0  adrp     x20, #0xce8c000
000000000259a470  730c0590  adrp     x19, #0xc726000
000000000259a474  88aa7b39  ldrb     w8, [x20, #0xeea]
000000000259a478  733a42f9  ldr      x19, [x19, #0x470]
000000000259a47c  28010037  tbnz     w8, #0, #0x259a4a0
000000000259a480  600c0590  adrp     x0, #0xc726000
000000000259a484  003842f9  ldr      x0, [x0, #0x470]
000000000259a488  368ff797  bl       #0x237e160
000000000259a48c  e00505d0  adrp     x0, #0xc658000
000000000259a490  00f443f9  ldr      x0, [x0, #0x7e8]
000000000259a494  338ff797  bl       #0x237e160
000000000259a498  28008052  mov      w8, #1
000000000259a49c  88aa3b39  strb     w8, [x20, #0xeea]
000000000259a4a0  600240f9  ldr      x0, [x19]
000000000259a4a4  ff0700f9  str      xzr, [sp, #8]
000000000259a4a8  08e040b9  ldr      w8, [x0, #0xe0]
000000000259a4ac  68000035  cbnz     w8, #0x259a4b8
000000000259a4b0  6c8ff797  bl       #0x237e260
000000000259a4b4  600240f9  ldr      x0, [x19]
000000000259a4b8  085c40f9  ldr      x8, [x0, #0xb8]
000000000259a4bc  08c142f9  ldr      x8, [x8, #0x580]
000000000259a4c0  a80000b4  cbz      x8, #0x259a4d4
000000000259a4c4  e00308aa  mov      x0, x8
000000000259a4c8  e1031faa  mov      x1, xzr
000000000259a4cc  e8efa294  bl       #0x4e5646c ; XLua.DelegateBridge.__Gen_Delegate_Imp4
000000000259a4d0  10000014  b        #0x259a510
000000000259a4d4  f30505d0  adrp     x19, #0xc658000
000000000259a4d8  08e040b9  ldr      w8, [x0, #0xe0]
000000000259a4dc  73f643f9  ldr      x19, [x19, #0x7e8]
000000000259a4e0  48000035  cbnz     w8, #0x259a4e8
000000000259a4e4  5f8ff797  bl       #0x237e260
000000000259a4e8  bdffff97  bl       #0x259a3dc ; Torappu.Battle.BattleController.get_deltaPlayTimeFP
000000000259a4ec  680240f9  ldr      x8, [x19]
000000000259a4f0  e00700f9  str      x0, [sp, #8]
000000000259a4f4  09e140b9  ldr      w9, [x8, #0xe0]
000000000259a4f8  69000035  cbnz     w9, #0x259a504
000000000259a4fc  e00308aa  mov      x0, x8
000000000259a500  588ff797  bl       #0x237e260
000000000259a504  e0230091  add      x0, sp, #8
000000000259a508  e1031faa  mov      x1, xzr
000000000259a50c  42d6bd95  bl       #0x950fe14 ; Torappu.FP.AsFloat
000000000259a510  f37b41a9  ldp      x19, x30, [sp, #0x10]
000000000259a514  f40742f8  ldr      x20, [sp], #0x20
000000000259a518  c0035fd6  ret      
