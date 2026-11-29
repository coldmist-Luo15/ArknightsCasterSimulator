; candidate: Torappu.Battle.Abilities.EasyToStartAbility._OnReceiveEvent
; image=Assembly-CSharp.dll metadata_id=91858 token=0x60166d3
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002ea9c88  f60f1df8  str      x22, [sp, #-0x30]!
0000000002ea9c8c  f55301a9  stp      x21, x20, [sp, #0x10]
0000000002ea9c90  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000002ea9c94  55ff04b0  adrp     x21, #0xce92000
0000000002ea9c98  16c004b0  adrp     x22, #0xc6aa000
0000000002ea9c9c  a8765539  ldrb     w8, [x21, #0x55d]
0000000002ea9ca0  d62647f9  ldr      x22, [x22, #0xe48]
0000000002ea9ca4  f40301aa  mov      x20, x1
0000000002ea9ca8  f30300aa  mov      x19, x0
0000000002ea9cac  c8000037  tbnz     w8, #0, #0x2ea9cc4
0000000002ea9cb0  00c004b0  adrp     x0, #0xc6aa000
0000000002ea9cb4  002447f9  ldr      x0, [x0, #0xe48]
0000000002ea9cb8  2a51d397  bl       #0x237e160
0000000002ea9cbc  28008052  mov      w8, #1
0000000002ea9cc0  a8761539  strb     w8, [x21, #0x55d]
0000000002ea9cc4  c80240f9  ldr      x8, [x22]
0000000002ea9cc8  085d40f9  ldr      x8, [x8, #0xb8]
0000000002ea9ccc  002140f9  ldr      x0, [x8, #0x40]
0000000002ea9cd0  000100b4  cbz      x0, #0x2ea9cf0
0000000002ea9cd4  e10313aa  mov      x1, x19
0000000002ea9cd8  e20314aa  mov      x2, x20
0000000002ea9cdc  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002ea9ce0  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002ea9ce4  e3031faa  mov      x3, xzr
0000000002ea9ce8  f60743f8  ldr      x22, [sp], #0x30
0000000002ea9cec  c2b87e14  b        #0x4e57ff4 ; XLua.DelegateBridge.__Gen_Delegate_Imp23
0000000002ea9cf0  28008052  mov      w8, #1
0000000002ea9cf4  68a20439  strb     w8, [x19, #0x128]
0000000002ea9cf8  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002ea9cfc  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002ea9d00  f60743f8  ldr      x22, [sp], #0x30
0000000002ea9d04  c0035fd6  ret      
