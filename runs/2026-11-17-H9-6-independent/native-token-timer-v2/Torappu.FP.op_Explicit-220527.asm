; candidate: Torappu.FP.op_Explicit
; image=Torappu.Common.dll metadata_id=220527 token=0x6000322
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000009511d48  ff4301d1  sub      sp, sp, #0x50
0000000009511d4c  f61300f9  str      x22, [sp, #0x20]
0000000009511d50  f55303a9  stp      x21, x20, [sp, #0x30]
0000000009511d54  f37b04a9  stp      x19, x30, [sp, #0x40]
0000000009511d58  55d03bd5  mrs      x21, tpidr_el0
0000000009511d5c  a81640f9  ldr      x8, [x21, #0x28]
0000000009511d60  74cd01d0  adrp     x20, #0xcebf000
0000000009511d64  368c01d0  adrp     x22, #0xc697000
0000000009511d68  f30300aa  mov      x19, x0
0000000009511d6c  e80f00f9  str      x8, [sp, #0x18]
0000000009511d70  883e5439  ldrb     w8, [x20, #0x50f]
0000000009511d74  d63247f9  ldr      x22, [x22, #0xe60]
0000000009511d78  c8000037  tbnz     w8, #0, #0x9511d90
0000000009511d7c  208c01d0  adrp     x0, #0xc697000
0000000009511d80  003047f9  ldr      x0, [x0, #0xe60]
0000000009511d84  f7b03996  bl       #0x237e160
0000000009511d88  28008052  mov      w8, #1
0000000009511d8c  883e1439  strb     w8, [x20, #0x50f]
0000000009511d90  c00240f9  ldr      x0, [x22]
0000000009511d94  08e040b9  ldr      w8, [x0, #0xe0]
0000000009511d98  48000035  cbnz     w8, #0x9511da0
0000000009511d9c  31b13996  bl       #0x237e260
0000000009511da0  e00313aa  mov      x0, x19
0000000009511da4  e1031faa  mov      x1, xzr
0000000009511da8  09b8e297  bl       #0x8dbfdcc
0000000009511dac  f30300aa  mov      x19, x0
0000000009511db0  f40301aa  mov      x20, x1
0000000009511db4  e0230091  add      x0, sp, #8
0000000009511db8  2100c0d2  mov      x1, #0x100000000
0000000009511dbc  e2031faa  mov      x2, xzr
0000000009511dc0  ffff00a9  stp      xzr, xzr, [sp, #8]
0000000009511dc4  caa0e297  bl       #0x8dba0ec
0000000009511dc8  e28f40a9  ldp      x2, x3, [sp, #8]
0000000009511dcc  e00313aa  mov      x0, x19
0000000009511dd0  e10314aa  mov      x1, x20
0000000009511dd4  e4031faa  mov      x4, xzr
0000000009511dd8  2dbae297  bl       #0x8dc068c
0000000009511ddc  a81640f9  ldr      x8, [x21, #0x28]
0000000009511de0  e90f40f9  ldr      x9, [sp, #0x18]
0000000009511de4  1f0109eb  cmp      x8, x9
0000000009511de8  c1000054  b.ne     #0x9511e00
0000000009511dec  f37b44a9  ldp      x19, x30, [sp, #0x40]
0000000009511df0  f55343a9  ldp      x21, x20, [sp, #0x30]
0000000009511df4  f61340f9  ldr      x22, [sp, #0x20]
0000000009511df8  ff430191  add      sp, sp, #0x50
0000000009511dfc  c0035fd6  ret      
0000000009511e00  14ec2096  bl       #0x1d4ce50
