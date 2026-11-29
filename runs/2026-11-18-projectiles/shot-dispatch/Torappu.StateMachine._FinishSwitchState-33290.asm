; candidate: Torappu.StateMachine._FinishSwitchState
; image=Assembly-CSharp.dll metadata_id=33290 token=0x600820b
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000044d0de4  f40f1ef8  str      x20, [sp, #-0x20]!
00000000044d0de8  f37b01a9  stp      x19, x30, [sp, #0x10]
00000000044d0dec  b44e0490  adrp     x20, #0xcea4000
00000000044d0df0  88125039  ldrb     w8, [x20, #0x404]
00000000044d0df4  f30300aa  mov      x19, x0
00000000044d0df8  e8010037  tbnz     w8, #0, #0x44d0e34
00000000044d0dfc  400e04b0  adrp     x0, #0xc699000
00000000044d0e00  001c46f9  ldr      x0, [x0, #0xc38]
00000000044d0e04  d7b47a97  bl       #0x237e160
00000000044d0e08  a01204f0  adrp     x0, #0xc727000
00000000044d0e0c  00d840f9  ldr      x0, [x0, #0x1b0]
00000000044d0e10  d4b47a97  bl       #0x237e160
00000000044d0e14  600804b0  adrp     x0, #0xc5dd000
00000000044d0e18  008847f9  ldr      x0, [x0, #0xf10]
00000000044d0e1c  d1b47a97  bl       #0x237e160
00000000044d0e20  400904b0  adrp     x0, #0xc5f9000
00000000044d0e24  002447f9  ldr      x0, [x0, #0xe48]
00000000044d0e28  ceb47a97  bl       #0x237e160
00000000044d0e2c  28008052  mov      w8, #1
00000000044d0e30  88121039  strb     w8, [x20, #0x404]
00000000044d0e34  601e40f9  ldr      x0, [x19, #0x38]
00000000044d0e38  7fa20039  strb     wzr, [x19, #0x28]
00000000044d0e3c  400200b4  cbz      x0, #0x44d0e84
00000000044d0e40  082040b9  ldr      w8, [x0, #0x20]
00000000044d0e44  1f050071  cmp      w8, #1
00000000044d0e48  8b010054  b.lt     #0x44d0e78
00000000044d0e4c  680804b0  adrp     x8, #0xc5dd000
00000000044d0e50  088947f9  ldr      x8, [x8, #0xf10]
00000000044d0e54  010140f9  ldr      x1, [x8]
00000000044d0e58  6782da94  bl       #0x7b717f4
00000000044d0e5c  e10300aa  mov      x1, x0
00000000044d0e60  1f1c60f2  tst      x0, #0xff00000000
00000000044d0e64  e00313aa  mov      x0, x19
00000000044d0e68  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000044d0e6c  e2079f1a  cset     w2, ne
00000000044d0e70  f40742f8  ldr      x20, [sp], #0x20
00000000044d0e74  bcfdff17  b        #0x44d0564 ; Torappu.StateMachine._SwitchStateInternal
00000000044d0e78  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000044d0e7c  f40742f8  ldr      x20, [sp], #0x20
00000000044d0e80  c0035fd6  ret      
00000000044d0e84  00b57a97  bl       #0x237e284
