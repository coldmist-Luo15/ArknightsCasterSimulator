; candidate: .BornState.OnTick
; image=Assembly-CSharp.dll metadata_id=76650 token=0x6012b6b
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002a17f2c  f60f1df8  str      x22, [sp, #-0x30]!
0000000002a17f30  f55301a9  stp      x21, x20, [sp, #0x10]
0000000002a17f34  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000002a17f38  d5230590  adrp     x21, #0xce8f000
0000000002a17f3c  16e104f0  adrp     x22, #0xc63a000
0000000002a17f40  a89a5d39  ldrb     w8, [x21, #0x766]
0000000002a17f44  d6d242f9  ldr      x22, [x22, #0x5a0]
0000000002a17f48  f40301aa  mov      x20, x1
0000000002a17f4c  f30300aa  mov      x19, x0
0000000002a17f50  88010037  tbnz     w8, #0, #0x2a17f80
0000000002a17f54  00e104f0  adrp     x0, #0xc63a000
0000000002a17f58  00d042f9  ldr      x0, [x0, #0x5a0]
0000000002a17f5c  8198e597  bl       #0x237e160
0000000002a17f60  00e204b0  adrp     x0, #0xc658000
0000000002a17f64  00f443f9  ldr      x0, [x0, #0x7e8]
0000000002a17f68  7e98e597  bl       #0x237e160
0000000002a17f6c  e0e504d0  adrp     x0, #0xc6d5000
0000000002a17f70  00d844f9  ldr      x0, [x0, #0x9b0]
0000000002a17f74  7b98e597  bl       #0x237e160
0000000002a17f78  28008052  mov      w8, #1
0000000002a17f7c  a89a1d39  strb     w8, [x21, #0x766]
0000000002a17f80  c80240f9  ldr      x8, [x22]
0000000002a17f84  085d40f9  ldr      x8, [x8, #0xb8]
0000000002a17f88  000940f9  ldr      x0, [x8, #0x10]
0000000002a17f8c  000100b4  cbz      x0, #0x2a17fac
0000000002a17f90  e10313aa  mov      x1, x19
0000000002a17f94  e20314aa  mov      x2, x20
0000000002a17f98  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002a17f9c  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002a17fa0  e3031faa  mov      x3, xzr
0000000002a17fa4  f60743f8  ldr      x22, [sp], #0x30
0000000002a17fa8  b7ca9114  b        #0x4e8aa84 ; XLua.DelegateBridge.__Gen_Delegate_Imp427
0000000002a17fac  08e204b0  adrp     x8, #0xc658000
0000000002a17fb0  08f543f9  ldr      x8, [x8, #0x7e8]
0000000002a17fb4  750e40f9  ldr      x21, [x19, #0x18]
0000000002a17fb8  000140f9  ldr      x0, [x8]
0000000002a17fbc  08e040b9  ldr      w8, [x0, #0xe0]
0000000002a17fc0  48000035  cbnz     w8, #0x2a17fc8
0000000002a17fc4  a798e597  bl       #0x237e260
0000000002a17fc8  e00315aa  mov      x0, x21
0000000002a17fcc  e10314aa  mov      x1, x20
0000000002a17fd0  e2031faa  mov      x2, xzr
0000000002a17fd4  76e0ab95  bl       #0x95101ac ; Torappu.FP.op_Subtraction
0000000002a17fd8  f40300aa  mov      x20, x0
0000000002a17fdc  600e00f9  str      x0, [x19, #0x18]
0000000002a17fe0  e0031f2a  mov      w0, wzr
0000000002a17fe4  e1031faa  mov      x1, xzr
0000000002a17fe8  d9e4ab95  bl       #0x951134c ; Torappu.FP.op_Implicit
0000000002a17fec  e10300aa  mov      x1, x0
0000000002a17ff0  e00314aa  mov      x0, x20
0000000002a17ff4  e2031faa  mov      x2, xzr
0000000002a17ff8  d7e3ab95  bl       #0x9510f54 ; Torappu.FP.op_LessThanOrEqual
0000000002a17ffc  40010036  tbz      w0, #0, #0x2a18024
0000000002a18000  e8e504b0  adrp     x8, #0xc6d5000
0000000002a18004  08d944f9  ldr      x8, [x8, #0x9b0]
0000000002a18008  e00313aa  mov      x0, x19
0000000002a1800c  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002a18010  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002a18014  020140f9  ldr      x2, [x8]
0000000002a18018  e1031f2a  mov      w1, wzr
0000000002a1801c  f60743f8  ldr      x22, [sp], #0x30
0000000002a18020  8ba95415  b        #0x7f4264c
0000000002a18024  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002a18028  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002a1802c  f60743f8  ldr      x22, [sp], #0x30
0000000002a18030  c0035fd6  ret      
