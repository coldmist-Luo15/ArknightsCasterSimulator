; candidate: Torappu.Battle.SimpleProjectile.get_alwaysReachInTheEnd
; image=Assembly-CSharp.dll metadata_id=71480 token=0x6011739
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
000000000285cae4  f553bea9  stp      x21, x20, [sp, #-0x20]!
000000000285cae8  f37b01a9  stp      x19, x30, [sp, #0x10]
000000000285caec  943105d0  adrp     x20, #0xce8e000
000000000285caf0  95eb04f0  adrp     x21, #0xc5cf000
000000000285caf4  885a5b39  ldrb     w8, [x20, #0x6d6]
000000000285caf8  b57a46f9  ldr      x21, [x21, #0xcf0]
000000000285cafc  f30300aa  mov      x19, x0
000000000285cb00  c8000037  tbnz     w8, #0, #0x285cb18
000000000285cb04  80eb04f0  adrp     x0, #0xc5cf000
000000000285cb08  007846f9  ldr      x0, [x0, #0xcf0]
000000000285cb0c  9585ec97  bl       #0x237e160
000000000285cb10  28008052  mov      w8, #1
000000000285cb14  885a1b39  strb     w8, [x20, #0x6d6]
000000000285cb18  a80240f9  ldr      x8, [x21]
000000000285cb1c  085d40f9  ldr      x8, [x8, #0xb8]
000000000285cb20  001d40f9  ldr      x0, [x8, #0x38]
000000000285cb24  c00000b4  cbz      x0, #0x285cb3c
000000000285cb28  e10313aa  mov      x1, x19
000000000285cb2c  f37b41a9  ldp      x19, x30, [sp, #0x10]
000000000285cb30  e2031faa  mov      x2, xzr
000000000285cb34  f553c2a8  ldp      x21, x20, [sp], #0x20
000000000285cb38  37ec9714  b        #0x4e57c14 ; XLua.DelegateBridge.__Gen_Delegate_Imp21
000000000285cb3c  60b64639  ldrb     w0, [x19, #0x1ad]
000000000285cb40  f37b41a9  ldp      x19, x30, [sp, #0x10]
000000000285cb44  f553c2a8  ldp      x21, x20, [sp], #0x20
000000000285cb48  c0035fd6  ret      
