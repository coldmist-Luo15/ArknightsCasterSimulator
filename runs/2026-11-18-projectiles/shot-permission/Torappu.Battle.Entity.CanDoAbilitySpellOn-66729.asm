; candidate: Torappu.Battle.Entity.CanDoAbilitySpellOn
; image=Assembly-CSharp.dll metadata_id=66729 token=0x60104aa
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000026803c4  f75bbda9  stp      x23, x22, [sp, #-0x30]!
00000000026803c8  f55301a9  stp      x21, x20, [sp, #0x10]
00000000026803cc  f37b02a9  stp      x19, x30, [sp, #0x20]
00000000026803d0  774005b0  adrp     x23, #0xce8d000
00000000026803d4  76fd04b0  adrp     x22, #0xc62d000
00000000026803d8  e8525e39  ldrb     w8, [x23, #0x794]
00000000026803dc  d62245f9  ldr      x22, [x22, #0xa40]
00000000026803e0  f30302aa  mov      x19, x2
00000000026803e4  f40301aa  mov      x20, x1
00000000026803e8  f50300aa  mov      x21, x0
00000000026803ec  c8000037  tbnz     w8, #0, #0x2680404
00000000026803f0  60fd04b0  adrp     x0, #0xc62d000
00000000026803f4  002045f9  ldr      x0, [x0, #0xa40]
00000000026803f8  5af7f397  bl       #0x237e160
00000000026803fc  28008052  mov      w8, #1
0000000002680400  e8521e39  strb     w8, [x23, #0x794]
0000000002680404  c00240f9  ldr      x0, [x22]
0000000002680408  08e040b9  ldr      w8, [x0, #0xe0]
000000000268040c  68000035  cbnz     w8, #0x2680418
0000000002680410  94f7f397  bl       #0x237e260
0000000002680414  c00240f9  ldr      x0, [x22]
0000000002680418  085c40f9  ldr      x8, [x0, #0xb8]
000000000268041c  00a145f9  ldr      x0, [x8, #0xb40]
0000000002680420  200100b4  cbz      x0, #0x2680444
0000000002680424  e10315aa  mov      x1, x21
0000000002680428  e20314aa  mov      x2, x20
000000000268042c  e30313aa  mov      x3, x19
0000000002680430  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002680434  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002680438  e4031faa  mov      x4, xzr
000000000268043c  f75bc3a8  ldp      x23, x22, [sp], #0x30
0000000002680440  bcdaa514  b        #0x4ff6f30 ; XLua.DelegateBridge.__Gen_Delegate_Imp3077
0000000002680444  7f0200b9  str      wzr, [x19]
0000000002680448  f37b42a9  ldp      x19, x30, [sp, #0x20]
000000000268044c  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002680450  20008052  mov      w0, #1
0000000002680454  f75bc3a8  ldp      x23, x22, [sp], #0x30
0000000002680458  c0035fd6  ret      
