; candidate: Torappu.Battle.Projectile.Interrupt
; image=Assembly-CSharp.dll metadata_id=71343 token=0x60116b0
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
000000000284a650  f553bea9  stp      x21, x20, [sp, #-0x20]!
000000000284a654  f37b01a9  stp      x19, x30, [sp, #0x10]
000000000284a658  34320590  adrp     x20, #0xce8e000
000000000284a65c  f5f204b0  adrp     x21, #0xc6a7000
000000000284a660  88765939  ldrb     w8, [x20, #0x65d]
000000000284a664  b51a40f9  ldr      x21, [x21, #0x30]
000000000284a668  f30300aa  mov      x19, x0
000000000284a66c  c8000037  tbnz     w8, #0, #0x284a684
000000000284a670  e0f204b0  adrp     x0, #0xc6a7000
000000000284a674  001840f9  ldr      x0, [x0, #0x30]
000000000284a678  baceec97  bl       #0x237e160
000000000284a67c  28008052  mov      w8, #1
000000000284a680  88761939  strb     w8, [x20, #0x65d]
000000000284a684  a80240f9  ldr      x8, [x21]
000000000284a688  085d40f9  ldr      x8, [x8, #0xb8]
000000000284a68c  00bd40f9  ldr      x0, [x8, #0x178]
000000000284a690  c00000b4  cbz      x0, #0x284a6a8
000000000284a694  e10313aa  mov      x1, x19
000000000284a698  f37b41a9  ldp      x19, x30, [sp, #0x10]
000000000284a69c  e2031faa  mov      x2, xzr
000000000284a6a0  f553c2a8  ldp      x21, x20, [sp], #0x20
000000000284a6a4  f2379814  b        #0x4e5866c ; XLua.DelegateBridge.__Gen_Delegate_Imp27
000000000284a6a8  e00313aa  mov      x0, x19
000000000284a6ac  f37b41a9  ldp      x19, x30, [sp, #0x10]
000000000284a6b0  f553c2a8  ldp      x21, x20, [sp], #0x20
000000000284a6b4  d7f6ff17  b        #0x2848210 ; Torappu.Battle.Projectile.StopMe
