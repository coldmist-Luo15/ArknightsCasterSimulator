; candidate: Torappu.Battle.AsyncUtil.WaitWhileForFixedSeconds
; image=Assembly-CSharp.dll metadata_id=64133 token=0x600fa86
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000025ba8d8  e80f1dfc  str      d8, [sp, #-0x30]!
00000000025ba8dc  f55301a9  stp      x21, x20, [sp, #0x10]
00000000025ba8e0  f37b02a9  stp      x19, x30, [sp, #0x20]
00000000025ba8e4  944605d0  adrp     x20, #0xce8c000
00000000025ba8e8  d50005b0  adrp     x21, #0xc5d3000
00000000025ba8ec  88427f39  ldrb     w8, [x20, #0xfd0]
00000000025ba8f0  b57e45f9  ldr      x21, [x21, #0xaf8]
00000000025ba8f4  081ca04e  mov      v8.16b, v0.16b
00000000025ba8f8  f30300aa  mov      x19, x0
00000000025ba8fc  c8000037  tbnz     w8, #0, #0x25ba914
00000000025ba900  c00005b0  adrp     x0, #0xc5d3000
00000000025ba904  007c45f9  ldr      x0, [x0, #0xaf8]
00000000025ba908  160ef797  bl       #0x237e160
00000000025ba90c  28008052  mov      w8, #1
00000000025ba910  88423f39  strb     w8, [x20, #0xfd0]
00000000025ba914  a00240f9  ldr      x0, [x21]
00000000025ba918  570ef797  bl       #0x237e274
00000000025ba91c  e00100b4  cbz      x0, #0x25ba958
00000000025ba920  e1031faa  mov      x1, xzr
00000000025ba924  f40300aa  mov      x20, x0
00000000025ba928  c3899f95  bl       #0x8d9d034
00000000025ba92c  e00314aa  mov      x0, x20
00000000025ba930  9f1200b9  str      wzr, [x20, #0x10]
00000000025ba934  138c02f8  str      x19, [x0, #0x28]!
00000000025ba938  e10313aa  mov      x1, x19
00000000025ba93c  f60df797  bl       #0x237e114
00000000025ba940  882200bd  str      s8, [x20, #0x20]
00000000025ba944  e00314aa  mov      x0, x20
00000000025ba948  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025ba94c  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025ba950  e80743fc  ldr      d8, [sp], #0x30
00000000025ba954  c0035fd6  ret      
00000000025ba958  4b0ef797  bl       #0x237e284
