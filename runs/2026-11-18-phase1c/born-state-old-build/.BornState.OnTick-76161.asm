; candidate: .BornState.OnTick
; image=Assembly-CSharp.dll metadata_id=76161 token=0x6012982
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000029f7ad8  e80f1dfc  str      d8, [sp, #-0x30]!
00000000029f7adc  f60700f9  str      x22, [sp, #8]
00000000029f7ae0  f55301a9  stp      x21, x20, [sp, #0x10]
00000000029f7ae4  f37b02a9  stp      x19, x30, [sp, #0x20]
00000000029f7ae8  d5240590  adrp     x21, #0xce8f000
00000000029f7aec  76df04f0  adrp     x22, #0xc5e6000
00000000029f7af0  a8525739  ldrb     w8, [x21, #0x5d4]
00000000029f7af4  d6c643f9  ldr      x22, [x22, #0x788]
00000000029f7af8  f40301aa  mov      x20, x1
00000000029f7afc  f30300aa  mov      x19, x0
00000000029f7b00  88010037  tbnz     w8, #0, #0x29f7b30
00000000029f7b04  60df04f0  adrp     x0, #0xc5e6000
00000000029f7b08  00c443f9  ldr      x0, [x0, #0x788]
00000000029f7b0c  9519e697  bl       #0x237e160
00000000029f7b10  00e304b0  adrp     x0, #0xc658000
00000000029f7b14  00f443f9  ldr      x0, [x0, #0x7e8]
00000000029f7b18  9219e697  bl       #0x237e160
00000000029f7b1c  e0e104b0  adrp     x0, #0xc634000
00000000029f7b20  000446f9  ldr      x0, [x0, #0xc08]
00000000029f7b24  8f19e697  bl       #0x237e160
00000000029f7b28  28008052  mov      w8, #1
00000000029f7b2c  a8521739  strb     w8, [x21, #0x5d4]
00000000029f7b30  c80240f9  ldr      x8, [x22]
00000000029f7b34  085d40f9  ldr      x8, [x8, #0xb8]
00000000029f7b38  000540f9  ldr      x0, [x8, #8]
00000000029f7b3c  200100b4  cbz      x0, #0x29f7b60
00000000029f7b40  e10313aa  mov      x1, x19
00000000029f7b44  e20314aa  mov      x2, x20
00000000029f7b48  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000029f7b4c  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000029f7b50  f60740f9  ldr      x22, [sp, #8]
00000000029f7b54  e3031faa  mov      x3, xzr
00000000029f7b58  e80743fc  ldr      d8, [sp], #0x30
00000000029f7b5c  ca4b9214  b        #0x4e8aa84 ; XLua.DelegateBridge.__Gen_Delegate_Imp427
00000000029f7b60  f6e104b0  adrp     x22, #0xc634000
00000000029f7b64  d60646f9  ldr      x22, [x22, #0xc08]
00000000029f7b68  e00313aa  mov      x0, x19
00000000029f7b6c  c10240f9  ldr      x1, [x22]
00000000029f7b70  8c2a5595  bl       #0x7f425a0
00000000029f7b74  000700b4  cbz      x0, #0x29f7c54
00000000029f7b78  000c45bd  ldr      s0, [x0, #0x50c]
00000000029f7b7c  15e304b0  adrp     x21, #0xc658000
00000000029f7b80  b5f643f9  ldr      x21, [x21, #0x7e8]
00000000029f7b84  0820201e  fcmp     s0, #0.0
00000000029f7b88  ad020054  b.le     #0x29f7bdc
00000000029f7b8c  c10240f9  ldr      x1, [x22]
00000000029f7b90  e00313aa  mov      x0, x19
00000000029f7b94  832a5595  bl       #0x7f425a0
00000000029f7b98  e00500b4  cbz      x0, #0x29f7c54
00000000029f7b9c  a80240f9  ldr      x8, [x21]
00000000029f7ba0  080c45bd  ldr      s8, [x0, #0x50c]
00000000029f7ba4  09e140b9  ldr      w9, [x8, #0xe0]
00000000029f7ba8  69000035  cbnz     w9, #0x29f7bb4
00000000029f7bac  e00308aa  mov      x0, x8
00000000029f7bb0  ac19e697  bl       #0x237e260
00000000029f7bb4  001da84e  mov      v0.16b, v8.16b
00000000029f7bb8  e0031faa  mov      x0, xzr
00000000029f7bbc  0b61ac95  bl       #0x950ffe8 ; Torappu.FP.op_Implicit
00000000029f7bc0  600e00f9  str      x0, [x19, #0x18]
00000000029f7bc4  c10240f9  ldr      x1, [x22]
00000000029f7bc8  e00313aa  mov      x0, x19
00000000029f7bcc  752a5595  bl       #0x7f425a0
00000000029f7bd0  200400b4  cbz      x0, #0x29f7c54
00000000029f7bd4  08f0b752  mov      w8, #-0x40800000
00000000029f7bd8  080c05b9  str      w8, [x0, #0x50c]
00000000029f7bdc  a00240f9  ldr      x0, [x21]
00000000029f7be0  750e40f9  ldr      x21, [x19, #0x18]
00000000029f7be4  08e040b9  ldr      w8, [x0, #0xe0]
00000000029f7be8  48000035  cbnz     w8, #0x29f7bf0
00000000029f7bec  9d19e697  bl       #0x237e260
00000000029f7bf0  e00315aa  mov      x0, x21
00000000029f7bf4  e10314aa  mov      x1, x20
00000000029f7bf8  e2031faa  mov      x2, xzr
00000000029f7bfc  6c61ac95  bl       #0x95101ac ; Torappu.FP.op_Subtraction
00000000029f7c00  f40300aa  mov      x20, x0
00000000029f7c04  600e00f9  str      x0, [x19, #0x18]
00000000029f7c08  e0031f2a  mov      w0, wzr
00000000029f7c0c  e1031faa  mov      x1, xzr
00000000029f7c10  cf65ac95  bl       #0x951134c ; Torappu.FP.op_Implicit
00000000029f7c14  e10300aa  mov      x1, x0
00000000029f7c18  e00314aa  mov      x0, x20
00000000029f7c1c  e2031faa  mov      x2, xzr
00000000029f7c20  cd64ac95  bl       #0x9510f54 ; Torappu.FP.op_LessThanOrEqual
00000000029f7c24  e0000036  tbz      w0, #0, #0x29f7c40
00000000029f7c28  e00313aa  mov      x0, x19
00000000029f7c2c  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000029f7c30  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000029f7c34  f60740f9  ldr      x22, [sp, #8]
00000000029f7c38  e80743fc  ldr      d8, [sp], #0x30
00000000029f7c3c  07000014  b        #0x29f7c58 ; .BornState._OnLocate
00000000029f7c40  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000029f7c44  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000029f7c48  f60740f9  ldr      x22, [sp, #8]
00000000029f7c4c  e80743fc  ldr      d8, [sp], #0x30
00000000029f7c50  c0035fd6  ret      
00000000029f7c54  8c19e697  bl       #0x237e284
