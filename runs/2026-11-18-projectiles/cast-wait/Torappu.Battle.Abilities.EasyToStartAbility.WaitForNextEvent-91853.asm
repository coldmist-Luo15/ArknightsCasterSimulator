; candidate: Torappu.Battle.Abilities.EasyToStartAbility.WaitForNextEvent
; image=Assembly-CSharp.dll metadata_id=91853 token=0x60166ce
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002ea99e8  f75bbda9  stp      x23, x22, [sp, #-0x30]!
0000000002ea99ec  f55301a9  stp      x21, x20, [sp, #0x10]
0000000002ea99f0  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000002ea99f4  56ff04b0  adrp     x22, #0xce92000
0000000002ea99f8  17c004b0  adrp     x23, #0xc6aa000
0000000002ea99fc  c8665539  ldrb     w8, [x22, #0x559]
0000000002ea9a00  f72647f9  ldr      x23, [x23, #0xe48]
0000000002ea9a04  f30302aa  mov      x19, x2
0000000002ea9a08  f403012a  mov      w20, w1
0000000002ea9a0c  f50300aa  mov      x21, x0
0000000002ea9a10  28010037  tbnz     w8, #0, #0x2ea9a34
0000000002ea9a14  00c004b0  adrp     x0, #0xc6aa000
0000000002ea9a18  002447f9  ldr      x0, [x0, #0xe48]
0000000002ea9a1c  d151d397  bl       #0x237e160
0000000002ea9a20  60ba04b0  adrp     x0, #0xc5f6000
0000000002ea9a24  007442f9  ldr      x0, [x0, #0x4e8]
0000000002ea9a28  ce51d397  bl       #0x237e160
0000000002ea9a2c  28008052  mov      w8, #1
0000000002ea9a30  c8661539  strb     w8, [x22, #0x559]
0000000002ea9a34  e80240f9  ldr      x8, [x23]
0000000002ea9a38  085d40f9  ldr      x8, [x8, #0xb8]
0000000002ea9a3c  001140f9  ldr      x0, [x8, #0x20]
0000000002ea9a40  200100b4  cbz      x0, #0x2ea9a64
0000000002ea9a44  e10315aa  mov      x1, x21
0000000002ea9a48  e203142a  mov      w2, w20
0000000002ea9a4c  e30313aa  mov      x3, x19
0000000002ea9a50  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002ea9a54  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002ea9a58  e4031faa  mov      x4, xzr
0000000002ea9a5c  f75bc3a8  ldp      x23, x22, [sp], #0x30
0000000002ea9a60  75318814  b        #0x50b6034 ; XLua.DelegateBridge.__Gen_Delegate_Imp4429
0000000002ea9a64  68ba04b0  adrp     x8, #0xc5f6000
0000000002ea9a68  087542f9  ldr      x8, [x8, #0x4e8]
0000000002ea9a6c  000140f9  ldr      x0, [x8]
0000000002ea9a70  0152d397  bl       #0x237e274
0000000002ea9a74  000200b4  cbz      x0, #0x2ea9ab4
0000000002ea9a78  e1031faa  mov      x1, xzr
0000000002ea9a7c  f60300aa  mov      x22, x0
0000000002ea9a80  6dcd7b95  bl       #0x8d9d034
0000000002ea9a84  e00316aa  mov      x0, x22
0000000002ea9a88  df1200b9  str      wzr, [x22, #0x10]
0000000002ea9a8c  150c02f8  str      x21, [x0, #0x20]!
0000000002ea9a90  e10315aa  mov      x1, x21
0000000002ea9a94  a051d397  bl       #0x237e114
0000000002ea9a98  d42a00b9  str      w20, [x22, #0x28]
0000000002ea9a9c  d31a00f9  str      x19, [x22, #0x30]
0000000002ea9aa0  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002ea9aa4  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002ea9aa8  e00316aa  mov      x0, x22
0000000002ea9aac  f75bc3a8  ldp      x23, x22, [sp], #0x30
0000000002ea9ab0  c0035fd6  ret      
0000000002ea9ab4  f451d397  bl       #0x237e284
