; candidate: Torappu.Battle.BattleController.StopAllBattleCoroutines
; image=Assembly-CSharp.dll metadata_id=64750 token=0x600fcef
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000025ae2a0  f60f1df8  str      x22, [sp, #-0x30]!
00000000025ae2a4  f55301a9  stp      x21, x20, [sp, #0x10]
00000000025ae2a8  f37b02a9  stp      x19, x30, [sp, #0x20]
00000000025ae2ac  f64605d0  adrp     x22, #0xce8c000
00000000025ae2b0  d50b0590  adrp     x21, #0xc726000
00000000025ae2b4  c8d27d39  ldrb     w8, [x22, #0xf74]
00000000025ae2b8  b53a42f9  ldr      x21, [x21, #0x470]
00000000025ae2bc  f403012a  mov      w20, w1
00000000025ae2c0  f30300aa  mov      x19, x0
00000000025ae2c4  48020037  tbnz     w8, #0, #0x25ae30c
00000000025ae2c8  c00b0590  adrp     x0, #0xc726000
00000000025ae2cc  003842f9  ldr      x0, [x0, #0x470]
00000000025ae2d0  a43ff797  bl       #0x237e160
00000000025ae2d4  200905b0  adrp     x0, #0xc6d3000
00000000025ae2d8  00b841f9  ldr      x0, [x0, #0x370]
00000000025ae2dc  a13ff797  bl       #0x237e160
00000000025ae2e0  000505f0  adrp     x0, #0xc651000
00000000025ae2e4  008c41f9  ldr      x0, [x0, #0x318]
00000000025ae2e8  9e3ff797  bl       #0x237e160
00000000025ae2ec  e00705d0  adrp     x0, #0xc6ac000
00000000025ae2f0  00a843f9  ldr      x0, [x0, #0x750]
00000000025ae2f4  9b3ff797  bl       #0x237e160
00000000025ae2f8  400505f0  adrp     x0, #0xc659000
00000000025ae2fc  005c45f9  ldr      x0, [x0, #0xab8]
00000000025ae300  983ff797  bl       #0x237e160
00000000025ae304  28008052  mov      w8, #1
00000000025ae308  c8d23d39  strb     w8, [x22, #0xf74]
00000000025ae30c  a00240f9  ldr      x0, [x21]
00000000025ae310  08e040b9  ldr      w8, [x0, #0xe0]
00000000025ae314  68000035  cbnz     w8, #0x25ae320
00000000025ae318  d23ff797  bl       #0x237e260
00000000025ae31c  a00240f9  ldr      x0, [x21]
00000000025ae320  085c40f9  ldr      x8, [x0, #0xb8]
00000000025ae324  08f944f9  ldr      x8, [x8, #0x9f0]
00000000025ae328  280100b4  cbz      x8, #0x25ae34c
00000000025ae32c  82020012  and      w2, w20, #1
00000000025ae330  e10313aa  mov      x1, x19
00000000025ae334  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025ae338  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025ae33c  e00308aa  mov      x0, x8
00000000025ae340  e3031faa  mov      x3, xzr
00000000025ae344  f60743f8  ldr      x22, [sp], #0x30
00000000025ae348  6ba8a214  b        #0x4e584f4 ; XLua.DelegateBridge.__Gen_Delegate_Imp26
00000000025ae34c  08e040b9  ldr      w8, [x0, #0xe0]
00000000025ae350  48000035  cbnz     w8, #0x25ae358
00000000025ae354  c33ff797  bl       #0x237e260
00000000025ae358  f18aff97  bl       #0x2590f1c ; Torappu.Battle.BattleController.get_isDeterministic
00000000025ae35c  00030036  tbz      w0, #0, #0x25ae3bc
00000000025ae360  080505f0  adrp     x8, #0xc651000
00000000025ae364  088d41f9  ldr      x8, [x8, #0x318]
00000000025ae368  000140f9  ldr      x0, [x8]
00000000025ae36c  4e9b6595  bl       #0x7f150a4
00000000025ae370  40030036  tbz      w0, #0, #0x25ae3d8
00000000025ae374  f50705d0  adrp     x21, #0xc6ac000
00000000025ae378  b5aa43f9  ldr      x21, [x21, #0x750]
00000000025ae37c  a00240f9  ldr      x0, [x21]
00000000025ae380  239a6595  bl       #0x7f14c0c
00000000025ae384  000500b4  cbz      x0, #0x25ae424
00000000025ae388  089840f9  ldr      x8, [x0, #0x130]
00000000025ae38c  680200b4  cbz      x8, #0x25ae3d8
00000000025ae390  a00240f9  ldr      x0, [x21]
00000000025ae394  1e9a6595  bl       #0x7f14c0c
00000000025ae398  600400b4  cbz      x0, #0x25ae424
00000000025ae39c  009840f9  ldr      x0, [x0, #0x130]
00000000025ae3a0  200400b4  cbz      x0, #0x25ae424
00000000025ae3a4  e10313aa  mov      x1, x19
00000000025ae3a8  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025ae3ac  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025ae3b0  e2031faa  mov      x2, xzr
00000000025ae3b4  f60743f8  ldr      x22, [sp], #0x30
00000000025ae3b8  6a390014  b        #0x25bc960 ; Torappu.Battle.CoroutineSimulator.StopAllCoroutines
00000000025ae3bc  530300b4  cbz      x19, #0x25ae424
00000000025ae3c0  e00313aa  mov      x0, x19
00000000025ae3c4  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025ae3c8  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025ae3cc  e1031faa  mov      x1, xzr
00000000025ae3d0  f60743f8  ldr      x22, [sp], #0x30
00000000025ae3d4  2fcfc715  b        #0x97a2090
00000000025ae3d8  f4010036  tbz      w20, #0, #0x25ae414
00000000025ae3dc  280905b0  adrp     x8, #0xc6d3000
00000000025ae3e0  08b941f9  ldr      x8, [x8, #0x370]
00000000025ae3e4  530505f0  adrp     x19, #0xc659000
00000000025ae3e8  000140f9  ldr      x0, [x8]
00000000025ae3ec  08e040b9  ldr      w8, [x0, #0xe0]
00000000025ae3f0  735e45f9  ldr      x19, [x19, #0xab8]
00000000025ae3f4  48000035  cbnz     w8, #0x25ae3fc
00000000025ae3f8  9a3ff797  bl       #0x237e260
00000000025ae3fc  600240f9  ldr      x0, [x19]
00000000025ae400  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025ae404  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025ae408  e1031faa  mov      x1, xzr
00000000025ae40c  f60743f8  ldr      x22, [sp], #0x30
00000000025ae410  c424bd15  b        #0x94f7720 ; UnityEngine.DLog.LogError
00000000025ae414  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025ae418  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025ae41c  f60743f8  ldr      x22, [sp], #0x30
00000000025ae420  c0035fd6  ret      
00000000025ae424  983ff797  bl       #0x237e284
