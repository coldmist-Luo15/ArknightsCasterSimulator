; candidate: Torappu.Battle.Abilities.EasyToStartAbility.get_waitForAttackEvent
; image=Assembly-CSharp.dll metadata_id=91848 token=0x60166c9
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002ea8220  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002ea8224  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002ea8228  54ff04d0  adrp     x20, #0xce92000
0000000002ea822c  15c004d0  adrp     x21, #0xc6aa000
0000000002ea8230  88565539  ldrb     w8, [x20, #0x555]
0000000002ea8234  b52647f9  ldr      x21, [x21, #0xe48]
0000000002ea8238  f30300aa  mov      x19, x0
0000000002ea823c  c8000037  tbnz     w8, #0, #0x2ea8254
0000000002ea8240  00c004d0  adrp     x0, #0xc6aa000
0000000002ea8244  002447f9  ldr      x0, [x0, #0xe48]
0000000002ea8248  c657d397  bl       #0x237e160
0000000002ea824c  28008052  mov      w8, #1
0000000002ea8250  88561539  strb     w8, [x20, #0x555]
0000000002ea8254  a80240f9  ldr      x8, [x21]
0000000002ea8258  085d40f9  ldr      x8, [x8, #0xb8]
0000000002ea825c  000140f9  ldr      x0, [x8]
0000000002ea8260  c00000b4  cbz      x0, #0x2ea8278
0000000002ea8264  e10313aa  mov      x1, x19
0000000002ea8268  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002ea826c  e2031faa  mov      x2, xzr
0000000002ea8270  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002ea8274  68be7e14  b        #0x4e57c14 ; XLua.DelegateBridge.__Gen_Delegate_Imp21
0000000002ea8278  605e4439  ldrb     w0, [x19, #0x117]
0000000002ea827c  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002ea8280  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002ea8284  c0035fd6  ret      
