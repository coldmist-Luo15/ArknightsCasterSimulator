; candidate: Torappu.Battle.Ability.InterruptIfNot
; image=Assembly-CSharp.dll metadata_id=63072 token=0x600f661
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000025513b8  f553bea9  stp      x21, x20, [sp, #-0x20]!
00000000025513bc  f37b01a9  stp      x19, x30, [sp, #0x10]
00000000025513c0  d44905f0  adrp     x20, #0xce8c000
00000000025513c4  950c0590  adrp     x21, #0xc6e1000
00000000025513c8  88366d39  ldrb     w8, [x20, #0xb4d]
00000000025513cc  b53644f9  ldr      x21, [x21, #0x868]
00000000025513d0  f30300aa  mov      x19, x0
00000000025513d4  c8000037  tbnz     w8, #0, #0x25513ec
00000000025513d8  800c0590  adrp     x0, #0xc6e1000
00000000025513dc  003444f9  ldr      x0, [x0, #0x868]
00000000025513e0  60b3f897  bl       #0x237e160
00000000025513e4  28008052  mov      w8, #1
00000000025513e8  88362d39  strb     w8, [x20, #0xb4d]
00000000025513ec  a80240f9  ldr      x8, [x21]
00000000025513f0  085d40f9  ldr      x8, [x8, #0xb8]
00000000025513f4  00c940f9  ldr      x0, [x8, #0x190]
00000000025513f8  c00000b4  cbz      x0, #0x2551410
00000000025513fc  e10313aa  mov      x1, x19
0000000002551400  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002551404  e2031faa  mov      x2, xzr
0000000002551408  f553c2a8  ldp      x21, x20, [sp], #0x20
000000000255140c  021aa414  b        #0x4e57c14 ; XLua.DelegateBridge.__Gen_Delegate_Imp21
0000000002551410  280905d0  adrp     x8, #0xc677000
0000000002551414  086943f9  ldr      x8, [x8, #0x6d0]
0000000002551418  08014039  ldrb     w8, [x8]
000000000255141c  68000034  cbz      w8, #0x2551428
0000000002551420  600240f9  ldr      x0, [x19]
0000000002551424  efe1f997  bl       #0x23c9be0
0000000002551428  680240f9  ldr      x8, [x19]
000000000255142c  e00313aa  mov      x0, x19
0000000002551430  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002551434  21008052  mov      w1, #1
0000000002551438  049942f9  ldr      x4, [x8, #0x530]
000000000255143c  039d42f9  ldr      x3, [x8, #0x538]
0000000002551440  e2031f2a  mov      w2, wzr
0000000002551444  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002551448  80001fd6  br       x4
