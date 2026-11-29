; candidate: Torappu.Battle.Projectile.TryEliminate
; image=Assembly-CSharp.dll metadata_id=71345 token=0x60116b2
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000028555b8  f553bea9  stp      x21, x20, [sp, #-0x20]!
00000000028555bc  f37b01a9  stp      x19, x30, [sp, #0x10]
00000000028555c0  d43105b0  adrp     x20, #0xce8e000
00000000028555c4  95f204d0  adrp     x21, #0xc6a7000
00000000028555c8  887e5939  ldrb     w8, [x20, #0x65f]
00000000028555cc  b51a40f9  ldr      x21, [x21, #0x30]
00000000028555d0  f30300aa  mov      x19, x0
00000000028555d4  c8000037  tbnz     w8, #0, #0x28555ec
00000000028555d8  80f204d0  adrp     x0, #0xc6a7000
00000000028555dc  001840f9  ldr      x0, [x0, #0x30]
00000000028555e0  e0a2ec97  bl       #0x237e160
00000000028555e4  28008052  mov      w8, #1
00000000028555e8  887e1939  strb     w8, [x20, #0x65f]
00000000028555ec  a80240f9  ldr      x8, [x21]
00000000028555f0  085d40f9  ldr      x8, [x8, #0xb8]
00000000028555f4  00c540f9  ldr      x0, [x8, #0x188]
00000000028555f8  c00000b4  cbz      x0, #0x2855610
00000000028555fc  e10313aa  mov      x1, x19
0000000002855600  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002855604  e2031faa  mov      x2, xzr
0000000002855608  f553c2a8  ldp      x21, x20, [sp], #0x20
000000000285560c  82099814  b        #0x4e57c14 ; XLua.DelegateBridge.__Gen_Delegate_Imp21
0000000002855610  e00313aa  mov      x0, x19
0000000002855614  68f4ff97  bl       #0x28527b4 ; Torappu.Battle.Projectile.get_eliminatable
0000000002855618  c0000036  tbz      w0, #0, #0x2855630
000000000285561c  34008052  mov      w20, #1
0000000002855620  e00313aa  mov      x0, x19
0000000002855624  74960239  strb     w20, [x19, #0xa5]
0000000002855628  facaff97  bl       #0x2848210 ; Torappu.Battle.Projectile.StopMe
000000000285562c  02000014  b        #0x2855634
0000000002855630  f4031f2a  mov      w20, wzr
0000000002855634  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002855638  e003142a  mov      w0, w20
000000000285563c  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002855640  c0035fd6  ret      
