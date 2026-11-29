; candidate: Torappu.Battle.Unit.OnFinish
; image=Assembly-CSharp.dll metadata_id=77694 token=0x6012f7f
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002a52ac8  f60f1df8  str      x22, [sp, #-0x30]!
0000000002a52acc  f55301a9  stp      x21, x20, [sp, #0x10]
0000000002a52ad0  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000002a52ad4  f52105b0  adrp     x21, #0xce8f000
0000000002a52ad8  36e204f0  adrp     x22, #0xc699000
0000000002a52adc  a86e6939  ldrb     w8, [x21, #0xa5b]
0000000002a52ae0  d6ba40f9  ldr      x22, [x22, #0x170]
0000000002a52ae4  f303012a  mov      w19, w1
0000000002a52ae8  f40300aa  mov      x20, x0
0000000002a52aec  88010037  tbnz     w8, #0, #0x2a52b1c
0000000002a52af0  60e20490  adrp     x0, #0xc69e000
0000000002a52af4  00b042f9  ldr      x0, [x0, #0x560]
0000000002a52af8  9aade497  bl       #0x237e160
0000000002a52afc  c0e204d0  adrp     x0, #0xc6ac000
0000000002a52b00  00a843f9  ldr      x0, [x0, #0x750]
0000000002a52b04  97ade497  bl       #0x237e160
0000000002a52b08  20e204f0  adrp     x0, #0xc699000
0000000002a52b0c  00b840f9  ldr      x0, [x0, #0x170]
0000000002a52b10  94ade497  bl       #0x237e160
0000000002a52b14  28008052  mov      w8, #1
0000000002a52b18  a86e2939  strb     w8, [x21, #0xa5b]
0000000002a52b1c  c80240f9  ldr      x8, [x22]
0000000002a52b20  085d40f9  ldr      x8, [x8, #0xb8]
0000000002a52b24  000542f9  ldr      x0, [x8, #0x408]
0000000002a52b28  000100b4  cbz      x0, #0x2a52b48
0000000002a52b2c  e10314aa  mov      x1, x20
0000000002a52b30  e203132a  mov      w2, w19
0000000002a52b34  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002a52b38  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002a52b3c  e3031faa  mov      x3, xzr
0000000002a52b40  f60743f8  ldr      x22, [sp], #0x30
0000000002a52b44  ec749614  b        #0x4fefef4 ; XLua.DelegateBridge.__Gen_Delegate_Imp3026
0000000002a52b48  e00314aa  mov      x0, x20
0000000002a52b4c  e103132a  mov      w1, w19
0000000002a52b50  e2031faa  mov      x2, xzr
0000000002a52b54  7fa0f097  bl       #0x267ad50 ; Torappu.Battle.Entity.OnFinish
0000000002a52b58  36e104b0  adrp     x22, #0xc677000
0000000002a52b5c  d66a43f9  ldr      x22, [x22, #0x6d0]
0000000002a52b60  c8024039  ldrb     w8, [x22]
0000000002a52b64  68000034  cbz      w8, #0x2a52b70
0000000002a52b68  800240f9  ldr      x0, [x20]
0000000002a52b6c  1ddce597  bl       #0x23c9be0
0000000002a52b70  880240f9  ldr      x8, [x20]
0000000002a52b74  e00314aa  mov      x0, x20
0000000002a52b78  09b145f9  ldr      x9, [x8, #0xb60]
0000000002a52b7c  01b545f9  ldr      x1, [x8, #0xb68]
0000000002a52b80  20013fd6  blr      x9
0000000002a52b84  c00a00b4  cbz      x0, #0x2a52cdc
0000000002a52b88  c8024039  ldrb     w8, [x22]
0000000002a52b8c  76e20490  adrp     x22, #0xc69e000
0000000002a52b90  d6b242f9  ldr      x22, [x22, #0x560]
0000000002a52b94  f50300aa  mov      x21, x0
0000000002a52b98  68000034  cbz      w8, #0x2a52ba4
0000000002a52b9c  a00240f9  ldr      x0, [x21]
0000000002a52ba0  10dce597  bl       #0x23c9be0
0000000002a52ba4  a80240f9  ldr      x8, [x21]
0000000002a52ba8  e00315aa  mov      x0, x21
0000000002a52bac  098941f9  ldr      x9, [x8, #0x310]
0000000002a52bb0  018d41f9  ldr      x1, [x8, #0x318]
0000000002a52bb4  20013fd6  blr      x9
0000000002a52bb8  810241f9  ldr      x1, [x20, #0x200]
0000000002a52bbc  e00314aa  mov      x0, x20
0000000002a52bc0  e2031f2a  mov      w2, wzr
0000000002a52bc4  4ff4ff97  bl       #0x2a4fd00 ; Torappu.Battle.Unit.InactiveMode
0000000002a52bc8  80220891  add      x0, x20, #0x208
0000000002a52bcc  e1031faa  mov      x1, xzr
0000000002a52bd0  9f0601f9  str      xzr, [x20, #0x208]
0000000002a52bd4  50ade497  bl       #0x237e114
0000000002a52bd8  80420891  add      x0, x20, #0x210
0000000002a52bdc  e1031faa  mov      x1, xzr
0000000002a52be0  9f0a01f9  str      xzr, [x20, #0x210]
0000000002a52be4  4cade497  bl       #0x237e114
0000000002a52be8  80620891  add      x0, x20, #0x218
0000000002a52bec  e1031faa  mov      x1, xzr
0000000002a52bf0  9f0e01f9  str      xzr, [x20, #0x218]
0000000002a52bf4  48ade497  bl       #0x237e114
0000000002a52bf8  88120991  add      x8, x20, #0x244
0000000002a52bfc  00e4006f  movi     v0.2d, #0000000000000000
0000000002a52c00  0001803d  str      q0, [x8]
0000000002a52c04  c00240f9  ldr      x0, [x22]
0000000002a52c08  95e240f9  ldr      x21, [x20, #0x1c0]
0000000002a52c0c  08e040b9  ldr      w8, [x0, #0xe0]
0000000002a52c10  48000035  cbnz     w8, #0x2a52c18
0000000002a52c14  93ade497  bl       #0x237e260
0000000002a52c18  e00315aa  mov      x0, x21
0000000002a52c1c  e1031faa  mov      x1, xzr
0000000002a52c20  e2031faa  mov      x2, xzr
0000000002a52c24  2d36b595  bl       #0x97a04d8
0000000002a52c28  60010036  tbz      w0, #0, #0x2a52c54
0000000002a52c2c  88624739  ldrb     w8, [x20, #0x1d8]
0000000002a52c30  28010035  cbnz     w8, #0x2a52c54
0000000002a52c34  80e240f9  ldr      x0, [x20, #0x1c0]
0000000002a52c38  200500b4  cbz      x0, #0x2a52cdc
0000000002a52c3c  e1031faa  mov      x1, xzr
0000000002a52c40  af30b595  bl       #0x979eefc
0000000002a52c44  c00400b4  cbz      x0, #0x2a52cdc
0000000002a52c48  e1031f2a  mov      w1, wzr
0000000002a52c4c  e2031faa  mov      x2, xzr
0000000002a52c50  7a37b595  bl       #0x97a0a38
0000000002a52c54  c00240f9  ldr      x0, [x22]
0000000002a52c58  95fa40f9  ldr      x21, [x20, #0x1f0]
0000000002a52c5c  08e040b9  ldr      w8, [x0, #0xe0]
0000000002a52c60  48000035  cbnz     w8, #0x2a52c68
0000000002a52c64  7fade497  bl       #0x237e260
0000000002a52c68  e00315aa  mov      x0, x21
0000000002a52c6c  e1031faa  mov      x1, xzr
0000000002a52c70  e2031faa  mov      x2, xzr
0000000002a52c74  1936b595  bl       #0x97a04d8
0000000002a52c78  c0000036  tbz      w0, #0, #0x2a52c90
0000000002a52c7c  80fa40f9  ldr      x0, [x20, #0x1f0]
0000000002a52c80  e00200b4  cbz      x0, #0x2a52cdc
0000000002a52c84  e1031f2a  mov      w1, wzr
0000000002a52c88  e2031faa  mov      x2, xzr
0000000002a52c8c  6b37b595  bl       #0x97a0a38
0000000002a52c90  e00314aa  mov      x0, x20
0000000002a52c94  a3dfff97  bl       #0x2a4ab20 ; Torappu.Battle.Unit.get_isDummy
0000000002a52c98  a0000036  tbz      w0, #0, #0x2a52cac
0000000002a52c9c  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002a52ca0  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002a52ca4  f60743f8  ldr      x22, [sp], #0x30
0000000002a52ca8  c0035fd6  ret      
0000000002a52cac  c8e204d0  adrp     x8, #0xc6ac000
0000000002a52cb0  08a943f9  ldr      x8, [x8, #0x750]
0000000002a52cb4  000140f9  ldr      x0, [x8]
0000000002a52cb8  d5075395  bl       #0x7f14c0c
0000000002a52cbc  000100b4  cbz      x0, #0x2a52cdc
0000000002a52cc0  e10314aa  mov      x1, x20
0000000002a52cc4  e203132a  mov      w2, w19
0000000002a52cc8  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002a52ccc  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002a52cd0  e3031faa  mov      x3, xzr
0000000002a52cd4  f60743f8  ldr      x22, [sp], #0x30
0000000002a52cd8  d176ed17  b        #0x25b081c ; Torappu.Battle.BattleController.OnUnitFinished
0000000002a52cdc  6aade497  bl       #0x237e284
