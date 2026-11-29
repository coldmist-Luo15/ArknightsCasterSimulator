; candidate: Torappu.Battle.BattleController.StartBattleCoroutine
; image=Assembly-CSharp.dll metadata_id=64748 token=0x600fced
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000025adf54  f60f1df8  str      x22, [sp, #-0x30]!
00000000025adf58  f55301a9  stp      x21, x20, [sp, #0x10]
00000000025adf5c  f37b02a9  stp      x19, x30, [sp, #0x20]
00000000025adf60  f64605f0  adrp     x22, #0xce8c000
00000000025adf64  d50b05b0  adrp     x21, #0xc726000
00000000025adf68  c8ca7d39  ldrb     w8, [x22, #0xf72]
00000000025adf6c  b53a42f9  ldr      x21, [x21, #0x470]
00000000025adf70  f30301aa  mov      x19, x1
00000000025adf74  f40300aa  mov      x20, x0
00000000025adf78  a8020037  tbnz     w8, #0, #0x25adfcc
00000000025adf7c  c00b05b0  adrp     x0, #0xc726000
00000000025adf80  003842f9  ldr      x0, [x0, #0x470]
00000000025adf84  7740f797  bl       #0x237e160
00000000025adf88  600105f0  adrp     x0, #0xc5dc000
00000000025adf8c  001447f9  ldr      x0, [x0, #0xe28]
00000000025adf90  7440f797  bl       #0x237e160
00000000025adf94  200905d0  adrp     x0, #0xc6d3000
00000000025adf98  00b841f9  ldr      x0, [x0, #0x370]
00000000025adf9c  7140f797  bl       #0x237e160
00000000025adfa0  20050590  adrp     x0, #0xc651000
00000000025adfa4  008c41f9  ldr      x0, [x0, #0x318]
00000000025adfa8  6e40f797  bl       #0x237e160
00000000025adfac  e00705f0  adrp     x0, #0xc6ac000
00000000025adfb0  00a843f9  ldr      x0, [x0, #0x750]
00000000025adfb4  6b40f797  bl       #0x237e160
00000000025adfb8  a0020590  adrp     x0, #0xc601000
00000000025adfbc  00b844f9  ldr      x0, [x0, #0x970]
00000000025adfc0  6840f797  bl       #0x237e160
00000000025adfc4  28008052  mov      w8, #1
00000000025adfc8  c8ca3d39  strb     w8, [x22, #0xf72]
00000000025adfcc  a00240f9  ldr      x0, [x21]
00000000025adfd0  08e040b9  ldr      w8, [x0, #0xe0]
00000000025adfd4  68000035  cbnz     w8, #0x25adfe0
00000000025adfd8  a240f797  bl       #0x237e260
00000000025adfdc  a00240f9  ldr      x0, [x21]
00000000025adfe0  085c40f9  ldr      x8, [x0, #0xb8]
00000000025adfe4  08f144f9  ldr      x8, [x8, #0x9e0]
00000000025adfe8  e80000b4  cbz      x8, #0x25ae004
00000000025adfec  e00308aa  mov      x0, x8
00000000025adff0  e10314aa  mov      x1, x20
00000000025adff4  e20313aa  mov      x2, x19
00000000025adff8  e3031faa  mov      x3, xzr
00000000025adffc  1db0a894  bl       #0x4fda070 ; XLua.DelegateBridge.__Gen_Delegate_Imp2866
00000000025ae000  43000014  b        #0x25ae10c
00000000025ae004  08e040b9  ldr      w8, [x0, #0xe0]
00000000025ae008  48000035  cbnz     w8, #0x25ae010
00000000025ae00c  9540f797  bl       #0x237e260
00000000025ae010  750105d0  adrp     x21, #0xc5dc000
00000000025ae014  b51647f9  ldr      x21, [x21, #0xe28]
00000000025ae018  c18bff97  bl       #0x2590f1c ; Torappu.Battle.BattleController.get_isDeterministic
00000000025ae01c  60030036  tbz      w0, #0, #0x25ae088
00000000025ae020  080505f0  adrp     x8, #0xc651000
00000000025ae024  088d41f9  ldr      x8, [x8, #0x318]
00000000025ae028  000140f9  ldr      x0, [x8]
00000000025ae02c  1e9c6595  bl       #0x7f150a4
00000000025ae030  a0040036  tbz      w0, #0, #0x25ae0c4
00000000025ae034  e80705d0  adrp     x8, #0xc6ac000
00000000025ae038  08a943f9  ldr      x8, [x8, #0x750]
00000000025ae03c  000140f9  ldr      x0, [x8]
00000000025ae040  f39a6595  bl       #0x7f14c0c
00000000025ae044  c00600b4  cbz      x0, #0x25ae11c
00000000025ae048  009840f9  ldr      x0, [x0, #0x130]
00000000025ae04c  800600b4  cbz      x0, #0x25ae11c
00000000025ae050  e10314aa  mov      x1, x20
00000000025ae054  e20313aa  mov      x2, x19
00000000025ae058  e3031faa  mov      x3, xzr
00000000025ae05c  57390094  bl       #0x25bc5b8 ; Torappu.Battle.CoroutineSimulator.StartCoroutine
00000000025ae060  a80240f9  ldr      x8, [x21]
00000000025ae064  f30300aa  mov      x19, x0
00000000025ae068  09e140b9  ldr      w9, [x8, #0xe0]
00000000025ae06c  69000035  cbnz     w9, #0x25ae078
00000000025ae070  e00308aa  mov      x0, x8
00000000025ae074  7b40f797  bl       #0x237e260
00000000025ae078  e00313aa  mov      x0, x19
00000000025ae07c  e1031faa  mov      x1, xzr
00000000025ae080  cb370094  bl       #0x25bbfac ; Torappu.Battle.CoroutineId.op_Explicit
00000000025ae084  22000014  b        #0x25ae10c
00000000025ae088  b40400b4  cbz      x20, #0x25ae11c
00000000025ae08c  e00314aa  mov      x0, x20
00000000025ae090  e10313aa  mov      x1, x19
00000000025ae094  e2031faa  mov      x2, xzr
00000000025ae098  ffcec795  bl       #0x97a1c94
00000000025ae09c  a80240f9  ldr      x8, [x21]
00000000025ae0a0  f30300aa  mov      x19, x0
00000000025ae0a4  09e140b9  ldr      w9, [x8, #0xe0]
00000000025ae0a8  69000035  cbnz     w9, #0x25ae0b4
00000000025ae0ac  e00308aa  mov      x0, x8
00000000025ae0b0  6c40f797  bl       #0x237e260
00000000025ae0b4  e00313aa  mov      x0, x19
00000000025ae0b8  e1031faa  mov      x1, xzr
00000000025ae0bc  b2370094  bl       #0x25bbf84 ; Torappu.Battle.CoroutineId.op_Explicit
00000000025ae0c0  13000014  b        #0x25ae10c
00000000025ae0c4  280905b0  adrp     x8, #0xc6d3000
00000000025ae0c8  08b941f9  ldr      x8, [x8, #0x370]
00000000025ae0cc  930205f0  adrp     x19, #0xc601000
00000000025ae0d0  000140f9  ldr      x0, [x8]
00000000025ae0d4  08e040b9  ldr      w8, [x0, #0xe0]
00000000025ae0d8  73ba44f9  ldr      x19, [x19, #0x970]
00000000025ae0dc  48000035  cbnz     w8, #0x25ae0e4
00000000025ae0e0  6040f797  bl       #0x237e260
00000000025ae0e4  600240f9  ldr      x0, [x19]
00000000025ae0e8  e1031faa  mov      x1, xzr
00000000025ae0ec  8d25bd95  bl       #0x94f7720 ; UnityEngine.DLog.LogError
00000000025ae0f0  a00240f9  ldr      x0, [x21]
00000000025ae0f4  08e040b9  ldr      w8, [x0, #0xe0]
00000000025ae0f8  68000035  cbnz     w8, #0x25ae104
00000000025ae0fc  5940f797  bl       #0x237e260
00000000025ae100  a00240f9  ldr      x0, [x21]
00000000025ae104  085c40f9  ldr      x8, [x0, #0xb8]
00000000025ae108  000540a9  ldp      x0, x1, [x8]
00000000025ae10c  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025ae110  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025ae114  f60743f8  ldr      x22, [sp], #0x30
00000000025ae118  c0035fd6  ret      
00000000025ae11c  5a40f797  bl       #0x237e284
