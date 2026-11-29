; candidate: Torappu.Battle.BattleController._UpdatePlayerOrReplayInput
; image=Assembly-CSharp.dll metadata_id=64812 token=0x600fd2d
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000025b4a24  f553bea9  stp      x21, x20, [sp, #-0x20]!
00000000025b4a28  f37b01a9  stp      x19, x30, [sp, #0x10]
00000000025b4a2c  d5460590  adrp     x21, #0xce8c000
00000000025b4a30  940b05d0  adrp     x20, #0xc726000
00000000025b4a34  a8ca7e39  ldrb     w8, [x21, #0xfb2]
00000000025b4a38  943a42f9  ldr      x20, [x20, #0x470]
00000000025b4a3c  f30300aa  mov      x19, x0
00000000025b4a40  c8000037  tbnz     w8, #0, #0x25b4a58
00000000025b4a44  800b05d0  adrp     x0, #0xc726000
00000000025b4a48  003842f9  ldr      x0, [x0, #0x470]
00000000025b4a4c  c525f797  bl       #0x237e160
00000000025b4a50  28008052  mov      w8, #1
00000000025b4a54  a8ca3e39  strb     w8, [x21, #0xfb2]
00000000025b4a58  800240f9  ldr      x0, [x20]
00000000025b4a5c  08e040b9  ldr      w8, [x0, #0xe0]
00000000025b4a60  68000035  cbnz     w8, #0x25b4a6c
00000000025b4a64  ff25f797  bl       #0x237e260
00000000025b4a68  800240f9  ldr      x0, [x20]
00000000025b4a6c  085c40f9  ldr      x8, [x0, #0xb8]
00000000025b4a70  00f145f9  ldr      x0, [x8, #0xbe0]
00000000025b4a74  c00000b4  cbz      x0, #0x25b4a8c
00000000025b4a78  e10313aa  mov      x1, x19
00000000025b4a7c  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000025b4a80  e2031faa  mov      x2, xzr
00000000025b4a84  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000025b4a88  f98ea214  b        #0x4e5866c ; XLua.DelegateBridge.__Gen_Delegate_Imp27
00000000025b4a8c  e00313aa  mov      x0, x19
00000000025b4a90  1888ff97  bl       #0x2596af0 ; Torappu.Battle.BattleController.get_isAutoReplayOn
00000000025b4a94  c0010036  tbz      w0, #0, #0x25b4acc
00000000025b4a98  800240f9  ldr      x0, [x20]
00000000025b4a9c  737240f9  ldr      x19, [x19, #0xe0]
00000000025b4aa0  08e040b9  ldr      w8, [x0, #0xe0]
00000000025b4aa4  48000035  cbnz     w8, #0x25b4aac
00000000025b4aa8  ee25f797  bl       #0x237e260
00000000025b4aac  bb7dff97  bl       #0x2594198 ; Torappu.Battle.BattleController.get_fixedPlayTime
00000000025b4ab0  b30100b4  cbz      x19, #0x25b4ae4
00000000025b4ab4  e10300aa  mov      x1, x0
00000000025b4ab8  e00313aa  mov      x0, x19
00000000025b4abc  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000025b4ac0  e2031faa  mov      x2, xzr
00000000025b4ac4  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000025b4ac8  8c5c0014  b        #0x25cbcf8 ; .ReplayController.Tick
00000000025b4acc  608a40f9  ldr      x0, [x19, #0x110]
00000000025b4ad0  a00000b4  cbz      x0, #0x25b4ae4
00000000025b4ad4  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000025b4ad8  e1031faa  mov      x1, xzr
00000000025b4adc  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000025b4ae0  e5600014  b        #0x25cce74 ; .PlayerOperationQueue.Drain
00000000025b4ae4  e825f797  bl       #0x237e284
