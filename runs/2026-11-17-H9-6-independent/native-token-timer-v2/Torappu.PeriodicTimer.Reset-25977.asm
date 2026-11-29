; candidate: Torappu.PeriodicTimer.Reset
; image=Assembly-CSharp.dll metadata_id=25977 token=0x600657a
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000003d23fb4  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000003d23fb8  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000003d23fbc  d58b04d0  adrp     x21, #0xce9d000
0000000003d23fc0  a8c26d39  ldrb     w8, [x21, #0xb70]
0000000003d23fc4  f403012a  mov      w20, w1
0000000003d23fc8  f30300aa  mov      x19, x0
0000000003d23fcc  c8000037  tbnz     w8, #0, #0x3d23fe4
0000000003d23fd0  a04904b0  adrp     x0, #0xc658000
0000000003d23fd4  00f443f9  ldr      x0, [x0, #0x7e8]
0000000003d23fd8  62689997  bl       #0x237e160
0000000003d23fdc  28008052  mov      w8, #1
0000000003d23fe0  a8c22d39  strb     w8, [x21, #0xb70]
0000000003d23fe4  74000036  tbz      w20, #0, #0x3d23ff0
0000000003d23fe8  600a40f9  ldr      x0, [x19, #0x10]
0000000003d23fec  0b000014  b        #0x3d24018
0000000003d23ff0  a84904b0  adrp     x8, #0xc658000
0000000003d23ff4  08f543f9  ldr      x8, [x8, #0x7e8]
0000000003d23ff8  000140f9  ldr      x0, [x8]
0000000003d23ffc  08e040b9  ldr      w8, [x0, #0xe0]
0000000003d24000  48000035  cbnz     w8, #0x3d24008
0000000003d24004  97689997  bl       #0x237e260
0000000003d24008  e0031f2a  mov      w0, wzr
0000000003d2400c  e1031faa  mov      x1, xzr
0000000003d24010  cfb45f95  bl       #0x951134c ; Torappu.FP.op_Implicit
0000000003d24014  b30000b4  cbz      x19, #0x3d24028
0000000003d24018  600e00f9  str      x0, [x19, #0x18]
0000000003d2401c  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000003d24020  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000003d24024  c0035fd6  ret      
0000000003d24028  97689997  bl       #0x237e284
