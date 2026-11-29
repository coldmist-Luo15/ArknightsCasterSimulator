; candidate: Torappu.Battle.BattleController.StopBattleCoroutine
; image=Assembly-CSharp.dll metadata_id=64749 token=0x600fcee
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000025ae120  f75bbda9  stp      x23, x22, [sp, #-0x30]!
00000000025ae124  f55301a9  stp      x21, x20, [sp, #0x10]
00000000025ae128  f37b02a9  stp      x19, x30, [sp, #0x20]
00000000025ae12c  f74605d0  adrp     x23, #0xce8c000
00000000025ae130  d60b0590  adrp     x22, #0xc726000
00000000025ae134  e8ce7d39  ldrb     w8, [x23, #0xf73]
00000000025ae138  d63a42f9  ldr      x22, [x22, #0x470]
00000000025ae13c  f30302aa  mov      x19, x2
00000000025ae140  f40301aa  mov      x20, x1
00000000025ae144  f50300aa  mov      x21, x0
00000000025ae148  48020037  tbnz     w8, #0, #0x25ae190
00000000025ae14c  c00b0590  adrp     x0, #0xc726000
00000000025ae150  003842f9  ldr      x0, [x0, #0x470]
00000000025ae154  0340f797  bl       #0x237e160
00000000025ae158  200905b0  adrp     x0, #0xc6d3000
00000000025ae15c  00b841f9  ldr      x0, [x0, #0x370]
00000000025ae160  0040f797  bl       #0x237e160
00000000025ae164  000505f0  adrp     x0, #0xc651000
00000000025ae168  008c41f9  ldr      x0, [x0, #0x318]
00000000025ae16c  fd3ff797  bl       #0x237e160
00000000025ae170  e00705d0  adrp     x0, #0xc6ac000
00000000025ae174  00a843f9  ldr      x0, [x0, #0x750]
00000000025ae178  fa3ff797  bl       #0x237e160
00000000025ae17c  800205f0  adrp     x0, #0xc601000
00000000025ae180  00b844f9  ldr      x0, [x0, #0x970]
00000000025ae184  f73ff797  bl       #0x237e160
00000000025ae188  28008052  mov      w8, #1
00000000025ae18c  e8ce3d39  strb     w8, [x23, #0xf73]
00000000025ae190  c00240f9  ldr      x0, [x22]
00000000025ae194  08e040b9  ldr      w8, [x0, #0xe0]
00000000025ae198  68000035  cbnz     w8, #0x25ae1a4
00000000025ae19c  3140f797  bl       #0x237e260
00000000025ae1a0  c00240f9  ldr      x0, [x22]
00000000025ae1a4  085c40f9  ldr      x8, [x0, #0xb8]
00000000025ae1a8  08f544f9  ldr      x8, [x8, #0x9e8]
00000000025ae1ac  480100b4  cbz      x8, #0x25ae1d4
00000000025ae1b0  e10315aa  mov      x1, x21
00000000025ae1b4  e20314aa  mov      x2, x20
00000000025ae1b8  e30313aa  mov      x3, x19
00000000025ae1bc  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025ae1c0  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025ae1c4  e00308aa  mov      x0, x8
00000000025ae1c8  e4031faa  mov      x4, xzr
00000000025ae1cc  f75bc3a8  ldp      x23, x22, [sp], #0x30
00000000025ae1d0  21b0a814  b        #0x4fda254 ; XLua.DelegateBridge.__Gen_Delegate_Imp2867
00000000025ae1d4  08e040b9  ldr      w8, [x0, #0xe0]
00000000025ae1d8  48000035  cbnz     w8, #0x25ae1e0
00000000025ae1dc  2140f797  bl       #0x237e260
00000000025ae1e0  4f8bff97  bl       #0x2590f1c ; Torappu.Battle.BattleController.get_isDeterministic
00000000025ae1e4  60020036  tbz      w0, #0, #0x25ae230
00000000025ae1e8  080505f0  adrp     x8, #0xc651000
00000000025ae1ec  088d41f9  ldr      x8, [x8, #0x318]
00000000025ae1f0  000140f9  ldr      x0, [x8]
00000000025ae1f4  ac9b6595  bl       #0x7f150a4
00000000025ae1f8  e0020036  tbz      w0, #0, #0x25ae254
00000000025ae1fc  e80705d0  adrp     x8, #0xc6ac000
00000000025ae200  08a943f9  ldr      x8, [x8, #0x750]
00000000025ae204  000140f9  ldr      x0, [x8]
00000000025ae208  819a6595  bl       #0x7f14c0c
00000000025ae20c  800400b4  cbz      x0, #0x25ae29c
00000000025ae210  009840f9  ldr      x0, [x0, #0x130]
00000000025ae214  400400b4  cbz      x0, #0x25ae29c
00000000025ae218  e10313aa  mov      x1, x19
00000000025ae21c  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025ae220  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025ae224  e2031faa  mov      x2, xzr
00000000025ae228  f75bc3a8  ldp      x23, x22, [sp], #0x30
00000000025ae22c  8b390014  b        #0x25bc858 ; Torappu.Battle.CoroutineSimulator.StopCoroutine
00000000025ae230  f40200b4  cbz      x20, #0x25ae28c
00000000025ae234  550300b4  cbz      x21, #0x25ae29c
00000000025ae238  e00315aa  mov      x0, x21
00000000025ae23c  e10314aa  mov      x1, x20
00000000025ae240  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025ae244  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025ae248  e2031faa  mov      x2, xzr
00000000025ae24c  f75bc3a8  ldp      x23, x22, [sp], #0x30
00000000025ae250  30cfc715  b        #0x97a1f10
00000000025ae254  280905b0  adrp     x8, #0xc6d3000
00000000025ae258  08b941f9  ldr      x8, [x8, #0x370]
00000000025ae25c  930205f0  adrp     x19, #0xc601000
00000000025ae260  000140f9  ldr      x0, [x8]
00000000025ae264  08e040b9  ldr      w8, [x0, #0xe0]
00000000025ae268  73ba44f9  ldr      x19, [x19, #0x970]
00000000025ae26c  48000035  cbnz     w8, #0x25ae274
00000000025ae270  fc3ff797  bl       #0x237e260
00000000025ae274  600240f9  ldr      x0, [x19]
00000000025ae278  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025ae27c  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025ae280  e1031faa  mov      x1, xzr
00000000025ae284  f75bc3a8  ldp      x23, x22, [sp], #0x30
00000000025ae288  2625bd15  b        #0x94f7720 ; UnityEngine.DLog.LogError
00000000025ae28c  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025ae290  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025ae294  f75bc3a8  ldp      x23, x22, [sp], #0x30
00000000025ae298  c0035fd6  ret      
00000000025ae29c  fa3ff797  bl       #0x237e284
