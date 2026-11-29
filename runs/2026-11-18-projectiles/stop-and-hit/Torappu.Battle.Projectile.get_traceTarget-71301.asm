; candidate: Torappu.Battle.Projectile.get_traceTarget
; image=Assembly-CSharp.dll metadata_id=71301 token=0x6011686
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
000000000284b9b8  f553bea9  stp      x21, x20, [sp, #-0x20]!
000000000284b9bc  f37b01a9  stp      x19, x30, [sp, #0x10]
000000000284b9c0  143205f0  adrp     x20, #0xce8e000
000000000284b9c4  f5f20490  adrp     x21, #0xc6a7000
000000000284b9c8  88e65839  ldrb     w8, [x20, #0x639]
000000000284b9cc  b51a40f9  ldr      x21, [x21, #0x30]
000000000284b9d0  f30300aa  mov      x19, x0
000000000284b9d4  28010037  tbnz     w8, #0, #0x284b9f8
000000000284b9d8  20f704b0  adrp     x0, #0xc730000
000000000284b9dc  00ac46f9  ldr      x0, [x0, #0xd58]
000000000284b9e0  e0c9ec97  bl       #0x237e160
000000000284b9e4  e0f20490  adrp     x0, #0xc6a7000
000000000284b9e8  001840f9  ldr      x0, [x0, #0x30]
000000000284b9ec  ddc9ec97  bl       #0x237e160
000000000284b9f0  28008052  mov      w8, #1
000000000284b9f4  88e61839  strb     w8, [x20, #0x639]
000000000284b9f8  a80240f9  ldr      x8, [x21]
000000000284b9fc  085d40f9  ldr      x8, [x8, #0xb8]
000000000284ba00  002d40f9  ldr      x0, [x8, #0x58]
000000000284ba04  c00000b4  cbz      x0, #0x284ba1c
000000000284ba08  e10313aa  mov      x1, x19
000000000284ba0c  f37b41a9  ldp      x19, x30, [sp, #0x10]
000000000284ba10  e2031faa  mov      x2, xzr
000000000284ba14  f553c2a8  ldp      x21, x20, [sp], #0x20
000000000284ba18  1fb19d14  b        #0x4fb7e94 ; XLua.DelegateBridge.__Gen_Delegate_Imp2631
000000000284ba1c  28f704b0  adrp     x8, #0xc730000
000000000284ba20  08ad46f9  ldr      x8, [x8, #0xd58]
000000000284ba24  60620491  add      x0, x19, #0x118
000000000284ba28  f37b41a9  ldp      x19, x30, [sp, #0x10]
000000000284ba2c  010140f9  ldr      x1, [x8]
000000000284ba30  f553c2a8  ldp      x21, x20, [sp], #0x20
000000000284ba34  43aa4a15  b        #0x7af6340
