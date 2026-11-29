; candidate: Torappu.Battle.Enemy.get_attackAbilityCasted
; image=Assembly-CSharp.dll metadata_id=76298 token=0x6012a0b
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000029ff8b0  f553bea9  stp      x21, x20, [sp, #-0x20]!
00000000029ff8b4  f37b01a9  stp      x19, x30, [sp, #0x10]
00000000029ff8b8  95240590  adrp     x21, #0xce8f000
00000000029ff8bc  f4e804b0  adrp     x20, #0xc71c000
00000000029ff8c0  a83a5939  ldrb     w8, [x21, #0x64e]
00000000029ff8c4  944646f9  ldr      x20, [x20, #0xc88]
00000000029ff8c8  f30300aa  mov      x19, x0
00000000029ff8cc  c8000037  tbnz     w8, #0, #0x29ff8e4
00000000029ff8d0  e0e804b0  adrp     x0, #0xc71c000
00000000029ff8d4  004446f9  ldr      x0, [x0, #0xc88]
00000000029ff8d8  22fae597  bl       #0x237e160
00000000029ff8dc  28008052  mov      w8, #1
00000000029ff8e0  a83a1939  strb     w8, [x21, #0x64e]
00000000029ff8e4  800240f9  ldr      x0, [x20]
00000000029ff8e8  08e040b9  ldr      w8, [x0, #0xe0]
00000000029ff8ec  68000035  cbnz     w8, #0x29ff8f8
00000000029ff8f0  5cfae597  bl       #0x237e260
00000000029ff8f4  800240f9  ldr      x0, [x20]
00000000029ff8f8  085c40f9  ldr      x8, [x0, #0xb8]
00000000029ff8fc  005940f9  ldr      x0, [x8, #0xb0]
00000000029ff900  c00000b4  cbz      x0, #0x29ff918
00000000029ff904  e10313aa  mov      x1, x19
00000000029ff908  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000029ff90c  e2031faa  mov      x2, xzr
00000000029ff910  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000029ff914  52889714  b        #0x4fe1a5c ; XLua.DelegateBridge.__Gen_Delegate_Imp2921
00000000029ff918  607e42f9  ldr      x0, [x19, #0x4f8]
00000000029ff91c  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000029ff920  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000029ff924  c0035fd6  ret      
