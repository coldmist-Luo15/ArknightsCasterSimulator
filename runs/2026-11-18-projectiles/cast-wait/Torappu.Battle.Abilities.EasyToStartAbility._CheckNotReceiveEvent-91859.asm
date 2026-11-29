; candidate: Torappu.Battle.Abilities.EasyToStartAbility._CheckNotReceiveEvent
; image=Assembly-CSharp.dll metadata_id=91859 token=0x60166d4
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002ea9d08  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002ea9d0c  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002ea9d10  54ff04b0  adrp     x20, #0xce92000
0000000002ea9d14  15c004b0  adrp     x21, #0xc6aa000
0000000002ea9d18  887a5539  ldrb     w8, [x20, #0x55e]
0000000002ea9d1c  b52647f9  ldr      x21, [x21, #0xe48]
0000000002ea9d20  f30300aa  mov      x19, x0
0000000002ea9d24  c8000037  tbnz     w8, #0, #0x2ea9d3c
0000000002ea9d28  00c004b0  adrp     x0, #0xc6aa000
0000000002ea9d2c  002447f9  ldr      x0, [x0, #0xe48]
0000000002ea9d30  0c51d397  bl       #0x237e160
0000000002ea9d34  28008052  mov      w8, #1
0000000002ea9d38  887a1539  strb     w8, [x20, #0x55e]
0000000002ea9d3c  a80240f9  ldr      x8, [x21]
0000000002ea9d40  085d40f9  ldr      x8, [x8, #0xb8]
0000000002ea9d44  002540f9  ldr      x0, [x8, #0x48]
0000000002ea9d48  c00000b4  cbz      x0, #0x2ea9d60
0000000002ea9d4c  e10313aa  mov      x1, x19
0000000002ea9d50  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002ea9d54  e2031faa  mov      x2, xzr
0000000002ea9d58  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002ea9d5c  aeb77e14  b        #0x4e57c14 ; XLua.DelegateBridge.__Gen_Delegate_Imp21
0000000002ea9d60  68a24439  ldrb     w8, [x19, #0x128]
0000000002ea9d64  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002ea9d68  1f010071  cmp      w8, #0
0000000002ea9d6c  e0179f1a  cset     w0, eq
0000000002ea9d70  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002ea9d74  c0035fd6  ret      
