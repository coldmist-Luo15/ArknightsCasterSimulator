; candidate: Torappu.Battle.BattleController.FixedUpdate
; image=Assembly-CSharp.dll metadata_id=64829 token=0x600fd3e
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000025b7e28  f60f1df8  str      x22, [sp, #-0x30]!
00000000025b7e2c  f55301a9  stp      x21, x20, [sp, #0x10]
00000000025b7e30  f37b02a9  stp      x19, x30, [sp, #0x20]
00000000025b7e34  b54605b0  adrp     x21, #0xce8c000
00000000025b7e38  730b05f0  adrp     x19, #0xc726000
00000000025b7e3c  a80e7f39  ldrb     w8, [x21, #0xfc3]
00000000025b7e40  733a42f9  ldr      x19, [x19, #0x470]
00000000025b7e44  f40300aa  mov      x20, x0
00000000025b7e48  e8010037  tbnz     w8, #0, #0x25b7e84
00000000025b7e4c  20080590  adrp     x0, #0xc6bb000
00000000025b7e50  003843f9  ldr      x0, [x0, #0x670]
00000000025b7e54  c318f797  bl       #0x237e160
00000000025b7e58  400705b0  adrp     x0, #0xc6a0000
00000000025b7e5c  00a840f9  ldr      x0, [x0, #0x150]
00000000025b7e60  c018f797  bl       #0x237e160
00000000025b7e64  600b05f0  adrp     x0, #0xc726000
00000000025b7e68  003842f9  ldr      x0, [x0, #0x470]
00000000025b7e6c  bd18f797  bl       #0x237e160
00000000025b7e70  200505f0  adrp     x0, #0xc65e000
00000000025b7e74  000c42f9  ldr      x0, [x0, #0x418]
00000000025b7e78  ba18f797  bl       #0x237e160
00000000025b7e7c  28008052  mov      w8, #1
00000000025b7e80  a80e3f39  strb     w8, [x21, #0xfc3]
00000000025b7e84  600240f9  ldr      x0, [x19]
00000000025b7e88  08e040b9  ldr      w8, [x0, #0xe0]
00000000025b7e8c  68000035  cbnz     w8, #0x25b7e98
00000000025b7e90  f418f797  bl       #0x237e260
00000000025b7e94  600240f9  ldr      x0, [x19]
00000000025b7e98  085c40f9  ldr      x8, [x0, #0xb8]
00000000025b7e9c  003546f9  ldr      x0, [x8, #0xc68]
00000000025b7ea0  e00000b4  cbz      x0, #0x25b7ebc
00000000025b7ea4  e10314aa  mov      x1, x20
00000000025b7ea8  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025b7eac  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025b7eb0  e2031faa  mov      x2, xzr
00000000025b7eb4  f60743f8  ldr      x22, [sp], #0x30
00000000025b7eb8  ed81a214  b        #0x4e5866c ; XLua.DelegateBridge.__Gen_Delegate_Imp27
00000000025b7ebc  e00314aa  mov      x0, x20
00000000025b7ec0  617aff97  bl       #0x2596844 ; Torappu.Battle.BattleController.get_isPlaying
00000000025b7ec4  80010036  tbz      w0, #0, #0x25b7ef4
00000000025b7ec8  280505f0  adrp     x8, #0xc65e000
00000000025b7ecc  080d42f9  ldr      x8, [x8, #0x418]
00000000025b7ed0  000140f9  ldr      x0, [x8]
00000000025b7ed4  68796595  bl       #0x7f16474
00000000025b7ed8  801a00b4  cbz      x0, #0x25b8228
00000000025b7edc  e1031faa  mov      x1, xzr
00000000025b7ee0  339ecd94  bl       #0x591f7ac ; Torappu.Config.DynamicConfig.get_alwaysMoveNextWhenPause
00000000025b7ee4  00010037  tbnz     w0, #0, #0x25b7f04
00000000025b7ee8  e00314aa  mov      x0, x20
00000000025b7eec  db7aff97  bl       #0x2596a58 ; Torappu.Battle.BattleController.get_isPaused
00000000025b7ef0  a0000036  tbz      w0, #0, #0x25b7f04
00000000025b7ef4  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025b7ef8  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025b7efc  f60743f8  ldr      x22, [sp], #0x30
00000000025b7f00  c0035fd6  ret      
00000000025b7f04  93da40f9  ldr      x19, [x20, #0x1b0]
00000000025b7f08  730200b5  cbnz     x19, #0x25b7f54
00000000025b7f0c  28080590  adrp     x8, #0xc6bb000
00000000025b7f10  083943f9  ldr      x8, [x8, #0x670]
00000000025b7f14  000140f9  ldr      x0, [x8]
00000000025b7f18  d718f797  bl       #0x237e274
00000000025b7f1c  601800b4  cbz      x0, #0x25b8228
00000000025b7f20  480705b0  adrp     x8, #0xc6a0000
00000000025b7f24  08a940f9  ldr      x8, [x8, #0x150]
00000000025b7f28  e10314aa  mov      x1, x20
00000000025b7f2c  e3031faa  mov      x3, xzr
00000000025b7f30  f30300aa  mov      x19, x0
00000000025b7f34  020140f9  ldr      x2, [x8]
00000000025b7f38  95c20691  add      x21, x20, #0x1b0
00000000025b7f3c  41aa9b95  bl       #0x8ca2840
00000000025b7f40  e00315aa  mov      x0, x21
00000000025b7f44  e10313aa  mov      x1, x19
00000000025b7f48  93da00f9  str      x19, [x20, #0x1b0]
00000000025b7f4c  7218f797  bl       #0x237e114
00000000025b7f50  93da40f9  ldr      x19, [x20, #0x1b0]
00000000025b7f54  94ba40f9  ldr      x20, [x20, #0x170]
00000000025b7f58  941600b4  cbz      x20, #0x25b8228
00000000025b7f5c  950240f9  ldr      x21, [x20]
00000000025b7f60  a81e41b9  ldr      w8, [x21, #0x11c]
00000000025b7f64  08952651  sub      w8, w8, #0x9a5
00000000025b7f68  1f690071  cmp      w8, #0x1a
00000000025b7f6c  88110054  b.hi     #0x25b819c
00000000025b7f70  29a103d0  adrp     x9, #0x99dd000
00000000025b7f74  29e51191  add      x9, x9, #0x479
00000000025b7f78  8a000010  adr      x10, #0x25b7f88
00000000025b7f7c  2b696838  ldrb     w11, [x9, x8]
00000000025b7f80  4a090b8b  add      x10, x10, x11, lsl #2
00000000025b7f84  40011fd6  br       x10
00000000025b7f88  e00314aa  mov      x0, x20
00000000025b7f8c  e10313aa  mov      x1, x19
00000000025b7f90  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025b7f94  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025b7f98  e2031faa  mov      x2, xzr
00000000025b7f9c  f60743f8  ldr      x22, [sp], #0x30
00000000025b7fa0  9cfc1714  b        #0x2bb7210 ; .DefaultGameMode.Tick
00000000025b7fa4  e00314aa  mov      x0, x20
00000000025b7fa8  e10313aa  mov      x1, x19
00000000025b7fac  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025b7fb0  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025b7fb4  e2031faa  mov      x2, xzr
00000000025b7fb8  f60743f8  ldr      x22, [sp], #0x30
00000000025b7fbc  b8f91614  b        #0x2b7669c ; .AutoChessGameMode.Tick
00000000025b7fc0  e00314aa  mov      x0, x20
00000000025b7fc4  e10313aa  mov      x1, x19
00000000025b7fc8  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025b7fcc  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025b7fd0  e2031faa  mov      x2, xzr
00000000025b7fd4  f60743f8  ldr      x22, [sp], #0x30
00000000025b7fd8  00991714  b        #0x2b9e3d8 ; .DouququGameMode.Tick
00000000025b7fdc  e00314aa  mov      x0, x20
00000000025b7fe0  e10313aa  mov      x1, x19
00000000025b7fe4  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025b7fe8  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025b7fec  e2031faa  mov      x2, xzr
00000000025b7ff0  f60743f8  ldr      x22, [sp], #0x30
00000000025b7ff4  52bc1614  b        #0x2b6713c ; .Act20SideGameMode.Tick
00000000025b7ff8  e00314aa  mov      x0, x20
00000000025b7ffc  e10313aa  mov      x1, x19
00000000025b8000  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025b8004  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025b8008  e2031faa  mov      x2, xzr
00000000025b800c  f60743f8  ldr      x22, [sp], #0x30
00000000025b8010  f9bd1614  b        #0x2b677f4 ; .Act27SideGameMode.Tick
00000000025b8014  e00314aa  mov      x0, x20
00000000025b8018  e10313aa  mov      x1, x19
00000000025b801c  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025b8020  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025b8024  e2031faa  mov      x2, xzr
00000000025b8028  f60743f8  ldr      x22, [sp], #0x30
00000000025b802c  aac41614  b        #0x2b692d4 ; .Act6FunGameMode.Tick
00000000025b8030  e00314aa  mov      x0, x20
00000000025b8034  e10313aa  mov      x1, x19
00000000025b8038  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025b803c  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025b8040  e2031faa  mov      x2, xzr
00000000025b8044  f60743f8  ldr      x22, [sp], #0x30
00000000025b8048  c4cc1614  b        #0x2b6b358 ; .Act7FunGameMode.Tick
00000000025b804c  e00314aa  mov      x0, x20
00000000025b8050  e10313aa  mov      x1, x19
00000000025b8054  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025b8058  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025b805c  e2031faa  mov      x2, xzr
00000000025b8060  f60743f8  ldr      x22, [sp], #0x30
00000000025b8064  e9eb1614  b        #0x2b73008 ; .ArkDexGameMode.Tick
00000000025b8068  e00314aa  mov      x0, x20
00000000025b806c  e10313aa  mov      x1, x19
00000000025b8070  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025b8074  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025b8078  e2031faa  mov      x2, xzr
00000000025b807c  f60743f8  ldr      x22, [sp], #0x30
00000000025b8080  dd571714  b        #0x2b8dff4 ; .CooperateGameMode.Tick
00000000025b8084  e00314aa  mov      x0, x20
00000000025b8088  e10313aa  mov      x1, x19
00000000025b808c  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025b8090  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025b8094  e2031faa  mov      x2, xzr
00000000025b8098  f60743f8  ldr      x22, [sp], #0x30
00000000025b809c  f3a41714  b        #0x2ba1468 ; .EnemyDuelGameMode.Tick
00000000025b80a0  e00314aa  mov      x0, x20
00000000025b80a4  e10313aa  mov      x1, x19
00000000025b80a8  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025b80ac  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025b80b0  e2031faa  mov      x2, xzr
00000000025b80b4  f60743f8  ldr      x22, [sp], #0x30
00000000025b80b8  69f61714  b        #0x2bb5a5c ; .FunLiveGameMode.Tick
00000000025b80bc  e00314aa  mov      x0, x20
00000000025b80c0  e10313aa  mov      x1, x19
00000000025b80c4  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025b80c8  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025b80cc  e2031faa  mov      x2, xzr
00000000025b80d0  f60743f8  ldr      x22, [sp], #0x30
00000000025b80d4  082d1814  b        #0x2bc34f4 ; .HalfIdleGameMode.Tick
00000000025b80d8  e00314aa  mov      x0, x20
00000000025b80dc  e10313aa  mov      x1, x19
00000000025b80e0  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025b80e4  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025b80e8  e2031faa  mov      x2, xzr
00000000025b80ec  f60743f8  ldr      x22, [sp], #0x30
00000000025b80f0  63821814  b        #0x2bd8a7c ; .LegionGameMode.Tick
00000000025b80f4  e00314aa  mov      x0, x20
00000000025b80f8  e10313aa  mov      x1, x19
00000000025b80fc  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025b8100  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025b8104  e2031faa  mov      x2, xzr
00000000025b8108  f60743f8  ldr      x22, [sp], #0x30
00000000025b810c  cfa51814  b        #0x2be1848 ; .RoguelikeDuelGameMode.Tick
00000000025b8110  e00314aa  mov      x0, x20
00000000025b8114  e10313aa  mov      x1, x19
00000000025b8118  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025b811c  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025b8120  e2031faa  mov      x2, xzr
00000000025b8124  f60743f8  ldr      x22, [sp], #0x30
00000000025b8128  6dca1814  b        #0x2beaadc ; .SandboxGameMode.Tick
00000000025b812c  e00314aa  mov      x0, x20
00000000025b8130  e10313aa  mov      x1, x19
00000000025b8134  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025b8138  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025b813c  e2031faa  mov      x2, xzr
00000000025b8140  f60743f8  ldr      x22, [sp], #0x30
00000000025b8144  56061814  b        #0x2bb9a9c ; .GameCityGameMode.Tick
00000000025b8148  e00314aa  mov      x0, x20
00000000025b814c  e10313aa  mov      x1, x19
00000000025b8150  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025b8154  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025b8158  e2031faa  mov      x2, xzr
00000000025b815c  f60743f8  ldr      x22, [sp], #0x30
00000000025b8160  b9981814  b        #0x2bde444 ; .RacingGameMode.Tick
00000000025b8164  e00314aa  mov      x0, x20
00000000025b8168  e10313aa  mov      x1, x19
00000000025b816c  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025b8170  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025b8174  e2031faa  mov      x2, xzr
00000000025b8178  f60743f8  ldr      x22, [sp], #0x30
00000000025b817c  bd9f1814  b        #0x2be0070 ; .RoguelikeDeifyGameMode.Tick
00000000025b8180  e00314aa  mov      x0, x20
00000000025b8184  e10313aa  mov      x1, x19
00000000025b8188  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025b818c  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025b8190  e2031faa  mov      x2, xzr
00000000025b8194  f60743f8  ldr      x22, [sp], #0x30
00000000025b8198  b1db1814  b        #0x2bef05c ; .SandboxV3GameMode.Tick
00000000025b819c  080205d0  adrp     x8, #0xc5fa000
00000000025b81a0  e90505f0  adrp     x9, #0xc677000
00000000025b81a4  08b941f9  ldr      x8, [x8, #0x370]
00000000025b81a8  296943f9  ldr      x9, [x9, #0x6d0]
00000000025b81ac  160140f9  ldr      x22, [x8]
00000000025b81b0  29014039  ldrb     w9, [x9]
00000000025b81b4  69000034  cbz      w9, #0x25b81c0
00000000025b81b8  e00315aa  mov      x0, x21
00000000025b81bc  8946f897  bl       #0x23c9be0
00000000025b81c0  a85e4279  ldrh     w8, [x21, #0x12e]
00000000025b81c4  280100b4  cbz      x8, #0x25b81e8
00000000025b81c8  a95a40f9  ldr      x9, [x21, #0xb0]
00000000025b81cc  29210091  add      x9, x9, #8
00000000025b81d0  2a815ff8  ldur     x10, [x9, #-8]
00000000025b81d4  5f0116eb  cmp      x10, x22
00000000025b81d8  20010054  b.eq     #0x25b81fc
00000000025b81dc  080500f1  subs     x8, x8, #1
00000000025b81e0  29410091  add      x9, x9, #0x10
00000000025b81e4  61ffff54  b.ne     #0x25b81d0
00000000025b81e8  82038052  mov      w2, #0x1c
00000000025b81ec  e00314aa  mov      x0, x20
00000000025b81f0  e10316aa  mov      x1, x22
00000000025b81f4  7e46f897  bl       #0x23c9bec
00000000025b81f8  05000014  b        #0x25b820c
00000000025b81fc  280140b9  ldr      w8, [x9]
00000000025b8200  08710011  add      w8, w8, #0x1c
00000000025b8204  a8d2288b  add      x8, x21, w8, sxtw #4
00000000025b8208  00010591  add      x0, x8, #0x140
00000000025b820c  030840a9  ldp      x3, x2, [x0]
00000000025b8210  e00314aa  mov      x0, x20
00000000025b8214  e10313aa  mov      x1, x19
00000000025b8218  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025b821c  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025b8220  f60743f8  ldr      x22, [sp], #0x30
00000000025b8224  60001fd6  br       x3
00000000025b8228  1718f797  bl       #0x237e284
