; candidate: Torappu.PeriodicTimer.get_isValid
; image=Assembly-CSharp.dll metadata_id=25970 token=0x6006573
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000003d23ccc  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000003d23cd0  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000003d23cd4  d58b04d0  adrp     x21, #0xce9d000
0000000003d23cd8  b44904b0  adrp     x20, #0xc658000
0000000003d23cdc  a8ae6d39  ldrb     w8, [x21, #0xb6b]
0000000003d23ce0  94f643f9  ldr      x20, [x20, #0x7e8]
0000000003d23ce4  f30300aa  mov      x19, x0
0000000003d23ce8  28010037  tbnz     w8, #0, #0x3d23d0c
0000000003d23cec  a04904b0  adrp     x0, #0xc658000
0000000003d23cf0  00f443f9  ldr      x0, [x0, #0x7e8]
0000000003d23cf4  1b699997  bl       #0x237e160
0000000003d23cf8  c04804b0  adrp     x0, #0xc63c000
0000000003d23cfc  008040f9  ldr      x0, [x0, #0x100]
0000000003d23d00  18699997  bl       #0x237e160
0000000003d23d04  28008052  mov      w8, #1
0000000003d23d08  a8ae2d39  strb     w8, [x21, #0xb6b]
0000000003d23d0c  800240f9  ldr      x0, [x20]
0000000003d23d10  d44804b0  adrp     x20, #0xc63c000
0000000003d23d14  730a40f9  ldr      x19, [x19, #0x10]
0000000003d23d18  08e040b9  ldr      w8, [x0, #0xe0]
0000000003d23d1c  948240f9  ldr      x20, [x20, #0x100]
0000000003d23d20  48000035  cbnz     w8, #0x3d23d28
0000000003d23d24  4f699997  bl       #0x237e260
0000000003d23d28  e0031f2a  mov      w0, wzr
0000000003d23d2c  e1031faa  mov      x1, xzr
0000000003d23d30  87b55f95  bl       #0x951134c ; Torappu.FP.op_Implicit
0000000003d23d34  880240f9  ldr      x8, [x20]
0000000003d23d38  f40300aa  mov      x20, x0
0000000003d23d3c  09e140b9  ldr      w9, [x8, #0xe0]
0000000003d23d40  69000035  cbnz     w9, #0x3d23d4c
0000000003d23d44  e00308aa  mov      x0, x8
0000000003d23d48  46699997  bl       #0x237e260
0000000003d23d4c  e00313aa  mov      x0, x19
0000000003d23d50  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000003d23d54  e10314aa  mov      x1, x20
0000000003d23d58  e2031faa  mov      x2, xzr
0000000003d23d5c  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000003d23d60  f9a25f15  b        #0x950c944 ; Torappu.MathUtil.GT
