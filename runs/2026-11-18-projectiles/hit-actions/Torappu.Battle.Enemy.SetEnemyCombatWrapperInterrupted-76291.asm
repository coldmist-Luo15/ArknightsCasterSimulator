; candidate: Torappu.Battle.Enemy.SetEnemyCombatWrapperInterrupted
; image=Assembly-CSharp.dll metadata_id=76291 token=0x6012a04
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000029ff4dc  f553bea9  stp      x21, x20, [sp, #-0x20]!
00000000029ff4e0  f37b01a9  stp      x19, x30, [sp, #0x10]
00000000029ff4e4  95240590  adrp     x21, #0xce8f000
00000000029ff4e8  f4e804b0  adrp     x20, #0xc71c000
00000000029ff4ec  a81e5939  ldrb     w8, [x21, #0x647]
00000000029ff4f0  944646f9  ldr      x20, [x20, #0xc88]
00000000029ff4f4  f30300aa  mov      x19, x0
00000000029ff4f8  c8000037  tbnz     w8, #0, #0x29ff510
00000000029ff4fc  e0e804b0  adrp     x0, #0xc71c000
00000000029ff500  004446f9  ldr      x0, [x0, #0xc88]
00000000029ff504  17fbe597  bl       #0x237e160
00000000029ff508  28008052  mov      w8, #1
00000000029ff50c  a81e1939  strb     w8, [x21, #0x647]
00000000029ff510  800240f9  ldr      x0, [x20]
00000000029ff514  08e040b9  ldr      w8, [x0, #0xe0]
00000000029ff518  68000035  cbnz     w8, #0x29ff524
00000000029ff51c  51fbe597  bl       #0x237e260
00000000029ff520  800240f9  ldr      x0, [x20]
00000000029ff524  085c40f9  ldr      x8, [x0, #0xb8]
00000000029ff528  003d40f9  ldr      x0, [x8, #0x78]
00000000029ff52c  c00000b4  cbz      x0, #0x29ff544
00000000029ff530  e10313aa  mov      x1, x19
00000000029ff534  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000029ff538  e2031faa  mov      x2, xzr
00000000029ff53c  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000029ff540  4b649114  b        #0x4e5866c ; XLua.DelegateBridge.__Gen_Delegate_Imp27
00000000029ff544  e00313aa  mov      x0, x19
00000000029ff548  08000094  bl       #0x29ff568 ; Torappu.Battle.Enemy.get_combatWrapper
00000000029ff54c  c00000b4  cbz      x0, #0x29ff564
00000000029ff550  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000029ff554  21008052  mov      w1, #1
00000000029ff558  e2031faa  mov      x2, xzr
00000000029ff55c  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000029ff560  6e990014  b        #0x2a25b18 ; .CombatWrapper.set_isCombatInterrupted
00000000029ff564  48fbe597  bl       #0x237e284
