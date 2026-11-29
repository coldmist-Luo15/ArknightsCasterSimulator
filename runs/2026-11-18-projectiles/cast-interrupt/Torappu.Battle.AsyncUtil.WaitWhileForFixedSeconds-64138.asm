; candidate: Torappu.Battle.AsyncUtil.WaitWhileForFixedSeconds
; image=Assembly-CSharp.dll metadata_id=64138 token=0x600fa8b
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000025bac08  f60f1df8  str      x22, [sp, #-0x30]!
00000000025bac0c  f55301a9  stp      x21, x20, [sp, #0x10]
00000000025bac10  f37b02a9  stp      x19, x30, [sp, #0x20]
00000000025bac14  954605d0  adrp     x21, #0xce8c000
00000000025bac18  d60b05f0  adrp     x22, #0xc735000
00000000025bac1c  a8567f39  ldrb     w8, [x21, #0xfd5]
00000000025bac20  d6d240f9  ldr      x22, [x22, #0x1a0]
00000000025bac24  f30301aa  mov      x19, x1
00000000025bac28  f40300aa  mov      x20, x0
00000000025bac2c  c8000037  tbnz     w8, #0, #0x25bac44
00000000025bac30  c00b05f0  adrp     x0, #0xc735000
00000000025bac34  00d040f9  ldr      x0, [x0, #0x1a0]
00000000025bac38  4a0df797  bl       #0x237e160
00000000025bac3c  28008052  mov      w8, #1
00000000025bac40  a8563f39  strb     w8, [x21, #0xfd5]
00000000025bac44  c00240f9  ldr      x0, [x22]
00000000025bac48  8b0df797  bl       #0x237e274
00000000025bac4c  e00100b4  cbz      x0, #0x25bac88
00000000025bac50  e1031faa  mov      x1, xzr
00000000025bac54  f50300aa  mov      x21, x0
00000000025bac58  f7889f95  bl       #0x8d9d034
00000000025bac5c  e00315aa  mov      x0, x21
00000000025bac60  bf1200b9  str      wzr, [x21, #0x10]
00000000025bac64  148c02f8  str      x20, [x0, #0x28]!
00000000025bac68  e10314aa  mov      x1, x20
00000000025bac6c  2a0df797  bl       #0x237e114
00000000025bac70  b31200f9  str      x19, [x21, #0x20]
00000000025bac74  e00315aa  mov      x0, x21
00000000025bac78  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025bac7c  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025bac80  f60743f8  ldr      x22, [sp], #0x30
00000000025bac84  c0035fd6  ret      
00000000025bac88  7f0df797  bl       #0x237e284
