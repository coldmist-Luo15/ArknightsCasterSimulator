; candidate: Torappu.Battle.UnitMode.InitOnce
; image=Assembly-CSharp.dll metadata_id=77837 token=0x601300e
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002a54dec  f75bbda9  stp      x23, x22, [sp, #-0x30]!
0000000002a54df0  f55301a9  stp      x21, x20, [sp, #0x10]
0000000002a54df4  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000002a54df8  d62105f0  adrp     x22, #0xce8f000
0000000002a54dfc  c89a6a39  ldrb     w8, [x22, #0xaa6]
0000000002a54e00  f503022a  mov      w21, w2
0000000002a54e04  f40301aa  mov      x20, x1
0000000002a54e08  f30300aa  mov      x19, x0
0000000002a54e0c  c8000037  tbnz     w8, #0, #0x2a54e24
0000000002a54e10  40e204d0  adrp     x0, #0xc69e000
0000000002a54e14  00b042f9  ldr      x0, [x0, #0x560]
0000000002a54e18  d2a4e497  bl       #0x237e160
0000000002a54e1c  28008052  mov      w8, #1
0000000002a54e20  c89a2a39  strb     w8, [x22, #0xaa6]
0000000002a54e24  68224239  ldrb     w8, [x19, #0x88]
0000000002a54e28  68000034  cbz      w8, #0x2a54e34
0000000002a54e2c  e0031f2a  mov      w0, wzr
0000000002a54e30  23000014  b        #0x2a54ebc
0000000002a54e34  57e204d0  adrp     x23, #0xc69e000
0000000002a54e38  f7b242f9  ldr      x23, [x23, #0x560]
0000000002a54e3c  28008052  mov      w8, #1
0000000002a54e40  e00313aa  mov      x0, x19
0000000002a54e44  68220239  strb     w8, [x19, #0x88]
0000000002a54e48  148c0af8  str      x20, [x0, #0xa8]!
0000000002a54e4c  e10314aa  mov      x1, x20
0000000002a54e50  b1a4e497  bl       #0x237e114
0000000002a54e54  f40313aa  mov      x20, x19
0000000002a54e58  968e41f8  ldr      x22, [x20, #0x18]!
0000000002a54e5c  959a00b9  str      w21, [x20, #0x98]
0000000002a54e60  e00240f9  ldr      x0, [x23]
0000000002a54e64  08e040b9  ldr      w8, [x0, #0xe0]
0000000002a54e68  48000035  cbnz     w8, #0x2a54e70
0000000002a54e6c  fda4e497  bl       #0x237e260
0000000002a54e70  e00316aa  mov      x0, x22
0000000002a54e74  e1031faa  mov      x1, xzr
0000000002a54e78  e2031faa  mov      x2, xzr
0000000002a54e7c  a33db595  bl       #0x97a4508
0000000002a54e80  c0000036  tbz      w0, #0, #0x2a54e98
0000000002a54e84  e00313aa  mov      x0, x19
0000000002a54e88  e1031faa  mov      x1, xzr
0000000002a54e8c  0d28b595  bl       #0x979eec0
0000000002a54e90  e10300aa  mov      x1, x0
0000000002a54e94  02000014  b        #0x2a54e9c
0000000002a54e98  810240f9  ldr      x1, [x20]
0000000002a54e9c  e00314aa  mov      x0, x20
0000000002a54ea0  610e00f9  str      x1, [x19, #0x18]
0000000002a54ea4  9ca4e497  bl       #0x237e114
0000000002a54ea8  e00313aa  mov      x0, x19
0000000002a54eac  b4130094  bl       #0x2a59d7c ; Torappu.Battle.UnitMode._InitTalents
0000000002a54eb0  e00313aa  mov      x0, x19
0000000002a54eb4  de130094  bl       #0x2a59e2c ; Torappu.Battle.UnitMode._InitAbilities
0000000002a54eb8  20008052  mov      w0, #1
0000000002a54ebc  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002a54ec0  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002a54ec4  f75bc3a8  ldp      x23, x22, [sp], #0x30
0000000002a54ec8  c0035fd6  ret      
