; candidate: Torappu.Battle.Projectile.get_ability
; image=Assembly-CSharp.dll metadata_id=71303 token=0x6011688
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002845a50  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002845a54  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002845a58  543205b0  adrp     x20, #0xce8e000
0000000002845a5c  15f304d0  adrp     x21, #0xc6a7000
0000000002845a60  88ee5839  ldrb     w8, [x20, #0x63b]
0000000002845a64  b51a40f9  ldr      x21, [x21, #0x30]
0000000002845a68  f30300aa  mov      x19, x0
0000000002845a6c  28010037  tbnz     w8, #0, #0x2845a90
0000000002845a70  40ed0490  adrp     x0, #0xc5ed000
0000000002845a74  007044f9  ldr      x0, [x0, #0x8e0]
0000000002845a78  bae1ec97  bl       #0x237e160
0000000002845a7c  00f304d0  adrp     x0, #0xc6a7000
0000000002845a80  001840f9  ldr      x0, [x0, #0x30]
0000000002845a84  b7e1ec97  bl       #0x237e160
0000000002845a88  28008052  mov      w8, #1
0000000002845a8c  88ee1839  strb     w8, [x20, #0x63b]
0000000002845a90  a80240f9  ldr      x8, [x21]
0000000002845a94  085d40f9  ldr      x8, [x8, #0xb8]
0000000002845a98  003540f9  ldr      x0, [x8, #0x68]
0000000002845a9c  c00000b4  cbz      x0, #0x2845ab4
0000000002845aa0  e10313aa  mov      x1, x19
0000000002845aa4  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002845aa8  e2031faa  mov      x2, xzr
0000000002845aac  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002845ab0  eb6f9e14  b        #0x4fe1a5c ; XLua.DelegateBridge.__Gen_Delegate_Imp2921
0000000002845ab4  48ed0490  adrp     x8, #0xc5ed000
0000000002845ab8  087144f9  ldr      x8, [x8, #0x8e0]
0000000002845abc  60e20491  add      x0, x19, #0x138
0000000002845ac0  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002845ac4  010140f9  ldr      x1, [x8]
0000000002845ac8  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002845acc  1dc24a15  b        #0x7af6340
