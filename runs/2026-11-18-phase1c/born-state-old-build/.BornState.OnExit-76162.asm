; candidate: .BornState.OnExit
; image=Assembly-CSharp.dll metadata_id=76162 token=0x6012983
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000029f7d74  f60f1df8  str      x22, [sp, #-0x30]!
00000000029f7d78  f55301a9  stp      x21, x20, [sp, #0x10]
00000000029f7d7c  f37b02a9  stp      x19, x30, [sp, #0x20]
00000000029f7d80  d5240590  adrp     x21, #0xce8f000
00000000029f7d84  76df04f0  adrp     x22, #0xc5e6000
00000000029f7d88  a8565739  ldrb     w8, [x21, #0x5d5]
00000000029f7d8c  d6c643f9  ldr      x22, [x22, #0x788]
00000000029f7d90  f403012a  mov      w20, w1
00000000029f7d94  f30300aa  mov      x19, x0
00000000029f7d98  28010037  tbnz     w8, #0, #0x29f7dbc
00000000029f7d9c  60df04f0  adrp     x0, #0xc5e6000
00000000029f7da0  00c443f9  ldr      x0, [x0, #0x788]
00000000029f7da4  ef18e697  bl       #0x237e160
00000000029f7da8  e0e104b0  adrp     x0, #0xc634000
00000000029f7dac  000446f9  ldr      x0, [x0, #0xc08]
00000000029f7db0  ec18e697  bl       #0x237e160
00000000029f7db4  28008052  mov      w8, #1
00000000029f7db8  a8561739  strb     w8, [x21, #0x5d5]
00000000029f7dbc  c80240f9  ldr      x8, [x22]
00000000029f7dc0  085d40f9  ldr      x8, [x8, #0xb8]
00000000029f7dc4  000940f9  ldr      x0, [x8, #0x10]
00000000029f7dc8  000100b4  cbz      x0, #0x29f7de8
00000000029f7dcc  e10313aa  mov      x1, x19
00000000029f7dd0  e203142a  mov      w2, w20
00000000029f7dd4  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000029f7dd8  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000029f7ddc  e3031faa  mov      x3, xzr
00000000029f7de0  f60743f8  ldr      x22, [sp], #0x30
00000000029f7de4  db8f9114  b        #0x4e5bd50 ; XLua.DelegateBridge.__Gen_Delegate_Imp55
00000000029f7de8  e8e104b0  adrp     x8, #0xc634000
00000000029f7dec  080546f9  ldr      x8, [x8, #0xc08]
00000000029f7df0  e00313aa  mov      x0, x19
00000000029f7df4  010140f9  ldr      x1, [x8]
00000000029f7df8  ea295595  bl       #0x7f425a0
00000000029f7dfc  e00000b4  cbz      x0, #0x29f7e18
00000000029f7e00  28008052  mov      w8, #1
00000000029f7e04  08200239  strb     w8, [x0, #0x88]
00000000029f7e08  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000029f7e0c  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000029f7e10  f60743f8  ldr      x22, [sp], #0x30
00000000029f7e14  c0035fd6  ret      
00000000029f7e18  1b19e697  bl       #0x237e284
