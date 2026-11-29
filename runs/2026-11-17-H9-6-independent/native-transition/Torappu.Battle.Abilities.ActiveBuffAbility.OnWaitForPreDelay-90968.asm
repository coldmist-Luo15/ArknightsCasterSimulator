; candidate: Torappu.Battle.Abilities.ActiveBuffAbility.OnWaitForPreDelay
; image=Assembly-CSharp.dll metadata_id=90968 token=0x6016359
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002e5d1ec  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002e5d1f0  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002e5d1f4  b40105b0  adrp     x20, #0xce92000
0000000002e5d1f8  b5bb04d0  adrp     x21, #0xc5d3000
0000000002e5d1fc  888e4a39  ldrb     w8, [x20, #0x2a3]
0000000002e5d200  b5ba40f9  ldr      x21, [x21, #0x170]
0000000002e5d204  f30300aa  mov      x19, x0
0000000002e5d208  28010037  tbnz     w8, #0, #0x2e5d22c
0000000002e5d20c  a0bb04d0  adrp     x0, #0xc5d3000
0000000002e5d210  00b840f9  ldr      x0, [x0, #0x170]
0000000002e5d214  d383d497  bl       #0x237e160
0000000002e5d218  e0c404f0  adrp     x0, #0xc6fc000
0000000002e5d21c  004046f9  ldr      x0, [x0, #0xc80]
0000000002e5d220  d083d497  bl       #0x237e160
0000000002e5d224  28008052  mov      w8, #1
0000000002e5d228  888e0a39  strb     w8, [x20, #0x2a3]
0000000002e5d22c  a80240f9  ldr      x8, [x21]
0000000002e5d230  085d40f9  ldr      x8, [x8, #0xb8]
0000000002e5d234  003940f9  ldr      x0, [x8, #0x70]
0000000002e5d238  c00000b4  cbz      x0, #0x2e5d250
0000000002e5d23c  e10313aa  mov      x1, x19
0000000002e5d240  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002e5d244  e2031faa  mov      x2, xzr
0000000002e5d248  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002e5d24c  d9038014  b        #0x4e5e1b0 ; XLua.DelegateBridge.__Gen_Delegate_Imp73
0000000002e5d250  e8c404f0  adrp     x8, #0xc6fc000
0000000002e5d254  084146f9  ldr      x8, [x8, #0xc80]
0000000002e5d258  000140f9  ldr      x0, [x8]
0000000002e5d25c  0684d497  bl       #0x237e274
0000000002e5d260  a00100b4  cbz      x0, #0x2e5d294
0000000002e5d264  e1031faa  mov      x1, xzr
0000000002e5d268  f40300aa  mov      x20, x0
0000000002e5d26c  72ff7c95  bl       #0x8d9d034
0000000002e5d270  e00314aa  mov      x0, x20
0000000002e5d274  9f1200b9  str      wzr, [x20, #0x10]
0000000002e5d278  130c02f8  str      x19, [x0, #0x20]!
0000000002e5d27c  e10313aa  mov      x1, x19
0000000002e5d280  a583d497  bl       #0x237e114
0000000002e5d284  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002e5d288  e00314aa  mov      x0, x20
0000000002e5d28c  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002e5d290  c0035fd6  ret      
0000000002e5d294  fc83d497  bl       #0x237e284
