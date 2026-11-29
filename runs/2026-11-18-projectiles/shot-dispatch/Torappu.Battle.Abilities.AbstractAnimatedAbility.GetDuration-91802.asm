; candidate: Torappu.Battle.Abilities.AbstractAnimatedAbility.GetDuration
; image=Assembly-CSharp.dll metadata_id=91802 token=0x601669b
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002ea7df8  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002ea7dfc  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002ea7e00  54ff04f0  adrp     x20, #0xce92000
0000000002ea7e04  35bb04b0  adrp     x21, #0xc60c000
0000000002ea7e08  88ee5439  ldrb     w8, [x20, #0x53b]
0000000002ea7e0c  b55644f9  ldr      x21, [x21, #0x8a8]
0000000002ea7e10  f30300aa  mov      x19, x0
0000000002ea7e14  c8000037  tbnz     w8, #0, #0x2ea7e2c
0000000002ea7e18  20bb04b0  adrp     x0, #0xc60c000
0000000002ea7e1c  005444f9  ldr      x0, [x0, #0x8a8]
0000000002ea7e20  d058d397  bl       #0x237e160
0000000002ea7e24  28008052  mov      w8, #1
0000000002ea7e28  88ee1439  strb     w8, [x20, #0x53b]
0000000002ea7e2c  a80240f9  ldr      x8, [x21]
0000000002ea7e30  085d40f9  ldr      x8, [x8, #0xb8]
0000000002ea7e34  008940f9  ldr      x0, [x8, #0x110]
0000000002ea7e38  c00000b4  cbz      x0, #0x2ea7e50
0000000002ea7e3c  e10313aa  mov      x1, x19
0000000002ea7e40  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002ea7e44  e2031faa  mov      x2, xzr
0000000002ea7e48  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002ea7e4c  b23a8414  b        #0x4fb6914 ; XLua.DelegateBridge.__Gen_Delegate_Imp2620
0000000002ea7e50  60da40f9  ldr      x0, [x19, #0x1b0]
0000000002ea7e54  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002ea7e58  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002ea7e5c  c0035fd6  ret      
