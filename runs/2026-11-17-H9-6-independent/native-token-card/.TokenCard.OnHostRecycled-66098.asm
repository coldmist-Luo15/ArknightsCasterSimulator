; candidate: .TokenCard.OnHostRecycled
; image=Assembly-CSharp.dll metadata_id=66098 token=0x6010233
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002659b90  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002659b94  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002659b98  b4410590  adrp     x20, #0xce8d000
0000000002659b9c  f5fb0490  adrp     x21, #0xc5d5000
0000000002659ba0  88a65539  ldrb     w8, [x20, #0x569]
0000000002659ba4  b54e43f9  ldr      x21, [x21, #0x698]
0000000002659ba8  f30300aa  mov      x19, x0
0000000002659bac  c8000037  tbnz     w8, #0, #0x2659bc4
0000000002659bb0  e0fb0490  adrp     x0, #0xc5d5000
0000000002659bb4  004c43f9  ldr      x0, [x0, #0x698]
0000000002659bb8  6a91f497  bl       #0x237e160
0000000002659bbc  28008052  mov      w8, #1
0000000002659bc0  88a61539  strb     w8, [x20, #0x569]
0000000002659bc4  a80240f9  ldr      x8, [x21]
0000000002659bc8  085d40f9  ldr      x8, [x8, #0xb8]
0000000002659bcc  006d40f9  ldr      x0, [x8, #0xd8]
0000000002659bd0  c00000b4  cbz      x0, #0x2659be8
0000000002659bd4  e10313aa  mov      x1, x19
0000000002659bd8  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002659bdc  e2031faa  mov      x2, xzr
0000000002659be0  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002659be4  a2fa9f14  b        #0x4e5866c ; XLua.DelegateBridge.__Gen_Delegate_Imp27
0000000002659be8  7f320739  strb     wzr, [x19, #0x1cc]
0000000002659bec  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002659bf0  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002659bf4  c0035fd6  ret      
