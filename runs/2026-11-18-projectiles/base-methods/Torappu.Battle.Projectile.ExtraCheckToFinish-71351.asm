; candidate: Torappu.Battle.Projectile.ExtraCheckToFinish
; image=Assembly-CSharp.dll metadata_id=71351 token=0x60116b8
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002851420  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002851424  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002851428  f43105b0  adrp     x20, #0xce8e000
000000000285142c  b5f204d0  adrp     x21, #0xc6a7000
0000000002851430  88965939  ldrb     w8, [x20, #0x665]
0000000002851434  b51a40f9  ldr      x21, [x21, #0x30]
0000000002851438  f30300aa  mov      x19, x0
000000000285143c  c8000037  tbnz     w8, #0, #0x2851454
0000000002851440  a0f204d0  adrp     x0, #0xc6a7000
0000000002851444  001840f9  ldr      x0, [x0, #0x30]
0000000002851448  46b3ec97  bl       #0x237e160
000000000285144c  28008052  mov      w8, #1
0000000002851450  88961939  strb     w8, [x20, #0x665]
0000000002851454  a80240f9  ldr      x8, [x21]
0000000002851458  085d40f9  ldr      x8, [x8, #0xb8]
000000000285145c  00dd40f9  ldr      x0, [x8, #0x1b8]
0000000002851460  c00000b4  cbz      x0, #0x2851478
0000000002851464  e10313aa  mov      x1, x19
0000000002851468  f37b41a9  ldp      x19, x30, [sp, #0x10]
000000000285146c  e2031faa  mov      x2, xzr
0000000002851470  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002851474  e8199814  b        #0x4e57c14 ; XLua.DelegateBridge.__Gen_Delegate_Imp21
0000000002851478  f37b41a9  ldp      x19, x30, [sp, #0x10]
000000000285147c  20008052  mov      w0, #1
0000000002851480  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002851484  c0035fd6  ret      
