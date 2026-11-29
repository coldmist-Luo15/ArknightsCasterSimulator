; candidate: Torappu.Battle.Enemy.SwitchToDeadState
; image=Assembly-CSharp.dll metadata_id=76469 token=0x6012ab6
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002a0a42c  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002a0a430  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002a0a434  352405b0  adrp     x21, #0xce8f000
0000000002a0a438  94e804d0  adrp     x20, #0xc71c000
0000000002a0a43c  a8e65b39  ldrb     w8, [x21, #0x6f9]
0000000002a0a440  944646f9  ldr      x20, [x20, #0xc88]
0000000002a0a444  f30300aa  mov      x19, x0
0000000002a0a448  28010037  tbnz     w8, #0, #0x2a0a46c
0000000002a0a44c  80e804d0  adrp     x0, #0xc71c000
0000000002a0a450  004446f9  ldr      x0, [x0, #0xc88]
0000000002a0a454  43cfe597  bl       #0x237e160
0000000002a0a458  80e604b0  adrp     x0, #0xc6db000
0000000002a0a45c  00f847f9  ldr      x0, [x0, #0xff0]
0000000002a0a460  40cfe597  bl       #0x237e160
0000000002a0a464  28008052  mov      w8, #1
0000000002a0a468  a8e61b39  strb     w8, [x21, #0x6f9]
0000000002a0a46c  800240f9  ldr      x0, [x20]
0000000002a0a470  08e040b9  ldr      w8, [x0, #0xe0]
0000000002a0a474  68000035  cbnz     w8, #0x2a0a480
0000000002a0a478  7acfe597  bl       #0x237e260
0000000002a0a47c  800240f9  ldr      x0, [x20]
0000000002a0a480  085c40f9  ldr      x8, [x0, #0xb8]
0000000002a0a484  000543f9  ldr      x0, [x8, #0x608]
0000000002a0a488  c00000b4  cbz      x0, #0x2a0a4a0
0000000002a0a48c  e10313aa  mov      x1, x19
0000000002a0a490  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002a0a494  e2031faa  mov      x2, xzr
0000000002a0a498  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002a0a49c  74389114  b        #0x4e5866c ; XLua.DelegateBridge.__Gen_Delegate_Imp27
0000000002a0a4a0  e00313aa  mov      x0, x19
0000000002a0a4a4  dddbff97  bl       #0x2a01418 ; Torappu.Battle.Enemy.get_stateMachine
0000000002a0a4a8  200300b4  cbz      x0, #0x2a0a50c
0000000002a0a4ac  e1031faa  mov      x1, xzr
0000000002a0a4b0  76176b94  bl       #0x44d0288 ; Torappu.StateMachine.get_isRunning
0000000002a0a4b4  80010037  tbnz     w0, #0, #0x2a0a4e4
0000000002a0a4b8  e00313aa  mov      x0, x19
0000000002a0a4bc  d7dbff97  bl       #0x2a01418 ; Torappu.Battle.Enemy.get_stateMachine
0000000002a0a4c0  600200b4  cbz      x0, #0x2a0a50c
0000000002a0a4c4  a1008052  mov      w1, #5
0000000002a0a4c8  e2031faa  mov      x2, xzr
0000000002a0a4cc  b1176b94  bl       #0x44d0390 ; Torappu.StateMachine.Start
0000000002a0a4d0  e00313aa  mov      x0, x19
0000000002a0a4d4  d1dbff97  bl       #0x2a01418 ; Torappu.Battle.Enemy.get_stateMachine
0000000002a0a4d8  a00100b4  cbz      x0, #0x2a0a50c
0000000002a0a4dc  e1031faa  mov      x1, xzr
0000000002a0a4e0  fc186b94  bl       #0x44d08d0 ; Torappu.StateMachine.Stop
0000000002a0a4e4  e00313aa  mov      x0, x19
0000000002a0a4e8  ccdbff97  bl       #0x2a01418 ; Torappu.Battle.Enemy.get_stateMachine
0000000002a0a4ec  000100b4  cbz      x0, #0x2a0a50c
0000000002a0a4f0  88e604b0  adrp     x8, #0xc6db000
0000000002a0a4f4  08f947f9  ldr      x8, [x8, #0xff0]
0000000002a0a4f8  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002a0a4fc  a1008052  mov      w1, #5
0000000002a0a500  020140f9  ldr      x2, [x8]
0000000002a0a504  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002a0a508  976b0415  b        #0x6b25364
0000000002a0a50c  5ecfe597  bl       #0x237e284
