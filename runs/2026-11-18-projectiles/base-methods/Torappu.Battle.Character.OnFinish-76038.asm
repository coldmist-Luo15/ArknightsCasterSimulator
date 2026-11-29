; candidate: Torappu.Battle.Character.OnFinish
; image=Assembly-CSharp.dll metadata_id=76038 token=0x6012907
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000029c2b7c  f75bbda9  stp      x23, x22, [sp, #-0x30]!
00000000029c2b80  f55301a9  stp      x21, x20, [sp, #0x10]
00000000029c2b84  f37b02a9  stp      x19, x30, [sp, #0x20]
00000000029c2b88  762605b0  adrp     x22, #0xce8f000
00000000029c2b8c  15ec04d0  adrp     x21, #0xc744000
00000000029c2b90  c86e5239  ldrb     w8, [x22, #0x49b]
00000000029c2b94  b5de46f9  ldr      x21, [x21, #0xdb8]
00000000029c2b98  f303012a  mov      w19, w1
00000000029c2b9c  f40300aa  mov      x20, x0
00000000029c2ba0  e8010037  tbnz     w8, #0, #0x29c2bdc
00000000029c2ba4  00ec04d0  adrp     x0, #0xc744000
00000000029c2ba8  00dc46f9  ldr      x0, [x0, #0xdb8]
00000000029c2bac  6dede697  bl       #0x237e160
00000000029c2bb0  e0e60490  adrp     x0, #0xc69e000
00000000029c2bb4  00b042f9  ldr      x0, [x0, #0x560]
00000000029c2bb8  6aede697  bl       #0x237e160
00000000029c2bbc  60e404f0  adrp     x0, #0xc651000
00000000029c2bc0  008c41f9  ldr      x0, [x0, #0x318]
00000000029c2bc4  67ede697  bl       #0x237e160
00000000029c2bc8  40e704d0  adrp     x0, #0xc6ac000
00000000029c2bcc  00a843f9  ldr      x0, [x0, #0x750]
00000000029c2bd0  64ede697  bl       #0x237e160
00000000029c2bd4  28008052  mov      w8, #1
00000000029c2bd8  c86e1239  strb     w8, [x22, #0x49b]
00000000029c2bdc  a00240f9  ldr      x0, [x21]
00000000029c2be0  08e040b9  ldr      w8, [x0, #0xe0]
00000000029c2be4  68000035  cbnz     w8, #0x29c2bf0
00000000029c2be8  9eede697  bl       #0x237e260
00000000029c2bec  a00240f9  ldr      x0, [x21]
00000000029c2bf0  085c40f9  ldr      x8, [x0, #0xb8]
00000000029c2bf4  006543f9  ldr      x0, [x8, #0x6c8]
00000000029c2bf8  000100b4  cbz      x0, #0x29c2c18
00000000029c2bfc  e10314aa  mov      x1, x20
00000000029c2c00  e203132a  mov      w2, w19
00000000029c2c04  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000029c2c08  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000029c2c0c  e3031faa  mov      x3, xzr
00000000029c2c10  f75bc3a8  ldp      x23, x22, [sp], #0x30
00000000029c2c14  b8b49814  b        #0x4fefef4 ; XLua.DelegateBridge.__Gen_Delegate_Imp3026
00000000029c2c18  e00314aa  mov      x0, x20
00000000029c2c1c  c1efff97  bl       #0x29beb20 ; Torappu.Battle.Character.LogSnapshotIfNot
00000000029c2c20  e00314aa  mov      x0, x20
00000000029c2c24  1ecdff97  bl       #0x29b609c ; Torappu.Battle.Character.get_sharedData
00000000029c2c28  600c00b4  cbz      x0, #0x29c2db4
00000000029c2c2c  7f2e0071  cmp      w19, #0xb
00000000029c2c30  133000b9  str      w19, [x0, #0x30]
00000000029c2c34  c0000054  b.eq     #0x29c2c4c
00000000029c2c38  e00314aa  mov      x0, x20
00000000029c2c3c  18cdff97  bl       #0x29b609c ; Torappu.Battle.Character.get_sharedData
00000000029c2c40  a00b00b4  cbz      x0, #0x29c2db4
00000000029c2c44  1f5800b9  str      wzr, [x0, #0x58]
00000000029c2c48  1f2800f9  str      xzr, [x0, #0x50]
00000000029c2c4c  f6e60490  adrp     x22, #0xc69e000
00000000029c2c50  d6b242f9  ldr      x22, [x22, #0x560]
00000000029c2c54  95e241f9  ldr      x21, [x20, #0x3c0]
00000000029c2c58  c00240f9  ldr      x0, [x22]
00000000029c2c5c  08e040b9  ldr      w8, [x0, #0xe0]
00000000029c2c60  48000035  cbnz     w8, #0x29c2c68
00000000029c2c64  7fede697  bl       #0x237e260
00000000029c2c68  e00315aa  mov      x0, x21
00000000029c2c6c  e1031faa  mov      x1, xzr
00000000029c2c70  e2031faa  mov      x2, xzr
00000000029c2c74  1976b795  bl       #0x97a04d8
00000000029c2c78  b7e504b0  adrp     x23, #0xc677000
00000000029c2c7c  f76a43f9  ldr      x23, [x23, #0x6d0]
00000000029c2c80  a0010036  tbz      w0, #0, #0x29c2cb4
00000000029c2c84  95e241f9  ldr      x21, [x20, #0x3c0]
00000000029c2c88  750900b4  cbz      x21, #0x29c2db4
00000000029c2c8c  e8024039  ldrb     w8, [x23]
00000000029c2c90  68000034  cbz      w8, #0x29c2c9c
00000000029c2c94  a00240f9  ldr      x0, [x21]
00000000029c2c98  d21be897  bl       #0x23c9be0
00000000029c2c9c  a80240f9  ldr      x8, [x21]
00000000029c2ca0  e00315aa  mov      x0, x21
00000000029c2ca4  e103132a  mov      w1, w19
00000000029c2ca8  09a142f9  ldr      x9, [x8, #0x540]
00000000029c2cac  02a542f9  ldr      x2, [x8, #0x548]
00000000029c2cb0  20013fd6  blr      x9
00000000029c2cb4  e00314aa  mov      x0, x20
00000000029c2cb8  e103132a  mov      w1, w19
00000000029c2cbc  e2031faa  mov      x2, xzr
00000000029c2cc0  823f0294  bl       #0x2a52ac8 ; Torappu.Battle.Unit.OnFinish
00000000029c2cc4  e8024039  ldrb     w8, [x23]
00000000029c2cc8  68000034  cbz      w8, #0x29c2cd4
00000000029c2ccc  800240f9  ldr      x0, [x20]
00000000029c2cd0  c41be897  bl       #0x23c9be0
00000000029c2cd4  880240f9  ldr      x8, [x20]
00000000029c2cd8  e00314aa  mov      x0, x20
00000000029c2cdc  094142f9  ldr      x9, [x8, #0x480]
00000000029c2ce0  014542f9  ldr      x1, [x8, #0x488]
00000000029c2ce4  20013fd6  blr      x9
00000000029c2ce8  c80240f9  ldr      x8, [x22]
00000000029c2cec  f50300aa  mov      x21, x0
00000000029c2cf0  09e140b9  ldr      w9, [x8, #0xe0]
00000000029c2cf4  69000035  cbnz     w9, #0x29c2d00
00000000029c2cf8  e00308aa  mov      x0, x8
00000000029c2cfc  59ede697  bl       #0x237e260
00000000029c2d00  e00315aa  mov      x0, x21
00000000029c2d04  e1031faa  mov      x1, xzr
00000000029c2d08  e2031faa  mov      x2, xzr
00000000029c2d0c  f375b795  bl       #0x97a04d8
00000000029c2d10  e0010036  tbz      w0, #0, #0x29c2d4c
00000000029c2d14  e8024039  ldrb     w8, [x23]
00000000029c2d18  68000034  cbz      w8, #0x29c2d24
00000000029c2d1c  800240f9  ldr      x0, [x20]
00000000029c2d20  b01be897  bl       #0x23c9be0
00000000029c2d24  880240f9  ldr      x8, [x20]
00000000029c2d28  e00314aa  mov      x0, x20
00000000029c2d2c  094142f9  ldr      x9, [x8, #0x480]
00000000029c2d30  014542f9  ldr      x1, [x8, #0x488]
00000000029c2d34  20013fd6  blr      x9
00000000029c2d38  e00300b4  cbz      x0, #0x29c2db4
00000000029c2d3c  e10314aa  mov      x1, x20
00000000029c2d40  e203132a  mov      w2, w19
00000000029c2d44  e3031faa  mov      x3, xzr
00000000029c2d48  f2b9f997  bl       #0x2831510 ; Torappu.Battle.Tile.OnCharacterFinished
00000000029c2d4c  808a42f9  ldr      x0, [x20, #0x510]
00000000029c2d50  200300b4  cbz      x0, #0x29c2db4
00000000029c2d54  75e404f0  adrp     x21, #0xc651000
00000000029c2d58  b58e41f9  ldr      x21, [x21, #0x318]
00000000029c2d5c  e10314aa  mov      x1, x20
00000000029c2d60  e2031faa  mov      x2, xzr
00000000029c2d64  95d50194  bl       #0x2a383b8 ; Torappu.Battle.BlockManager.ClearAllBlockees
00000000029c2d68  a00240f9  ldr      x0, [x21]
00000000029c2d6c  ce485595  bl       #0x7f150a4
00000000029c2d70  a0010036  tbz      w0, #0, #0x29c2da4
00000000029c2d74  48e704d0  adrp     x8, #0xc6ac000
00000000029c2d78  08a943f9  ldr      x8, [x8, #0x750]
00000000029c2d7c  000140f9  ldr      x0, [x8]
00000000029c2d80  a3475595  bl       #0x7f14c0c
00000000029c2d84  800100b4  cbz      x0, #0x29c2db4
00000000029c2d88  e10314aa  mov      x1, x20
00000000029c2d8c  e203132a  mov      w2, w19
00000000029c2d90  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000029c2d94  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000029c2d98  e3031faa  mov      x3, xzr
00000000029c2d9c  f75bc3a8  ldp      x23, x22, [sp], #0x30
00000000029c2da0  2ab7ef17  b        #0x25b0a48 ; Torappu.Battle.BattleController.OnCharacterFinished
00000000029c2da4  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000029c2da8  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000029c2dac  f75bc3a8  ldp      x23, x22, [sp], #0x30
00000000029c2db0  c0035fd6  ret      
00000000029c2db4  34ede697  bl       #0x237e284
