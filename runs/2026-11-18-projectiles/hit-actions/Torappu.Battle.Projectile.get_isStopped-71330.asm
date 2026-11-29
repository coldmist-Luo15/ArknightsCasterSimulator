; candidate: Torappu.Battle.Projectile.get_isStopped
; image=Assembly-CSharp.dll metadata_id=71330 token=0x60116a3
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002849580  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002849584  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002849588  343205b0  adrp     x20, #0xce8e000
000000000284958c  f5f204d0  adrp     x21, #0xc6a7000
0000000002849590  88425939  ldrb     w8, [x20, #0x650]
0000000002849594  b51a40f9  ldr      x21, [x21, #0x30]
0000000002849598  f30300aa  mov      x19, x0
000000000284959c  c8000037  tbnz     w8, #0, #0x28495b4
00000000028495a0  e0f204d0  adrp     x0, #0xc6a7000
00000000028495a4  001840f9  ldr      x0, [x0, #0x30]
00000000028495a8  eed2ec97  bl       #0x237e160
00000000028495ac  28008052  mov      w8, #1
00000000028495b0  88421939  strb     w8, [x20, #0x650]
00000000028495b4  a80240f9  ldr      x8, [x21]
00000000028495b8  085d40f9  ldr      x8, [x8, #0xb8]
00000000028495bc  008940f9  ldr      x0, [x8, #0x110]
00000000028495c0  c00000b4  cbz      x0, #0x28495d8
00000000028495c4  e10313aa  mov      x1, x19
00000000028495c8  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000028495cc  e2031faa  mov      x2, xzr
00000000028495d0  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000028495d4  90399814  b        #0x4e57c14 ; XLua.DelegateBridge.__Gen_Delegate_Imp21
00000000028495d8  60924239  ldrb     w0, [x19, #0xa4]
00000000028495dc  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000028495e0  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000028495e4  c0035fd6  ret      
