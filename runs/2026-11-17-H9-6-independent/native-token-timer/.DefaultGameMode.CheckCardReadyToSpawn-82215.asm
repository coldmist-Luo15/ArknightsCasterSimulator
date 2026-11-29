; candidate: .DefaultGameMode.CheckCardReadyToSpawn
; image=Assembly-CSharp.dll metadata_id=82215 token=0x6014128
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002bb9894  f60f1df8  str      x22, [sp, #-0x30]!
0000000002bb9898  f55301a9  stp      x21, x20, [sp, #0x10]
0000000002bb989c  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000002bb98a0  b51605f0  adrp     x21, #0xce90000
0000000002bb98a4  36d604b0  adrp     x22, #0xc67e000
0000000002bb98a8  a83a6139  ldrb     w8, [x21, #0x84e]
0000000002bb98ac  d6fa47f9  ldr      x22, [x22, #0xff0]
0000000002bb98b0  f30301aa  mov      x19, x1
0000000002bb98b4  f40300aa  mov      x20, x0
0000000002bb98b8  28010037  tbnz     w8, #0, #0x2bb98dc
0000000002bb98bc  20d604b0  adrp     x0, #0xc67e000
0000000002bb98c0  00f847f9  ldr      x0, [x0, #0xff0]
0000000002bb98c4  2712df97  bl       #0x237e160
0000000002bb98c8  80d704f0  adrp     x0, #0xc6ac000
0000000002bb98cc  00a843f9  ldr      x0, [x0, #0x750]
0000000002bb98d0  2412df97  bl       #0x237e160
0000000002bb98d4  28008052  mov      w8, #1
0000000002bb98d8  a83a2139  strb     w8, [x21, #0x84e]
0000000002bb98dc  c80240f9  ldr      x8, [x22]
0000000002bb98e0  085d40f9  ldr      x8, [x8, #0xb8]
0000000002bb98e4  002141f9  ldr      x0, [x8, #0x240]
0000000002bb98e8  000100b4  cbz      x0, #0x2bb9908
0000000002bb98ec  e10314aa  mov      x1, x20
0000000002bb98f0  e20313aa  mov      x2, x19
0000000002bb98f4  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002bb98f8  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002bb98fc  e3031faa  mov      x3, xzr
0000000002bb9900  f60743f8  ldr      x22, [sp], #0x30
0000000002bb9904  297c8a14  b        #0x4e589a8 ; XLua.DelegateBridge.__Gen_Delegate_Imp29
0000000002bb9908  530300b4  cbz      x19, #0x2bb9970
0000000002bb990c  e00313aa  mov      x0, x19
0000000002bb9910  e1031faa  mov      x1, xzr
0000000002bb9914  6945ea97  bl       #0x264aeb8 ; .Card.get_occupiedRemainingCharacterCnt
0000000002bb9918  20020036  tbz      w0, #0, #0x2bb995c
0000000002bb991c  88d704f0  adrp     x8, #0xc6ac000
0000000002bb9920  08a943f9  ldr      x8, [x8, #0x750]
0000000002bb9924  000140f9  ldr      x0, [x8]
0000000002bb9928  b96c4d95  bl       #0x7f14c0c
0000000002bb992c  f40300aa  mov      x20, x0
0000000002bb9930  e00313aa  mov      x0, x19
0000000002bb9934  e1031faa  mov      x1, xzr
0000000002bb9938  e71fea97  bl       #0x26418d4 ; .Card.get_playerSide
0000000002bb993c  b40100b4  cbz      x20, #0x2bb9970
0000000002bb9940  e103002a  mov      w1, w0
0000000002bb9944  e00314aa  mov      x0, x20
0000000002bb9948  e2031faa  mov      x2, xzr
0000000002bb994c  2f78e797  bl       #0x2597a08 ; Torappu.Battle.BattleController.GetRemainingAvailableCharacterCnt
0000000002bb9950  1f000071  cmp      w0, #0
0000000002bb9954  e0d79f1a  cset     w0, gt
0000000002bb9958  02000014  b        #0x2bb9960
0000000002bb995c  20008052  mov      w0, #1
0000000002bb9960  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002bb9964  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002bb9968  f60743f8  ldr      x22, [sp], #0x30
0000000002bb996c  c0035fd6  ret      
0000000002bb9970  4512df97  bl       #0x237e284
