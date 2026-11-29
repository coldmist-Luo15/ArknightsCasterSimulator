; candidate: Torappu.Battle.Projectile.get_isEliminated
; image=Assembly-CSharp.dll metadata_id=71312 token=0x6011691
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
000000000284e230  f553bea9  stp      x21, x20, [sp, #-0x20]!
000000000284e234  f37b01a9  stp      x19, x30, [sp, #0x10]
000000000284e238  14320590  adrp     x20, #0xce8e000
000000000284e23c  d5f204b0  adrp     x21, #0xc6a7000
000000000284e240  88125939  ldrb     w8, [x20, #0x644]
000000000284e244  b51a40f9  ldr      x21, [x21, #0x30]
000000000284e248  f30300aa  mov      x19, x0
000000000284e24c  c8000037  tbnz     w8, #0, #0x284e264
000000000284e250  c0f204b0  adrp     x0, #0xc6a7000
000000000284e254  001840f9  ldr      x0, [x0, #0x30]
000000000284e258  c2bfec97  bl       #0x237e160
000000000284e25c  28008052  mov      w8, #1
000000000284e260  88121939  strb     w8, [x20, #0x644]
000000000284e264  a80240f9  ldr      x8, [x21]
000000000284e268  085d40f9  ldr      x8, [x8, #0xb8]
000000000284e26c  005940f9  ldr      x0, [x8, #0xb0]
000000000284e270  c00000b4  cbz      x0, #0x284e288
000000000284e274  e10313aa  mov      x1, x19
000000000284e278  f37b41a9  ldp      x19, x30, [sp, #0x10]
000000000284e27c  e2031faa  mov      x2, xzr
000000000284e280  f553c2a8  ldp      x21, x20, [sp], #0x20
000000000284e284  64269814  b        #0x4e57c14 ; XLua.DelegateBridge.__Gen_Delegate_Imp21
000000000284e288  60964239  ldrb     w0, [x19, #0xa5]
000000000284e28c  f37b41a9  ldp      x19, x30, [sp, #0x10]
000000000284e290  f553c2a8  ldp      x21, x20, [sp], #0x20
000000000284e294  c0035fd6  ret      
