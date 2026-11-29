; candidate: Torappu.Battle.Abilities.AbilitySequenceGroup.OnWaitForPostDelay
; image=Assembly-CSharp.dll metadata_id=91722 token=0x601664b
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002ea3f54  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002ea3f58  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002ea3f5c  74ff04f0  adrp     x20, #0xce92000
0000000002ea3f60  f5c204d0  adrp     x21, #0xc701000
0000000002ea3f64  88125439  ldrb     w8, [x20, #0x504]
0000000002ea3f68  b57640f9  ldr      x21, [x21, #0xe8]
0000000002ea3f6c  f30300aa  mov      x19, x0
0000000002ea3f70  28010037  tbnz     w8, #0, #0x2ea3f94
0000000002ea3f74  e0c204d0  adrp     x0, #0xc701000
0000000002ea3f78  007440f9  ldr      x0, [x0, #0xe8]
0000000002ea3f7c  7968d397  bl       #0x237e160
0000000002ea3f80  a0bf0490  adrp     x0, #0xc697000
0000000002ea3f84  004043f9  ldr      x0, [x0, #0x680]
0000000002ea3f88  7668d397  bl       #0x237e160
0000000002ea3f8c  28008052  mov      w8, #1
0000000002ea3f90  88121439  strb     w8, [x20, #0x504]
0000000002ea3f94  a80240f9  ldr      x8, [x21]
0000000002ea3f98  085d40f9  ldr      x8, [x8, #0xb8]
0000000002ea3f9c  003540f9  ldr      x0, [x8, #0x68]
0000000002ea3fa0  c00000b4  cbz      x0, #0x2ea3fb8
0000000002ea3fa4  e10313aa  mov      x1, x19
0000000002ea3fa8  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002ea3fac  e2031faa  mov      x2, xzr
0000000002ea3fb0  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002ea3fb4  7fe87e14  b        #0x4e5e1b0 ; XLua.DelegateBridge.__Gen_Delegate_Imp73
0000000002ea3fb8  a8bf0490  adrp     x8, #0xc697000
0000000002ea3fbc  084143f9  ldr      x8, [x8, #0x680]
0000000002ea3fc0  000140f9  ldr      x0, [x8]
0000000002ea3fc4  ac68d397  bl       #0x237e274
0000000002ea3fc8  a00100b4  cbz      x0, #0x2ea3ffc
0000000002ea3fcc  e1031faa  mov      x1, xzr
0000000002ea3fd0  f40300aa  mov      x20, x0
0000000002ea3fd4  18e47b95  bl       #0x8d9d034
0000000002ea3fd8  e00314aa  mov      x0, x20
0000000002ea3fdc  9f1200b9  str      wzr, [x20, #0x10]
0000000002ea3fe0  130c02f8  str      x19, [x0, #0x20]!
0000000002ea3fe4  e10313aa  mov      x1, x19
0000000002ea3fe8  4b68d397  bl       #0x237e114
0000000002ea3fec  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002ea3ff0  e00314aa  mov      x0, x20
0000000002ea3ff4  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002ea3ff8  c0035fd6  ret      
0000000002ea3ffc  a268d397  bl       #0x237e284
