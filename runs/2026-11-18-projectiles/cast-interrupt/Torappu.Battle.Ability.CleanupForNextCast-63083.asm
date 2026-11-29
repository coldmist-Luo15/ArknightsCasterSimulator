; candidate: Torappu.Battle.Ability.CleanupForNextCast
; image=Assembly-CSharp.dll metadata_id=63083 token=0x600f66c
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002551d0c  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002551d10  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002551d14  d44905f0  adrp     x20, #0xce8c000
0000000002551d18  950c0590  adrp     x21, #0xc6e1000
0000000002551d1c  88626d39  ldrb     w8, [x20, #0xb58]
0000000002551d20  b53644f9  ldr      x21, [x21, #0x868]
0000000002551d24  f30300aa  mov      x19, x0
0000000002551d28  28010037  tbnz     w8, #0, #0x2551d4c
0000000002551d2c  800c0590  adrp     x0, #0xc6e1000
0000000002551d30  003444f9  ldr      x0, [x0, #0x868]
0000000002551d34  0bb1f897  bl       #0x237e160
0000000002551d38  a00e05b0  adrp     x0, #0xc726000
0000000002551d3c  003842f9  ldr      x0, [x0, #0x470]
0000000002551d40  08b1f897  bl       #0x237e160
0000000002551d44  28008052  mov      w8, #1
0000000002551d48  88622d39  strb     w8, [x20, #0xb58]
0000000002551d4c  a80240f9  ldr      x8, [x21]
0000000002551d50  085d40f9  ldr      x8, [x8, #0xb8]
0000000002551d54  00f540f9  ldr      x0, [x8, #0x1e8]
0000000002551d58  c00000b4  cbz      x0, #0x2551d70
0000000002551d5c  e10313aa  mov      x1, x19
0000000002551d60  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002551d64  e2031faa  mov      x2, xzr
0000000002551d68  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002551d6c  401aa414  b        #0x4e5866c ; XLua.DelegateBridge.__Gen_Delegate_Imp27
0000000002551d70  a80e05b0  adrp     x8, #0xc726000
0000000002551d74  083942f9  ldr      x8, [x8, #0x470]
0000000002551d78  000140f9  ldr      x0, [x8]
0000000002551d7c  08e040b9  ldr      w8, [x0, #0xe0]
0000000002551d80  48000035  cbnz     w8, #0x2551d88
0000000002551d84  37b1f897  bl       #0x237e260
0000000002551d88  21008052  mov      w1, #1
0000000002551d8c  e00313aa  mov      x0, x19
0000000002551d90  e2031faa  mov      x2, xzr
0000000002551d94  43710194  bl       #0x25ae2a0 ; Torappu.Battle.BattleController.StopAllBattleCoroutines
0000000002551d98  7f8e06f8  str      xzr, [x19, #0x68]!
0000000002551d9c  e00313aa  mov      x0, x19
0000000002551da0  e1031faa  mov      x1, xzr
0000000002551da4  dcb0f897  bl       #0x237e114
0000000002551da8  7f821f38  sturb    wzr, [x19, #-8]
0000000002551dac  7fc21fb8  stur     wzr, [x19, #-4]
0000000002551db0  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002551db4  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002551db8  c0035fd6  ret      
