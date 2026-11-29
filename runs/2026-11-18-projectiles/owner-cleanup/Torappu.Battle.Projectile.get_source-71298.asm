; candidate: Torappu.Battle.Projectile.get_source
; image=Assembly-CSharp.dll metadata_id=71298 token=0x6011683
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002848050  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002848054  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002848058  343205d0  adrp     x20, #0xce8e000
000000000284805c  f5f204f0  adrp     x21, #0xc6a7000
0000000002848060  88da5839  ldrb     w8, [x20, #0x636]
0000000002848064  b51a40f9  ldr      x21, [x21, #0x30]
0000000002848068  f30300aa  mov      x19, x0
000000000284806c  28010037  tbnz     w8, #0, #0x2848090
0000000002848070  40f70490  adrp     x0, #0xc730000
0000000002848074  00ac46f9  ldr      x0, [x0, #0xd58]
0000000002848078  3ad8ec97  bl       #0x237e160
000000000284807c  e0f204f0  adrp     x0, #0xc6a7000
0000000002848080  001840f9  ldr      x0, [x0, #0x30]
0000000002848084  37d8ec97  bl       #0x237e160
0000000002848088  28008052  mov      w8, #1
000000000284808c  88da1839  strb     w8, [x20, #0x636]
0000000002848090  a80240f9  ldr      x8, [x21]
0000000002848094  085d40f9  ldr      x8, [x8, #0xb8]
0000000002848098  002140f9  ldr      x0, [x8, #0x40]
000000000284809c  c00000b4  cbz      x0, #0x28480b4
00000000028480a0  e10313aa  mov      x1, x19
00000000028480a4  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000028480a8  e2031faa  mov      x2, xzr
00000000028480ac  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000028480b0  79bf9d14  b        #0x4fb7e94 ; XLua.DelegateBridge.__Gen_Delegate_Imp2631
00000000028480b4  48f70490  adrp     x8, #0xc730000
00000000028480b8  08ad46f9  ldr      x8, [x8, #0xd58]
00000000028480bc  60e20391  add      x0, x19, #0xf8
00000000028480c0  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000028480c4  010140f9  ldr      x1, [x8]
00000000028480c8  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000028480cc  9db84a15  b        #0x7af6340
