; candidate: .Card.get_readyToSpawnWithoutCheckCost
; image=Assembly-CSharp.dll metadata_id=65850 token=0x601013b
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
000000000264ac24  f60f1df8  str      x22, [sp, #-0x30]!
000000000264ac28  f55301a9  stp      x21, x20, [sp, #0x10]
000000000264ac2c  f37b02a9  stp      x19, x30, [sp, #0x20]
000000000264ac30  144205f0  adrp     x20, #0xce8d000
000000000264ac34  f50005f0  adrp     x21, #0xc669000
000000000264ac38  887a5239  ldrb     w8, [x20, #0x49e]
000000000264ac3c  b54243f9  ldr      x21, [x21, #0x680]
000000000264ac40  f30300aa  mov      x19, x0
000000000264ac44  28010037  tbnz     w8, #0, #0x264ac68
000000000264ac48  e00005f0  adrp     x0, #0xc669000
000000000264ac4c  004043f9  ldr      x0, [x0, #0x680]
000000000264ac50  44cdf497  bl       #0x237e160
000000000264ac54  000305d0  adrp     x0, #0xc6ac000
000000000264ac58  00a843f9  ldr      x0, [x0, #0x750]
000000000264ac5c  41cdf497  bl       #0x237e160
000000000264ac60  28008052  mov      w8, #1
000000000264ac64  887a1239  strb     w8, [x20, #0x49e]
000000000264ac68  a80240f9  ldr      x8, [x21]
000000000264ac6c  085d40f9  ldr      x8, [x8, #0xb8]
000000000264ac70  009940f9  ldr      x0, [x8, #0x130]
000000000264ac74  e00000b4  cbz      x0, #0x264ac90
000000000264ac78  e10313aa  mov      x1, x19
000000000264ac7c  f37b42a9  ldp      x19, x30, [sp, #0x20]
000000000264ac80  f55341a9  ldp      x21, x20, [sp, #0x10]
000000000264ac84  e2031faa  mov      x2, xzr
000000000264ac88  f60743f8  ldr      x22, [sp], #0x30
000000000264ac8c  e233a014  b        #0x4e57c14 ; XLua.DelegateBridge.__Gen_Delegate_Imp21
000000000264ac90  e00313aa  mov      x0, x19
000000000264ac94  b0feff97  bl       #0x264a754 ; .Card.get_isAvailable
000000000264ac98  80030036  tbz      w0, #0, #0x264ad08
000000000264ac9c  080305d0  adrp     x8, #0xc6ac000
000000000264aca0  08a943f9  ldr      x8, [x8, #0x750]
000000000264aca4  000140f9  ldr      x0, [x8]
000000000264aca8  d9276395  bl       #0x7f14c0c
000000000264acac  200d00b4  cbz      x0, #0x264ae50
000000000264acb0  e1031faa  mov      x1, xzr
000000000264acb4  4119fd97  bl       #0x25911b8 ; Torappu.Battle.BattleController.get_gameMode
000000000264acb8  c00c00b4  cbz      x0, #0x264ae50
000000000264acbc  150040f9  ldr      x21, [x0]
000000000264acc0  f40300aa  mov      x20, x0
000000000264acc4  a81e41b9  ldr      w8, [x21, #0x11c]
000000000264acc8  08952651  sub      w8, w8, #0x9a5
000000000264accc  1f690071  cmp      w8, #0x1a
000000000264acd0  a8070054  b.hi     #0x264adc4
000000000264acd4  899c03f0  adrp     x9, #0x99dd000
000000000264acd8  29e52291  add      x9, x9, #0x8b9
000000000264acdc  8a000010  adr      x10, #0x264acec
000000000264ace0  2b696838  ldrb     w11, [x9, x8]
000000000264ace4  4a090b8b  add      x10, x10, x11, lsl #2
000000000264ace8  40011fd6  br       x10
000000000264acec  e00314aa  mov      x0, x20
000000000264acf0  e10313aa  mov      x1, x19
000000000264acf4  f37b42a9  ldp      x19, x30, [sp, #0x20]
000000000264acf8  f55341a9  ldp      x21, x20, [sp, #0x10]
000000000264acfc  e2031faa  mov      x2, xzr
000000000264ad00  f60743f8  ldr      x22, [sp], #0x30
000000000264ad04  e4ba1514  b        #0x2bb9894 ; .DefaultGameMode.CheckCardReadyToSpawn
000000000264ad08  f37b42a9  ldp      x19, x30, [sp, #0x20]
000000000264ad0c  f55341a9  ldp      x21, x20, [sp, #0x10]
000000000264ad10  e0031f2a  mov      w0, wzr
000000000264ad14  f60743f8  ldr      x22, [sp], #0x30
000000000264ad18  c0035fd6  ret      
000000000264ad1c  e00314aa  mov      x0, x20
000000000264ad20  e10313aa  mov      x1, x19
000000000264ad24  f37b42a9  ldp      x19, x30, [sp, #0x20]
000000000264ad28  f55341a9  ldp      x21, x20, [sp, #0x10]
000000000264ad2c  e2031faa  mov      x2, xzr
000000000264ad30  f60743f8  ldr      x22, [sp], #0x30
000000000264ad34  44a31414  b        #0x2b73a44 ; .ArkDexGameMode.CheckCardReadyToSpawn
000000000264ad38  e00314aa  mov      x0, x20
000000000264ad3c  e10313aa  mov      x1, x19
000000000264ad40  f37b42a9  ldp      x19, x30, [sp, #0x20]
000000000264ad44  f55341a9  ldp      x21, x20, [sp, #0x10]
000000000264ad48  e2031faa  mov      x2, xzr
000000000264ad4c  f60743f8  ldr      x22, [sp], #0x30
000000000264ad50  ba391614  b        #0x2bd9438 ; .LegionGameMode.CheckCardReadyToSpawn
000000000264ad54  e00314aa  mov      x0, x20
000000000264ad58  e10313aa  mov      x1, x19
000000000264ad5c  f37b42a9  ldp      x19, x30, [sp, #0x20]
000000000264ad60  f55341a9  ldp      x21, x20, [sp, #0x10]
000000000264ad64  e2031faa  mov      x2, xzr
000000000264ad68  f60743f8  ldr      x22, [sp], #0x30
000000000264ad6c  cc811614  b        #0x2beb49c ; .SandboxGameMode.CheckCardReadyToSpawn
000000000264ad70  e00314aa  mov      x0, x20
000000000264ad74  e10313aa  mov      x1, x19
000000000264ad78  f37b42a9  ldp      x19, x30, [sp, #0x20]
000000000264ad7c  f55341a9  ldp      x21, x20, [sp, #0x10]
000000000264ad80  e2031faa  mov      x2, xzr
000000000264ad84  f60743f8  ldr      x22, [sp], #0x30
000000000264ad88  17ff1414  b        #0x2b8a9e4 ; .CooperateGameMode.CheckCardReadyToSpawn
000000000264ad8c  e00314aa  mov      x0, x20
000000000264ad90  e10313aa  mov      x1, x19
000000000264ad94  f37b42a9  ldp      x19, x30, [sp, #0x20]
000000000264ad98  f55341a9  ldp      x21, x20, [sp, #0x10]
000000000264ad9c  e2031faa  mov      x2, xzr
000000000264ada0  f60743f8  ldr      x22, [sp], #0x30
000000000264ada4  5eba1514  b        #0x2bb971c ; .GameCityGameMode.CheckCardReadyToSpawn
000000000264ada8  e00314aa  mov      x0, x20
000000000264adac  e10313aa  mov      x1, x19
000000000264adb0  f37b42a9  ldp      x19, x30, [sp, #0x20]
000000000264adb4  f55341a9  ldp      x21, x20, [sp, #0x10]
000000000264adb8  e2031faa  mov      x2, xzr
000000000264adbc  f60743f8  ldr      x22, [sp], #0x30
000000000264adc0  4f961614  b        #0x2bf06fc ; .SandboxV3GameMode.CheckCardReadyToSpawn
000000000264adc4  88fd0490  adrp     x8, #0xc5fa000
000000000264adc8  690105b0  adrp     x9, #0xc677000
000000000264adcc  08b941f9  ldr      x8, [x8, #0x370]
000000000264add0  296943f9  ldr      x9, [x9, #0x6d0]
000000000264add4  160140f9  ldr      x22, [x8]
000000000264add8  29014039  ldrb     w9, [x9]
000000000264addc  69000034  cbz      w9, #0x264ade8
000000000264ade0  e00315aa  mov      x0, x21
000000000264ade4  7ffbf597  bl       #0x23c9be0
000000000264ade8  a85e4279  ldrh     w8, [x21, #0x12e]
000000000264adec  280100b4  cbz      x8, #0x264ae10
000000000264adf0  a95a40f9  ldr      x9, [x21, #0xb0]
000000000264adf4  29210091  add      x9, x9, #8
000000000264adf8  2a815ff8  ldur     x10, [x9, #-8]
000000000264adfc  5f0116eb  cmp      x10, x22
000000000264ae00  20010054  b.eq     #0x264ae24
000000000264ae04  080500f1  subs     x8, x8, #1
000000000264ae08  29410091  add      x9, x9, #0x10
000000000264ae0c  61ffff54  b.ne     #0x264adf8
000000000264ae10  a2088052  mov      w2, #0x45
000000000264ae14  e00314aa  mov      x0, x20
000000000264ae18  e10316aa  mov      x1, x22
000000000264ae1c  74fbf597  bl       #0x23c9bec
000000000264ae20  05000014  b        #0x264ae34
000000000264ae24  280140b9  ldr      w8, [x9]
000000000264ae28  08150111  add      w8, w8, #0x45
000000000264ae2c  a8d2288b  add      x8, x21, w8, sxtw #4
000000000264ae30  00010591  add      x0, x8, #0x140
000000000264ae34  030840a9  ldp      x3, x2, [x0]
000000000264ae38  e00314aa  mov      x0, x20
000000000264ae3c  e10313aa  mov      x1, x19
000000000264ae40  f37b42a9  ldp      x19, x30, [sp, #0x20]
000000000264ae44  f55341a9  ldp      x21, x20, [sp, #0x10]
000000000264ae48  f60743f8  ldr      x22, [sp], #0x30
000000000264ae4c  60001fd6  br       x3
000000000264ae50  0dcdf497  bl       #0x237e284
