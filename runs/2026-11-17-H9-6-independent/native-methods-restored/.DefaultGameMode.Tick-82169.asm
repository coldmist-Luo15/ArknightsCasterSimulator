; candidate: .DefaultGameMode.Tick
; image=Assembly-CSharp.dll metadata_id=82169 token=0x60140fa
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002bb7210  f60f1df8  str      x22, [sp, #-0x30]!
0000000002bb7214  f55301a9  stp      x21, x20, [sp, #0x10]
0000000002bb7218  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000002bb721c  d51605b0  adrp     x21, #0xce90000
0000000002bb7220  36d604f0  adrp     x22, #0xc67e000
0000000002bb7224  a8826039  ldrb     w8, [x21, #0x820]
0000000002bb7228  d6fa47f9  ldr      x22, [x22, #0xff0]
0000000002bb722c  f30301aa  mov      x19, x1
0000000002bb7230  f40300aa  mov      x20, x0
0000000002bb7234  c8000037  tbnz     w8, #0, #0x2bb724c
0000000002bb7238  20d604f0  adrp     x0, #0xc67e000
0000000002bb723c  00f847f9  ldr      x0, [x0, #0xff0]
0000000002bb7240  c81bdf97  bl       #0x237e160
0000000002bb7244  28008052  mov      w8, #1
0000000002bb7248  a8822039  strb     w8, [x21, #0x820]
0000000002bb724c  c80240f9  ldr      x8, [x22]
0000000002bb7250  085d40f9  ldr      x8, [x8, #0xb8]
0000000002bb7254  006940f9  ldr      x0, [x8, #0xd0]
0000000002bb7258  000100b4  cbz      x0, #0x2bb7278
0000000002bb725c  e10314aa  mov      x1, x20
0000000002bb7260  e20313aa  mov      x2, x19
0000000002bb7264  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002bb7268  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002bb726c  e3031faa  mov      x3, xzr
0000000002bb7270  f60743f8  ldr      x22, [sp], #0x30
0000000002bb7274  60838a14  b        #0x4e57ff4 ; XLua.DelegateBridge.__Gen_Delegate_Imp23
0000000002bb7278  88424039  ldrb     w8, [x20, #0x10]
0000000002bb727c  a8000034  cbz      w8, #0x2bb7290
0000000002bb7280  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002bb7284  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002bb7288  f60743f8  ldr      x22, [sp], #0x30
0000000002bb728c  c0035fd6  ret      
0000000002bb7290  130100b4  cbz      x19, #0x2bb72b0
0000000002bb7294  620e40f9  ldr      x2, [x19, #0x18]
0000000002bb7298  602240f9  ldr      x0, [x19, #0x40]
0000000002bb729c  611640f9  ldr      x1, [x19, #0x28]
0000000002bb72a0  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002bb72a4  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002bb72a8  f60743f8  ldr      x22, [sp], #0x30
0000000002bb72ac  40001fd6  br       x2
0000000002bb72b0  f51bdf97  bl       #0x237e284
