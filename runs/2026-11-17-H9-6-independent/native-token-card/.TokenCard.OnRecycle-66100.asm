; candidate: .TokenCard.OnRecycle
; image=Assembly-CSharp.dll metadata_id=66100 token=0x6010235
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002659ccc  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002659cd0  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002659cd4  b4410590  adrp     x20, #0xce8d000
0000000002659cd8  f5fb0490  adrp     x21, #0xc5d5000
0000000002659cdc  88ae5539  ldrb     w8, [x20, #0x56b]
0000000002659ce0  b54e43f9  ldr      x21, [x21, #0x698]
0000000002659ce4  f30300aa  mov      x19, x0
0000000002659ce8  c8000037  tbnz     w8, #0, #0x2659d00
0000000002659cec  e0fb0490  adrp     x0, #0xc5d5000
0000000002659cf0  004c43f9  ldr      x0, [x0, #0x698]
0000000002659cf4  1b91f497  bl       #0x237e160
0000000002659cf8  28008052  mov      w8, #1
0000000002659cfc  88ae1539  strb     w8, [x20, #0x56b]
0000000002659d00  a80240f9  ldr      x8, [x21]
0000000002659d04  085d40f9  ldr      x8, [x8, #0xb8]
0000000002659d08  007540f9  ldr      x0, [x8, #0xe8]
0000000002659d0c  c00000b4  cbz      x0, #0x2659d24
0000000002659d10  e10313aa  mov      x1, x19
0000000002659d14  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002659d18  e2031faa  mov      x2, xzr
0000000002659d1c  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002659d20  53fa9f14  b        #0x4e5866c ; XLua.DelegateBridge.__Gen_Delegate_Imp27
0000000002659d24  e00313aa  mov      x0, x19
0000000002659d28  e1031faa  mov      x1, xzr
0000000002659d2c  8dc9ff97  bl       #0x264c360 ; .Card.OnRecycle
0000000002659d30  e00313aa  mov      x0, x19
0000000002659d34  e1031faa  mov      x1, xzr
0000000002659d38  9ac4ff97  bl       #0x264afa0 ; .Card.get_dontOccupyMaxDeployCnt
0000000002659d3c  80000037  tbnz     w0, #0, #0x2659d4c
0000000002659d40  68d241b9  ldr      w8, [x19, #0x1d0]
0000000002659d44  08050051  sub      w8, w8, #1
0000000002659d48  68d201b9  str      w8, [x19, #0x1d0]
0000000002659d4c  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002659d50  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002659d54  c0035fd6  ret      
