; candidate: .Card.get_respawnValid
; image=Assembly-CSharp.dll metadata_id=65828 token=0x6010125
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002649d14  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002649d18  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002649d1c  34420590  adrp     x20, #0xce8d000
0000000002649d20  15010590  adrp     x21, #0xc669000
0000000002649d24  88265239  ldrb     w8, [x20, #0x489]
0000000002649d28  b54243f9  ldr      x21, [x21, #0x680]
0000000002649d2c  f30300aa  mov      x19, x0
0000000002649d30  c8000037  tbnz     w8, #0, #0x2649d48
0000000002649d34  00010590  adrp     x0, #0xc669000
0000000002649d38  004043f9  ldr      x0, [x0, #0x680]
0000000002649d3c  09d1f497  bl       #0x237e160
0000000002649d40  28008052  mov      w8, #1
0000000002649d44  88261239  strb     w8, [x20, #0x489]
0000000002649d48  a80240f9  ldr      x8, [x21]
0000000002649d4c  085d40f9  ldr      x8, [x8, #0xb8]
0000000002649d50  004540f9  ldr      x0, [x8, #0x88]
0000000002649d54  c00000b4  cbz      x0, #0x2649d6c
0000000002649d58  e10313aa  mov      x1, x19
0000000002649d5c  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002649d60  e2031faa  mov      x2, xzr
0000000002649d64  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002649d68  ab37a014  b        #0x4e57c14 ; XLua.DelegateBridge.__Gen_Delegate_Imp21
0000000002649d6c  e00313aa  mov      x0, x19
0000000002649d70  cafeff97  bl       #0x2649898 ; .Card.get_state
0000000002649d74  1f0c0071  cmp      w0, #3
0000000002649d78  e1000054  b.ne     #0x2649d94
0000000002649d7c  601a40f9  ldr      x0, [x19, #0x30]
0000000002649d80  200100b4  cbz      x0, #0x2649da4
0000000002649d84  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002649d88  e1031faa  mov      x1, xzr
0000000002649d8c  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002649d90  cf675b14  b        #0x3d23ccc ; Torappu.PeriodicTimer.get_isValid
0000000002649d94  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002649d98  20008052  mov      w0, #1
0000000002649d9c  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002649da0  c0035fd6  ret      
0000000002649da4  38d1f497  bl       #0x237e284
