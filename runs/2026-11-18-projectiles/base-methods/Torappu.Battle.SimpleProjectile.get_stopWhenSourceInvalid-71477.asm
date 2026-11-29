; candidate: Torappu.Battle.SimpleProjectile.get_stopWhenSourceInvalid
; image=Assembly-CSharp.dll metadata_id=71477 token=0x6011736
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
000000000285c9ac  f553bea9  stp      x21, x20, [sp, #-0x20]!
000000000285c9b0  f37b01a9  stp      x19, x30, [sp, #0x10]
000000000285c9b4  943105d0  adrp     x20, #0xce8e000
000000000285c9b8  95eb04f0  adrp     x21, #0xc5cf000
000000000285c9bc  884e5b39  ldrb     w8, [x20, #0x6d3]
000000000285c9c0  b57a46f9  ldr      x21, [x21, #0xcf0]
000000000285c9c4  f30300aa  mov      x19, x0
000000000285c9c8  c8000037  tbnz     w8, #0, #0x285c9e0
000000000285c9cc  80eb04f0  adrp     x0, #0xc5cf000
000000000285c9d0  007846f9  ldr      x0, [x0, #0xcf0]
000000000285c9d4  e385ec97  bl       #0x237e160
000000000285c9d8  28008052  mov      w8, #1
000000000285c9dc  884e1b39  strb     w8, [x20, #0x6d3]
000000000285c9e0  a80240f9  ldr      x8, [x21]
000000000285c9e4  085d40f9  ldr      x8, [x8, #0xb8]
000000000285c9e8  001140f9  ldr      x0, [x8, #0x20]
000000000285c9ec  c00000b4  cbz      x0, #0x285ca04
000000000285c9f0  e10313aa  mov      x1, x19
000000000285c9f4  f37b41a9  ldp      x19, x30, [sp, #0x10]
000000000285c9f8  e2031faa  mov      x2, xzr
000000000285c9fc  f553c2a8  ldp      x21, x20, [sp], #0x20
000000000285ca00  85ec9714  b        #0x4e57c14 ; XLua.DelegateBridge.__Gen_Delegate_Imp21
000000000285ca04  60aa4639  ldrb     w0, [x19, #0x1aa]
000000000285ca08  f37b41a9  ldp      x19, x30, [sp, #0x10]
000000000285ca0c  f553c2a8  ldp      x21, x20, [sp], #0x20
000000000285ca10  c0035fd6  ret      
