; candidate: Torappu.Battle.Abilities.ActiveBuffAbility.OnWaitForPostDelay
; image=Assembly-CSharp.dll metadata_id=90969 token=0x601635a
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002e5d2c0  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002e5d2c4  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002e5d2c8  b40105b0  adrp     x20, #0xce92000
0000000002e5d2cc  b5bb04d0  adrp     x21, #0xc5d3000
0000000002e5d2d0  88924a39  ldrb     w8, [x20, #0x2a4]
0000000002e5d2d4  b5ba40f9  ldr      x21, [x21, #0x170]
0000000002e5d2d8  f30300aa  mov      x19, x0
0000000002e5d2dc  28010037  tbnz     w8, #0, #0x2e5d300
0000000002e5d2e0  a0bb04d0  adrp     x0, #0xc5d3000
0000000002e5d2e4  00b840f9  ldr      x0, [x0, #0x170]
0000000002e5d2e8  9e83d497  bl       #0x237e160
0000000002e5d2ec  00bd0490  adrp     x0, #0xc5fd000
0000000002e5d2f0  001c44f9  ldr      x0, [x0, #0x838]
0000000002e5d2f4  9b83d497  bl       #0x237e160
0000000002e5d2f8  28008052  mov      w8, #1
0000000002e5d2fc  88920a39  strb     w8, [x20, #0x2a4]
0000000002e5d300  a80240f9  ldr      x8, [x21]
0000000002e5d304  085d40f9  ldr      x8, [x8, #0xb8]
0000000002e5d308  003d40f9  ldr      x0, [x8, #0x78]
0000000002e5d30c  c00000b4  cbz      x0, #0x2e5d324
0000000002e5d310  e10313aa  mov      x1, x19
0000000002e5d314  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002e5d318  e2031faa  mov      x2, xzr
0000000002e5d31c  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002e5d320  a4038014  b        #0x4e5e1b0 ; XLua.DelegateBridge.__Gen_Delegate_Imp73
0000000002e5d324  08bd0490  adrp     x8, #0xc5fd000
0000000002e5d328  081d44f9  ldr      x8, [x8, #0x838]
0000000002e5d32c  000140f9  ldr      x0, [x8]
0000000002e5d330  d183d497  bl       #0x237e274
0000000002e5d334  a00100b4  cbz      x0, #0x2e5d368
0000000002e5d338  e1031faa  mov      x1, xzr
0000000002e5d33c  f40300aa  mov      x20, x0
0000000002e5d340  3dff7c95  bl       #0x8d9d034
0000000002e5d344  e00314aa  mov      x0, x20
0000000002e5d348  9f1200b9  str      wzr, [x20, #0x10]
0000000002e5d34c  130c02f8  str      x19, [x0, #0x20]!
0000000002e5d350  e10313aa  mov      x1, x19
0000000002e5d354  7083d497  bl       #0x237e114
0000000002e5d358  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002e5d35c  e00314aa  mov      x0, x20
0000000002e5d360  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002e5d364  c0035fd6  ret      
0000000002e5d368  c783d497  bl       #0x237e284
