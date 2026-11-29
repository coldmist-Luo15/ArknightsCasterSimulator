; candidate: Torappu.FP.op_Explicit
; image=Torappu.Common.dll metadata_id=220525 token=0x6000320
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000009511c94  ff4301d1  sub      sp, sp, #0x50
0000000009511c98  f75b02a9  stp      x23, x22, [sp, #0x20]
0000000009511c9c  f55303a9  stp      x21, x20, [sp, #0x30]
0000000009511ca0  f37b04a9  stp      x19, x30, [sp, #0x40]
0000000009511ca4  55d03bd5  mrs      x21, tpidr_el0
0000000009511ca8  a81640f9  ldr      x8, [x21, #0x28]
0000000009511cac  77cd01d0  adrp     x23, #0xcebf000
0000000009511cb0  368c01d0  adrp     x22, #0xc697000
0000000009511cb4  f30301aa  mov      x19, x1
0000000009511cb8  e80f00f9  str      x8, [sp, #0x18]
0000000009511cbc  e83a5439  ldrb     w8, [x23, #0x50e]
0000000009511cc0  d63247f9  ldr      x22, [x22, #0xe60]
0000000009511cc4  f40300aa  mov      x20, x0
0000000009511cc8  c8000037  tbnz     w8, #0, #0x9511ce0
0000000009511ccc  208c01d0  adrp     x0, #0xc697000
0000000009511cd0  003047f9  ldr      x0, [x0, #0xe60]
0000000009511cd4  23b13996  bl       #0x237e160
0000000009511cd8  28008052  mov      w8, #1
0000000009511cdc  e83a1439  strb     w8, [x23, #0x50e]
0000000009511ce0  e0230091  add      x0, sp, #8
0000000009511ce4  2100c0d2  mov      x1, #0x100000000
0000000009511ce8  e2031faa  mov      x2, xzr
0000000009511cec  ffff00a9  stp      xzr, xzr, [sp, #8]
0000000009511cf0  ffa0e297  bl       #0x8dba0ec
0000000009511cf4  c00240f9  ldr      x0, [x22]
0000000009511cf8  08e040b9  ldr      w8, [x0, #0xe0]
0000000009511cfc  48000035  cbnz     w8, #0x9511d04
0000000009511d00  58b13996  bl       #0x237e260
0000000009511d04  e28f40a9  ldp      x2, x3, [sp, #8]
0000000009511d08  e00314aa  mov      x0, x20
0000000009511d0c  e10313aa  mov      x1, x19
0000000009511d10  e4031faa  mov      x4, xzr
0000000009511d14  32bae297  bl       #0x8dc05dc
0000000009511d18  e2031faa  mov      x2, xzr
0000000009511d1c  37b9e297  bl       #0x8dc01f8
0000000009511d20  a81640f9  ldr      x8, [x21, #0x28]
0000000009511d24  e90f40f9  ldr      x9, [sp, #0x18]
0000000009511d28  1f0109eb  cmp      x8, x9
0000000009511d2c  c1000054  b.ne     #0x9511d44
0000000009511d30  f37b44a9  ldp      x19, x30, [sp, #0x40]
0000000009511d34  f55343a9  ldp      x21, x20, [sp, #0x30]
0000000009511d38  f75b42a9  ldp      x23, x22, [sp, #0x20]
0000000009511d3c  ff430191  add      sp, sp, #0x50
0000000009511d40  c0035fd6  ret      
0000000009511d44  43ec2096  bl       #0x1d4ce50
