; candidate: Torappu.PeriodicTimer.Reset
; image=Assembly-CSharp.dll metadata_id=25978 token=0x600657b
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000003d2402c  f75bbda9  stp      x23, x22, [sp, #-0x30]!
0000000003d24030  f55301a9  stp      x21, x20, [sp, #0x10]
0000000003d24034  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000003d24038  d78b04b0  adrp     x23, #0xce9d000
0000000003d2403c  b6490490  adrp     x22, #0xc658000
0000000003d24040  e8c66d39  ldrb     w8, [x23, #0xb71]
0000000003d24044  d6f643f9  ldr      x22, [x22, #0x7e8]
0000000003d24048  f303022a  mov      w19, w2
0000000003d2404c  f50301aa  mov      x21, x1
0000000003d24050  f40300aa  mov      x20, x0
0000000003d24054  28010037  tbnz     w8, #0, #0x3d24078
0000000003d24058  a0490490  adrp     x0, #0xc658000
0000000003d2405c  00f443f9  ldr      x0, [x0, #0x7e8]
0000000003d24060  40689997  bl       #0x237e160
0000000003d24064  a04604f0  adrp     x0, #0xc5fb000
0000000003d24068  00d847f9  ldr      x0, [x0, #0xfb0]
0000000003d2406c  3d689997  bl       #0x237e160
0000000003d24070  28008052  mov      w8, #1
0000000003d24074  e8c62d39  strb     w8, [x23, #0xb71]
0000000003d24078  c00240f9  ldr      x0, [x22]
0000000003d2407c  b64604f0  adrp     x22, #0xc5fb000
0000000003d24080  08e040b9  ldr      w8, [x0, #0xe0]
0000000003d24084  d6da47f9  ldr      x22, [x22, #0xfb0]
0000000003d24088  48000035  cbnz     w8, #0x3d24090
0000000003d2408c  75689997  bl       #0x237e260
0000000003d24090  e0031f2a  mov      w0, wzr
0000000003d24094  e1031faa  mov      x1, xzr
0000000003d24098  adb45f95  bl       #0x951134c ; Torappu.FP.op_Implicit
0000000003d2409c  c80240f9  ldr      x8, [x22]
0000000003d240a0  f60300aa  mov      x22, x0
0000000003d240a4  09e140b9  ldr      w9, [x8, #0xe0]
0000000003d240a8  69000035  cbnz     w9, #0x3d240b4
0000000003d240ac  e00308aa  mov      x0, x8
0000000003d240b0  6c689997  bl       #0x237e260
0000000003d240b4  e00316aa  mov      x0, x22
0000000003d240b8  e10315aa  mov      x1, x21
0000000003d240bc  e2031faa  mov      x2, xzr
0000000003d240c0  b1bc5f95  bl       #0x9513384 ; Torappu.TSMath.Max
0000000003d240c4  800a00f9  str      x0, [x20, #0x10]
0000000003d240c8  61020012  and      w1, w19, #1
0000000003d240cc  e00314aa  mov      x0, x20
0000000003d240d0  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000003d240d4  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000003d240d8  f75bc3a8  ldp      x23, x22, [sp], #0x30
0000000003d240dc  b6ffff17  b        #0x3d23fb4 ; Torappu.PeriodicTimer.Reset
