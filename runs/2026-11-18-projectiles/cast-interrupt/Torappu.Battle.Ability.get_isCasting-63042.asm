; candidate: Torappu.Battle.Ability.get_isCasting
; image=Assembly-CSharp.dll metadata_id=63042 token=0x600f643
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002550070  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002550074  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002550078  f4490590  adrp     x20, #0xce8c000
000000000255007c  950c05b0  adrp     x21, #0xc6e1000
0000000002550080  88ce6c39  ldrb     w8, [x20, #0xb33]
0000000002550084  b53644f9  ldr      x21, [x21, #0x868]
0000000002550088  f30300aa  mov      x19, x0
000000000255008c  c8000037  tbnz     w8, #0, #0x25500a4
0000000002550090  800c05b0  adrp     x0, #0xc6e1000
0000000002550094  003444f9  ldr      x0, [x0, #0x868]
0000000002550098  32b8f897  bl       #0x237e160
000000000255009c  28008052  mov      w8, #1
00000000025500a0  88ce2c39  strb     w8, [x20, #0xb33]
00000000025500a4  a80240f9  ldr      x8, [x21]
00000000025500a8  085d40f9  ldr      x8, [x8, #0xb8]
00000000025500ac  006140f9  ldr      x0, [x8, #0xc0]
00000000025500b0  c00000b4  cbz      x0, #0x25500c8
00000000025500b4  e10313aa  mov      x1, x19
00000000025500b8  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000025500bc  e2031faa  mov      x2, xzr
00000000025500c0  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000025500c4  d41ea414  b        #0x4e57c14 ; XLua.DelegateBridge.__Gen_Delegate_Imp21
00000000025500c8  60824139  ldrb     w0, [x19, #0x60]
00000000025500cc  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000025500d0  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000025500d4  c0035fd6  ret      
