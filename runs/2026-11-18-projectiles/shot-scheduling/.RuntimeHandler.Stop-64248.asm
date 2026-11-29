; candidate: .RuntimeHandler.Stop
; image=Assembly-CSharp.dll metadata_id=64248 token=0x600faf9
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000025bc4ac  f553bea9  stp      x21, x20, [sp, #-0x20]!
00000000025bc4b0  f37b01a9  stp      x19, x30, [sp, #0x10]
00000000025bc4b4  95460590  adrp     x21, #0xce8c000
00000000025bc4b8  340505d0  adrp     x20, #0xc662000
00000000025bc4bc  a8b27f39  ldrb     w8, [x21, #0xfec]
00000000025bc4c0  94aa45f9  ldr      x20, [x20, #0xb50]
00000000025bc4c4  f30300aa  mov      x19, x0
00000000025bc4c8  28010037  tbnz     w8, #0, #0x25bc4ec
00000000025bc4cc  200505d0  adrp     x0, #0xc662000
00000000025bc4d0  00a845f9  ldr      x0, [x0, #0xb50]
00000000025bc4d4  2307f797  bl       #0x237e160
00000000025bc4d8  80030590  adrp     x0, #0xc62c000
00000000025bc4dc  000042f9  ldr      x0, [x0, #0x400]
00000000025bc4e0  2007f797  bl       #0x237e160
00000000025bc4e4  28008052  mov      w8, #1
00000000025bc4e8  a8b23f39  strb     w8, [x21, #0xfec]
00000000025bc4ec  800240f9  ldr      x0, [x20]
00000000025bc4f0  08e040b9  ldr      w8, [x0, #0xe0]
00000000025bc4f4  68000035  cbnz     w8, #0x25bc500
00000000025bc4f8  5a07f797  bl       #0x237e260
00000000025bc4fc  800240f9  ldr      x0, [x20]
00000000025bc500  085c40f9  ldr      x8, [x0, #0xb8]
00000000025bc504  601240f9  ldr      x0, [x19, #0x20]
00000000025bc508  080140f9  ldr      x8, [x8]
00000000025bc50c  680a00f9  str      x8, [x19, #0x10]
00000000025bc510  e00000b4  cbz      x0, #0x25bc52c
00000000025bc514  88030590  adrp     x8, #0xc62c000
00000000025bc518  080142f9  ldr      x8, [x8, #0x400]
00000000025bc51c  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000025bc520  010140f9  ldr      x1, [x8]
00000000025bc524  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000025bc528  c00c6615  b        #0x7f3f828
00000000025bc52c  5607f797  bl       #0x237e284
