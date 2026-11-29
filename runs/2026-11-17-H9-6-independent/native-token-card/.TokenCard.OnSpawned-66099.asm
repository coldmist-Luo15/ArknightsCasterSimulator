; candidate: .TokenCard.OnSpawned
; image=Assembly-CSharp.dll metadata_id=66099 token=0x6010234
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002659bf8  f963bca9  stp      x25, x24, [sp, #-0x40]!
0000000002659bfc  f75b01a9  stp      x23, x22, [sp, #0x10]
0000000002659c00  f55302a9  stp      x21, x20, [sp, #0x20]
0000000002659c04  f37b03a9  stp      x19, x30, [sp, #0x30]
0000000002659c08  b8410590  adrp     x24, #0xce8d000
0000000002659c0c  f9fb0490  adrp     x25, #0xc5d5000
0000000002659c10  08ab5539  ldrb     w8, [x24, #0x56a]
0000000002659c14  394f43f9  ldr      x25, [x25, #0x698]
0000000002659c18  f703042a  mov      w23, w4
0000000002659c1c  f40303aa  mov      x20, x3
0000000002659c20  f503022a  mov      w21, w2
0000000002659c24  f60301aa  mov      x22, x1
0000000002659c28  f30300aa  mov      x19, x0
0000000002659c2c  c8000037  tbnz     w8, #0, #0x2659c44
0000000002659c30  e0fb0490  adrp     x0, #0xc5d5000
0000000002659c34  004c43f9  ldr      x0, [x0, #0x698]
0000000002659c38  4a91f497  bl       #0x237e160
0000000002659c3c  28008052  mov      w8, #1
0000000002659c40  08ab1539  strb     w8, [x24, #0x56a]
0000000002659c44  280340f9  ldr      x8, [x25]
0000000002659c48  085d40f9  ldr      x8, [x8, #0xb8]
0000000002659c4c  007140f9  ldr      x0, [x8, #0xe0]
0000000002659c50  800100b4  cbz      x0, #0x2659c80
0000000002659c54  e5020012  and      w5, w23, #1
0000000002659c58  e10313aa  mov      x1, x19
0000000002659c5c  e20316aa  mov      x2, x22
0000000002659c60  e303152a  mov      w3, w21
0000000002659c64  e40314aa  mov      x4, x20
0000000002659c68  f37b43a9  ldp      x19, x30, [sp, #0x30]
0000000002659c6c  f55342a9  ldp      x21, x20, [sp, #0x20]
0000000002659c70  f75b41a9  ldp      x23, x22, [sp, #0x10]
0000000002659c74  e6031faa  mov      x6, xzr
0000000002659c78  f963c4a8  ldp      x25, x24, [sp], #0x40
0000000002659c7c  b07ba614  b        #0x4ff8b3c ; XLua.DelegateBridge.__Gen_Delegate_Imp3089
0000000002659c80  e4020012  and      w4, w23, #1
0000000002659c84  e00313aa  mov      x0, x19
0000000002659c88  e10316aa  mov      x1, x22
0000000002659c8c  e203152a  mov      w2, w21
0000000002659c90  e30314aa  mov      x3, x20
0000000002659c94  e5031faa  mov      x5, xzr
0000000002659c98  7ad1ff97  bl       #0x264e280 ; .Card.OnSpawned
0000000002659c9c  e00313aa  mov      x0, x19
0000000002659ca0  e1031faa  mov      x1, xzr
0000000002659ca4  bfc4ff97  bl       #0x264afa0 ; .Card.get_dontOccupyMaxDeployCnt
0000000002659ca8  80000037  tbnz     w0, #0, #0x2659cb8
0000000002659cac  68d241b9  ldr      w8, [x19, #0x1d0]
0000000002659cb0  08050011  add      w8, w8, #1
0000000002659cb4  68d201b9  str      w8, [x19, #0x1d0]
0000000002659cb8  f37b43a9  ldp      x19, x30, [sp, #0x30]
0000000002659cbc  f55342a9  ldp      x21, x20, [sp, #0x20]
0000000002659cc0  f75b41a9  ldp      x23, x22, [sp, #0x10]
0000000002659cc4  f963c4a8  ldp      x25, x24, [sp], #0x40
0000000002659cc8  c0035fd6  ret      
