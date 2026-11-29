; candidate: Torappu.Battle.BattleController.set_timeScale
; image=Assembly-CSharp.dll metadata_id=64606 token=0x600fc5f
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002598354  e80f1dfc  str      d8, [sp, #-0x30]!
0000000002598358  f55301a9  stp      x21, x20, [sp, #0x10]
000000000259835c  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000002598360  b5470590  adrp     x21, #0xce8c000
0000000002598364  740c05d0  adrp     x20, #0xc726000
0000000002598368  a8a27b39  ldrb     w8, [x21, #0xee8]
000000000259836c  943a42f9  ldr      x20, [x20, #0x470]
0000000002598370  081ca04e  mov      v8.16b, v0.16b
0000000002598374  f30300aa  mov      x19, x0
0000000002598378  c8000037  tbnz     w8, #0, #0x2598390
000000000259837c  600c05d0  adrp     x0, #0xc726000
0000000002598380  003842f9  ldr      x0, [x0, #0x470]
0000000002598384  7797f797  bl       #0x237e160
0000000002598388  28008052  mov      w8, #1
000000000259838c  a8a23b39  strb     w8, [x21, #0xee8]
0000000002598390  800240f9  ldr      x0, [x20]
0000000002598394  08e040b9  ldr      w8, [x0, #0xe0]
0000000002598398  68000035  cbnz     w8, #0x25983a4
000000000259839c  b197f797  bl       #0x237e260
00000000025983a0  800240f9  ldr      x0, [x20]
00000000025983a4  085c40f9  ldr      x8, [x0, #0xb8]
00000000025983a8  00b942f9  ldr      x0, [x8, #0x570]
00000000025983ac  000100b4  cbz      x0, #0x25983cc
00000000025983b0  e10313aa  mov      x1, x19
00000000025983b4  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025983b8  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025983bc  001da84e  mov      v0.16b, v8.16b
00000000025983c0  e2031faa  mov      x2, xzr
00000000025983c4  e80743fc  ldr      d8, [sp], #0x30
00000000025983c8  f71aa314  b        #0x4e5efa4 ; XLua.DelegateBridge.__Gen_Delegate_Imp81
00000000025983cc  e00313aa  mov      x0, x19
00000000025983d0  a2f9ff97  bl       #0x2596a58 ; Torappu.Battle.BattleController.get_isPaused
00000000025983d4  c0000036  tbz      w0, #0, #0x25983ec
00000000025983d8  688202bd  str      s8, [x19, #0x280]
00000000025983dc  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025983e0  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025983e4  e80743fc  ldr      d8, [sp], #0x30
00000000025983e8  c0035fd6  ret      
00000000025983ec  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025983f0  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025983f4  001da84e  mov      v0.16b, v8.16b
00000000025983f8  e0031faa  mov      x0, xzr
00000000025983fc  e80743fc  ldr      d8, [sp], #0x30
0000000002598400  b94cc815  b        #0x97ab6e4 ; UnityEngine.Time.set_timeScale
