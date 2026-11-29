; candidate: .BornState.OnExit
; image=Assembly-CSharp.dll metadata_id=76649 token=0x6012b6a
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002a17d88  f60f1df8  str      x22, [sp, #-0x30]!
0000000002a17d8c  f55301a9  stp      x21, x20, [sp, #0x10]
0000000002a17d90  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000002a17d94  d5230590  adrp     x21, #0xce8f000
0000000002a17d98  16e104f0  adrp     x22, #0xc63a000
0000000002a17d9c  a8965d39  ldrb     w8, [x21, #0x765]
0000000002a17da0  d6d242f9  ldr      x22, [x22, #0x5a0]
0000000002a17da4  f403012a  mov      w20, w1
0000000002a17da8  f30300aa  mov      x19, x0
0000000002a17dac  a8020037  tbnz     w8, #0, #0x2a17e00
0000000002a17db0  00e104f0  adrp     x0, #0xc63a000
0000000002a17db4  00d042f9  ldr      x0, [x0, #0x5a0]
0000000002a17db8  ea98e597  bl       #0x237e160
0000000002a17dbc  60e50490  adrp     x0, #0xc6c3000
0000000002a17dc0  00b047f9  ldr      x0, [x0, #0xf60]
0000000002a17dc4  e798e597  bl       #0x237e160
0000000002a17dc8  c0e704f0  adrp     x0, #0xc712000
0000000002a17dcc  002c40f9  ldr      x0, [x0, #0x58]
0000000002a17dd0  e498e597  bl       #0x237e160
0000000002a17dd4  20e204f0  adrp     x0, #0xc65e000
0000000002a17dd8  000c42f9  ldr      x0, [x0, #0x418]
0000000002a17ddc  e198e597  bl       #0x237e160
0000000002a17de0  20e804b0  adrp     x0, #0xc71c000
0000000002a17de4  00f045f9  ldr      x0, [x0, #0xbe0]
0000000002a17de8  de98e597  bl       #0x237e160
0000000002a17dec  c0e104b0  adrp     x0, #0xc650000
0000000002a17df0  007c46f9  ldr      x0, [x0, #0xcf8]
0000000002a17df4  db98e597  bl       #0x237e160
0000000002a17df8  28008052  mov      w8, #1
0000000002a17dfc  a8961d39  strb     w8, [x21, #0x765]
0000000002a17e00  c80240f9  ldr      x8, [x22]
0000000002a17e04  085d40f9  ldr      x8, [x8, #0xb8]
0000000002a17e08  000540f9  ldr      x0, [x8, #8]
0000000002a17e0c  000100b4  cbz      x0, #0x2a17e2c
0000000002a17e10  e10313aa  mov      x1, x19
0000000002a17e14  e203142a  mov      w2, w20
0000000002a17e18  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002a17e1c  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002a17e20  e3031faa  mov      x3, xzr
0000000002a17e24  f60743f8  ldr      x22, [sp], #0x30
0000000002a17e28  ca0f9114  b        #0x4e5bd50 ; XLua.DelegateBridge.__Gen_Delegate_Imp55
0000000002a17e2c  28e804b0  adrp     x8, #0xc71c000
0000000002a17e30  08f145f9  ldr      x8, [x8, #0xbe0]
0000000002a17e34  d5e704f0  adrp     x21, #0xc712000
0000000002a17e38  e00313aa  mov      x0, x19
0000000002a17e3c  e103142a  mov      w1, w20
0000000002a17e40  020140f9  ldr      x2, [x8]
0000000002a17e44  b52e40f9  ldr      x21, [x21, #0x58]
0000000002a17e48  fda95495  bl       #0x7f4263c
0000000002a17e4c  a10240f9  ldr      x1, [x21]
0000000002a17e50  74820091  add      x20, x19, #0x20
0000000002a17e54  e00314aa  mov      x0, x20
0000000002a17e58  b7774395  bl       #0x7af5d34
0000000002a17e5c  40010036  tbz      w0, #0, #0x2a17e84
0000000002a17e60  68e50490  adrp     x8, #0xc6c3000
0000000002a17e64  08b147f9  ldr      x8, [x8, #0xf60]
0000000002a17e68  e00314aa  mov      x0, x20
0000000002a17e6c  010140f9  ldr      x1, [x8]
0000000002a17e70  34794395  bl       #0x7af6340
0000000002a17e74  a00500b4  cbz      x0, #0x2a17f28
0000000002a17e78  e1031f2a  mov      w1, wzr
0000000002a17e7c  e2031faa  mov      x2, xzr
0000000002a17e80  ba6d1d94  bl       #0x3173568 ; Torappu.Battle.Effects.Effect.FinishMe
0000000002a17e84  28e204f0  adrp     x8, #0xc65e000
0000000002a17e88  080d42f9  ldr      x8, [x8, #0x418]
0000000002a17e8c  000140f9  ldr      x0, [x8]
0000000002a17e90  79f95395  bl       #0x7f16474
0000000002a17e94  a00400b4  cbz      x0, #0x2a17f28
0000000002a17e98  e1031faa  mov      x1, xzr
0000000002a17e9c  c11abc94  bl       #0x591e9a0 ; Torappu.Config.DynamicConfig.get_enableDelayUpdateTileForEnemy
0000000002a17ea0  c0030036  tbz      w0, #0, #0x2a17f18
0000000002a17ea4  d5e104b0  adrp     x21, #0xc650000
0000000002a17ea8  b57e46f9  ldr      x21, [x21, #0xcf8]
0000000002a17eac  e00313aa  mov      x0, x19
0000000002a17eb0  a10240f9  ldr      x1, [x21]
0000000002a17eb4  bba95495  bl       #0x7f425a0
0000000002a17eb8  800300b4  cbz      x0, #0x2a17f28
0000000002a17ebc  08e30490  adrp     x8, #0xc677000
0000000002a17ec0  086943f9  ldr      x8, [x8, #0x6d0]
0000000002a17ec4  f40300aa  mov      x20, x0
0000000002a17ec8  08014039  ldrb     w8, [x8]
0000000002a17ecc  68000034  cbz      w8, #0x2a17ed8
0000000002a17ed0  800240f9  ldr      x0, [x20]
0000000002a17ed4  43c7e697  bl       #0x23c9be0
0000000002a17ed8  880240f9  ldr      x8, [x20]
0000000002a17edc  e00314aa  mov      x0, x20
0000000002a17ee0  09e141f9  ldr      x9, [x8, #0x3c0]
0000000002a17ee4  01e541f9  ldr      x1, [x8, #0x3c8]
0000000002a17ee8  20013fd6  blr      x9
0000000002a17eec  60010036  tbz      w0, #0, #0x2a17f18
0000000002a17ef0  a10240f9  ldr      x1, [x21]
0000000002a17ef4  e00313aa  mov      x0, x19
0000000002a17ef8  aaa95495  bl       #0x7f425a0
0000000002a17efc  600100b4  cbz      x0, #0x2a17f28
0000000002a17f00  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002a17f04  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002a17f08  21008052  mov      w1, #1
0000000002a17f0c  e2031faa  mov      x2, xzr
0000000002a17f10  f60743f8  ldr      x22, [sp], #0x30
0000000002a17f14  fab4ff17  b        #0x2a052fc ; Torappu.Battle.Enemy._UpdateCurrentTile
0000000002a17f18  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002a17f1c  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002a17f20  f60743f8  ldr      x22, [sp], #0x30
0000000002a17f24  c0035fd6  ret      
0000000002a17f28  d798e597  bl       #0x237e284
