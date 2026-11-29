; candidate: Torappu.PeriodicTimer.Update
; image=Assembly-CSharp.dll metadata_id=25984 token=0x6006581
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000003d2436c  f60f1df8  str      x22, [sp, #-0x30]!
0000000003d24370  f55301a9  stp      x21, x20, [sp, #0x10]
0000000003d24374  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000003d24378  d58b04b0  adrp     x21, #0xce9d000
0000000003d2437c  b6490490  adrp     x22, #0xc658000
0000000003d24380  a8da6d39  ldrb     w8, [x21, #0xb76]
0000000003d24384  d6f643f9  ldr      x22, [x22, #0x7e8]
0000000003d24388  f40301aa  mov      x20, x1
0000000003d2438c  f30300aa  mov      x19, x0
0000000003d24390  c8000037  tbnz     w8, #0, #0x3d243a8
0000000003d24394  a0490490  adrp     x0, #0xc658000
0000000003d24398  00f443f9  ldr      x0, [x0, #0x7e8]
0000000003d2439c  71679997  bl       #0x237e160
0000000003d243a0  28008052  mov      w8, #1
0000000003d243a4  a8da2d39  strb     w8, [x21, #0xb76]
0000000003d243a8  c00240f9  ldr      x0, [x22]
0000000003d243ac  750e40f9  ldr      x21, [x19, #0x18]
0000000003d243b0  08e040b9  ldr      w8, [x0, #0xe0]
0000000003d243b4  48000035  cbnz     w8, #0x3d243bc
0000000003d243b8  aa679997  bl       #0x237e260
0000000003d243bc  e00315aa  mov      x0, x21
0000000003d243c0  e10314aa  mov      x1, x20
0000000003d243c4  e2031faa  mov      x2, xzr
0000000003d243c8  79af5f95  bl       #0x95101ac ; Torappu.FP.op_Subtraction
0000000003d243cc  f40300aa  mov      x20, x0
0000000003d243d0  600e00f9  str      x0, [x19, #0x18]
0000000003d243d4  e0031f2a  mov      w0, wzr
0000000003d243d8  e1031faa  mov      x1, xzr
0000000003d243dc  dcb35f95  bl       #0x951134c ; Torappu.FP.op_Implicit
0000000003d243e0  e10300aa  mov      x1, x0
0000000003d243e4  e00314aa  mov      x0, x20
0000000003d243e8  e2031faa  mov      x2, xzr
0000000003d243ec  dab25f95  bl       #0x9510f54 ; Torappu.FP.op_LessThanOrEqual
0000000003d243f0  e803002a  mov      w8, w0
0000000003d243f4  e0031f2a  mov      w0, wzr
0000000003d243f8  48010036  tbz      w8, #0, #0x3d24420
0000000003d243fc  c00240f9  ldr      x0, [x22]
0000000003d24400  08e040b9  ldr      w8, [x0, #0xe0]
0000000003d24404  48000035  cbnz     w8, #0x3d2440c
0000000003d24408  96679997  bl       #0x237e260
0000000003d2440c  e0031f2a  mov      w0, wzr
0000000003d24410  e1031faa  mov      x1, xzr
0000000003d24414  ceb35f95  bl       #0x951134c ; Torappu.FP.op_Implicit
0000000003d24418  600e00f9  str      x0, [x19, #0x18]
0000000003d2441c  20008052  mov      w0, #1
0000000003d24420  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000003d24424  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000003d24428  f60743f8  ldr      x22, [sp], #0x30
0000000003d2442c  c0035fd6  ret      
