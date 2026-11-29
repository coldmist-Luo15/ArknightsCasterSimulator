; candidate: Torappu.Battle.Abilities.EasyToStartAbility._CheckNotReceiveEventAndTargetAlive
; image=Assembly-CSharp.dll metadata_id=91860 token=0x60166d5
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002ea9d78  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002ea9d7c  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002ea9d80  54ff04b0  adrp     x20, #0xce92000
0000000002ea9d84  15c004b0  adrp     x21, #0xc6aa000
0000000002ea9d88  887e5539  ldrb     w8, [x20, #0x55f]
0000000002ea9d8c  b52647f9  ldr      x21, [x21, #0xe48]
0000000002ea9d90  f30300aa  mov      x19, x0
0000000002ea9d94  88010037  tbnz     w8, #0, #0x2ea9dc4
0000000002ea9d98  20c00490  adrp     x0, #0xc6ad000
0000000002ea9d9c  006442f9  ldr      x0, [x0, #0x4c8]
0000000002ea9da0  f050d397  bl       #0x237e160
0000000002ea9da4  00c004b0  adrp     x0, #0xc6aa000
0000000002ea9da8  002447f9  ldr      x0, [x0, #0xe48]
0000000002ea9dac  ed50d397  bl       #0x237e160
0000000002ea9db0  e0bb04b0  adrp     x0, #0xc626000
0000000002ea9db4  00e442f9  ldr      x0, [x0, #0x5c8]
0000000002ea9db8  ea50d397  bl       #0x237e160
0000000002ea9dbc  28008052  mov      w8, #1
0000000002ea9dc0  887e1539  strb     w8, [x20, #0x55f]
0000000002ea9dc4  a80240f9  ldr      x8, [x21]
0000000002ea9dc8  085d40f9  ldr      x8, [x8, #0xb8]
0000000002ea9dcc  002940f9  ldr      x0, [x8, #0x50]
0000000002ea9dd0  c00000b4  cbz      x0, #0x2ea9de8
0000000002ea9dd4  e10313aa  mov      x1, x19
0000000002ea9dd8  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002ea9ddc  e2031faa  mov      x2, xzr
0000000002ea9de0  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002ea9de4  8cb77e14  b        #0x4e57c14 ; XLua.DelegateBridge.__Gen_Delegate_Imp21
0000000002ea9de8  68a24439  ldrb     w8, [x19, #0x128]
0000000002ea9dec  a8000034  cbz      w8, #0x2ea9e00
0000000002ea9df0  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002ea9df4  e0031f2a  mov      w0, wzr
0000000002ea9df8  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002ea9dfc  c0035fd6  ret      
0000000002ea9e00  28c00490  adrp     x8, #0xc6ad000
0000000002ea9e04  086542f9  ldr      x8, [x8, #0x4c8]
0000000002ea9e08  60864ea9  ldp      x0, x1, [x19, #0xe8]
0000000002ea9e0c  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002ea9e10  020140f9  ldr      x2, [x8]
0000000002ea9e14  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002ea9e18  ab5ed314  b        #0x63818c4
