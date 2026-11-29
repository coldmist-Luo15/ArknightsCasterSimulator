; candidate: Torappu.Battle.Projectile.get_hasHitTraceTarget
; image=Assembly-CSharp.dll metadata_id=71313 token=0x6011692
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
000000000285289c  f553bea9  stp      x21, x20, [sp, #-0x20]!
00000000028528a0  f37b01a9  stp      x19, x30, [sp, #0x10]
00000000028528a4  f4310590  adrp     x20, #0xce8e000
00000000028528a8  b5f204b0  adrp     x21, #0xc6a7000
00000000028528ac  88165939  ldrb     w8, [x20, #0x645]
00000000028528b0  b51a40f9  ldr      x21, [x21, #0x30]
00000000028528b4  f30300aa  mov      x19, x0
00000000028528b8  c8000037  tbnz     w8, #0, #0x28528d0
00000000028528bc  a0f204b0  adrp     x0, #0xc6a7000
00000000028528c0  001840f9  ldr      x0, [x0, #0x30]
00000000028528c4  27aeec97  bl       #0x237e160
00000000028528c8  28008052  mov      w8, #1
00000000028528cc  88161939  strb     w8, [x20, #0x645]
00000000028528d0  a80240f9  ldr      x8, [x21]
00000000028528d4  085d40f9  ldr      x8, [x8, #0xb8]
00000000028528d8  005d40f9  ldr      x0, [x8, #0xb8]
00000000028528dc  c00000b4  cbz      x0, #0x28528f4
00000000028528e0  e10313aa  mov      x1, x19
00000000028528e4  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000028528e8  e2031faa  mov      x2, xzr
00000000028528ec  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000028528f0  c9149814  b        #0x4e57c14 ; XLua.DelegateBridge.__Gen_Delegate_Imp21
00000000028528f4  609e4239  ldrb     w0, [x19, #0xa7]
00000000028528f8  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000028528fc  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002852900  c0035fd6  ret      
