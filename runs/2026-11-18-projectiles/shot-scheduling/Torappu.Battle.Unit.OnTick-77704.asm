; candidate: Torappu.Battle.Unit.OnTick
; image=Assembly-CSharp.dll metadata_id=77704 token=0x6012f89
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002a53e94  f60f1df8  str      x22, [sp, #-0x30]!
0000000002a53e98  f55301a9  stp      x21, x20, [sp, #0x10]
0000000002a53e9c  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000002a53ea0  f5210590  adrp     x21, #0xce8f000
0000000002a53ea4  36e204d0  adrp     x22, #0xc699000
0000000002a53ea8  a8966939  ldrb     w8, [x21, #0xa65]
0000000002a53eac  d6ba40f9  ldr      x22, [x22, #0x170]
0000000002a53eb0  f40301aa  mov      x20, x1
0000000002a53eb4  f30300aa  mov      x19, x0
0000000002a53eb8  28010037  tbnz     w8, #0, #0x2a53edc
0000000002a53ebc  40e204f0  adrp     x0, #0xc69e000
0000000002a53ec0  00b042f9  ldr      x0, [x0, #0x560]
0000000002a53ec4  a7a8e497  bl       #0x237e160
0000000002a53ec8  20e204d0  adrp     x0, #0xc699000
0000000002a53ecc  00b840f9  ldr      x0, [x0, #0x170]
0000000002a53ed0  a4a8e497  bl       #0x237e160
0000000002a53ed4  28008052  mov      w8, #1
0000000002a53ed8  a8962939  strb     w8, [x21, #0xa65]
0000000002a53edc  c80240f9  ldr      x8, [x22]
0000000002a53ee0  085d40f9  ldr      x8, [x8, #0xb8]
0000000002a53ee4  002d42f9  ldr      x0, [x8, #0x458]
0000000002a53ee8  000100b4  cbz      x0, #0x2a53f08
0000000002a53eec  e10313aa  mov      x1, x19
0000000002a53ef0  e20314aa  mov      x2, x20
0000000002a53ef4  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002a53ef8  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002a53efc  e3031faa  mov      x3, xzr
0000000002a53f00  f60743f8  ldr      x22, [sp], #0x30
0000000002a53f04  e0da9014  b        #0x4e8aa84 ; XLua.DelegateBridge.__Gen_Delegate_Imp427
0000000002a53f08  55e204f0  adrp     x21, #0xc69e000
0000000002a53f0c  b5b242f9  ldr      x21, [x21, #0x560]
0000000002a53f10  e00313aa  mov      x0, x19
0000000002a53f14  e10314aa  mov      x1, x20
0000000002a53f18  e2031faa  mov      x2, xzr
0000000002a53f1c  c5a9f097  bl       #0x267e630 ; Torappu.Battle.Entity.OnTick
0000000002a53f20  a00240f9  ldr      x0, [x21]
0000000002a53f24  74e240f9  ldr      x20, [x19, #0x1c0]
0000000002a53f28  08e040b9  ldr      w8, [x0, #0xe0]
0000000002a53f2c  48000035  cbnz     w8, #0x2a53f34
0000000002a53f30  cca8e497  bl       #0x237e260
0000000002a53f34  e00314aa  mov      x0, x20
0000000002a53f38  e1031faa  mov      x1, xzr
0000000002a53f3c  e2031faa  mov      x2, xzr
0000000002a53f40  6631b595  bl       #0x97a04d8
0000000002a53f44  00020036  tbz      w0, #0, #0x2a53f84
0000000002a53f48  60e240f9  ldr      x0, [x19, #0x1c0]
0000000002a53f4c  400200b4  cbz      x0, #0x2a53f94
0000000002a53f50  e1031faa  mov      x1, xzr
0000000002a53f54  ea2bb595  bl       #0x979eefc
0000000002a53f58  e00100b4  cbz      x0, #0x2a53f94
0000000002a53f5c  e1031faa  mov      x1, xzr
0000000002a53f60  c732b595  bl       #0x97a0a7c
0000000002a53f64  00010036  tbz      w0, #0, #0x2a53f84
0000000002a53f68  60e240f9  ldr      x0, [x19, #0x1c0]
0000000002a53f6c  400100b4  cbz      x0, #0x2a53f94
0000000002a53f70  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002a53f74  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002a53f78  e1031faa  mov      x1, xzr
0000000002a53f7c  f60743f8  ldr      x22, [sp], #0x30
0000000002a53f80  f6ce0014  b        #0x2a87b58 ; Torappu.Battle.ShadowController.OnUpdate
0000000002a53f84  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002a53f88  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002a53f8c  f60743f8  ldr      x22, [sp], #0x30
0000000002a53f90  c0035fd6  ret      
0000000002a53f94  bca8e497  bl       #0x237e284
