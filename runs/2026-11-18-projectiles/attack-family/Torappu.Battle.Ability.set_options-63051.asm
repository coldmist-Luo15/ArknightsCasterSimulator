; candidate: Torappu.Battle.Ability.set_options
; image=Assembly-CSharp.dll metadata_id=63051 token=0x600f64c
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002550398  ff4301d1  sub      sp, sp, #0x50
000000000255039c  f61300f9  str      x22, [sp, #0x20]
00000000025503a0  f55303a9  stp      x21, x20, [sp, #0x30]
00000000025503a4  f37b04a9  stp      x19, x30, [sp, #0x40]
00000000025503a8  f5490590  adrp     x21, #0xce8c000
00000000025503ac  960c05b0  adrp     x22, #0xc6e1000
00000000025503b0  a8f26c39  ldrb     w8, [x21, #0xb3c]
00000000025503b4  d63644f9  ldr      x22, [x22, #0x868]
00000000025503b8  f40301aa  mov      x20, x1
00000000025503bc  f30300aa  mov      x19, x0
00000000025503c0  c8000037  tbnz     w8, #0, #0x25503d8
00000000025503c4  800c05b0  adrp     x0, #0xc6e1000
00000000025503c8  003444f9  ldr      x0, [x0, #0x868]
00000000025503cc  65b7f897  bl       #0x237e160
00000000025503d0  28008052  mov      w8, #1
00000000025503d4  a8f22c39  strb     w8, [x21, #0xb3c]
00000000025503d8  c80240f9  ldr      x8, [x22]
00000000025503dc  085d40f9  ldr      x8, [x8, #0xb8]
00000000025503e0  008540f9  ldr      x0, [x8, #0x108]
00000000025503e4  800100b4  cbz      x0, #0x2550414
00000000025503e8  810240ad  ldp      q1, q0, [x20]
00000000025503ec  e2030091  mov      x2, sp
00000000025503f0  e10313aa  mov      x1, x19
00000000025503f4  e3031faa  mov      x3, xzr
00000000025503f8  e10300ad  stp      q1, q0, [sp]
00000000025503fc  73a2a994  bl       #0x4fb8dc8 ; XLua.DelegateBridge.__Gen_Delegate_Imp2638
0000000002550400  f37b44a9  ldp      x19, x30, [sp, #0x40]
0000000002550404  f55343a9  ldp      x21, x20, [sp, #0x30]
0000000002550408  f61340f9  ldr      x22, [sp, #0x20]
000000000255040c  ff430191  add      sp, sp, #0x50
0000000002550410  c0035fd6  ret      
0000000002550414  810240ad  ldp      q1, q0, [x20]
0000000002550418  60620291  add      x0, x19, #0x98
000000000255041c  f61340f9  ldr      x22, [sp, #0x20]
0000000002550420  e1031faa  mov      x1, xzr
0000000002550424  60828a3c  stur     q0, [x19, #0xa8]
0000000002550428  6182893c  stur     q1, [x19, #0x98]
000000000255042c  f37b44a9  ldp      x19, x30, [sp, #0x40]
0000000002550430  f55343a9  ldp      x21, x20, [sp, #0x30]
0000000002550434  ff430191  add      sp, sp, #0x50
0000000002550438  37b7f817  b        #0x237e114
