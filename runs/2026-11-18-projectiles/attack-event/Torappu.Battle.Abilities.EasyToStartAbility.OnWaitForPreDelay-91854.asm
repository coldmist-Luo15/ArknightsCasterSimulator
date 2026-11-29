; candidate: Torappu.Battle.Abilities.EasyToStartAbility.OnWaitForPreDelay
; image=Assembly-CSharp.dll metadata_id=91854 token=0x60166cf
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002ea9ae0  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002ea9ae4  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002ea9ae8  54ff04b0  adrp     x20, #0xce92000
0000000002ea9aec  15c004b0  adrp     x21, #0xc6aa000
0000000002ea9af0  886a5539  ldrb     w8, [x20, #0x55a]
0000000002ea9af4  b52647f9  ldr      x21, [x21, #0xe48]
0000000002ea9af8  f30300aa  mov      x19, x0
0000000002ea9afc  28010037  tbnz     w8, #0, #0x2ea9b20
0000000002ea9b00  00c004b0  adrp     x0, #0xc6aa000
0000000002ea9b04  002447f9  ldr      x0, [x0, #0xe48]
0000000002ea9b08  9651d397  bl       #0x237e160
0000000002ea9b0c  e0bf0490  adrp     x0, #0xc6a5000
0000000002ea9b10  00f045f9  ldr      x0, [x0, #0xbe0]
0000000002ea9b14  9351d397  bl       #0x237e160
0000000002ea9b18  28008052  mov      w8, #1
0000000002ea9b1c  886a1539  strb     w8, [x20, #0x55a]
0000000002ea9b20  a80240f9  ldr      x8, [x21]
0000000002ea9b24  085d40f9  ldr      x8, [x8, #0xb8]
0000000002ea9b28  001540f9  ldr      x0, [x8, #0x28]
0000000002ea9b2c  c00000b4  cbz      x0, #0x2ea9b44
0000000002ea9b30  e10313aa  mov      x1, x19
0000000002ea9b34  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002ea9b38  e2031faa  mov      x2, xzr
0000000002ea9b3c  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002ea9b40  9cd17e14  b        #0x4e5e1b0 ; XLua.DelegateBridge.__Gen_Delegate_Imp73
0000000002ea9b44  e8bf0490  adrp     x8, #0xc6a5000
0000000002ea9b48  08f145f9  ldr      x8, [x8, #0xbe0]
0000000002ea9b4c  000140f9  ldr      x0, [x8]
0000000002ea9b50  c951d397  bl       #0x237e274
0000000002ea9b54  a00100b4  cbz      x0, #0x2ea9b88
0000000002ea9b58  e1031faa  mov      x1, xzr
0000000002ea9b5c  f40300aa  mov      x20, x0
0000000002ea9b60  35cd7b95  bl       #0x8d9d034
0000000002ea9b64  e00314aa  mov      x0, x20
0000000002ea9b68  9f1200b9  str      wzr, [x20, #0x10]
0000000002ea9b6c  130c02f8  str      x19, [x0, #0x20]!
0000000002ea9b70  e10313aa  mov      x1, x19
0000000002ea9b74  6851d397  bl       #0x237e114
0000000002ea9b78  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002ea9b7c  e00314aa  mov      x0, x20
0000000002ea9b80  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002ea9b84  c0035fd6  ret      
0000000002ea9b88  bf51d397  bl       #0x237e284
