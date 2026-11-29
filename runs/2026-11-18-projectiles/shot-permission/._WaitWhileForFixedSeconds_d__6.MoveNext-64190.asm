; candidate: .<WaitWhileForFixedSeconds>d__6.MoveNext
; image=Assembly-CSharp.dll metadata_id=64190 token=0x600fabf
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000025bbadc  e80f1dfc  str      d8, [sp, #-0x30]!
00000000025bbae0  f60700f9  str      x22, [sp, #8]
00000000025bbae4  f55301a9  stp      x21, x20, [sp, #0x10]
00000000025bbae8  f37b02a9  stp      x19, x30, [sp, #0x20]
00000000025bbaec  944605b0  adrp     x20, #0xce8c000
00000000025bbaf0  887e7f39  ldrb     w8, [x20, #0xfdf]
00000000025bbaf4  f30300aa  mov      x19, x0
00000000025bbaf8  e8010037  tbnz     w8, #0, #0x25bbb34
00000000025bbafc  400b05f0  adrp     x0, #0xc726000
00000000025bbb00  003842f9  ldr      x0, [x0, #0x470]
00000000025bbb04  9709f797  bl       #0x237e160
00000000025bbb08  e00405b0  adrp     x0, #0xc658000
00000000025bbb0c  00f443f9  ldr      x0, [x0, #0x7e8]
00000000025bbb10  9409f797  bl       #0x237e160
00000000025bbb14  000405b0  adrp     x0, #0xc63c000
00000000025bbb18  008040f9  ldr      x0, [x0, #0x100]
00000000025bbb1c  9109f797  bl       #0x237e160
00000000025bbb20  80040590  adrp     x0, #0xc64b000
00000000025bbb24  003c47f9  ldr      x0, [x0, #0xe78]
00000000025bbb28  8e09f797  bl       #0x237e160
00000000025bbb2c  28008052  mov      w8, #1
00000000025bbb30  887e3f39  strb     w8, [x20, #0xfdf]
00000000025bbb34  681240b9  ldr      w8, [x19, #0x10]
00000000025bbb38  1f050071  cmp      w8, #1
00000000025bbb3c  00070054  b.eq     #0x25bbc1c
00000000025bbb40  a8080035  cbnz     w8, #0x25bbc54
00000000025bbb44  480b05f0  adrp     x8, #0xc726000
00000000025bbb48  083942f9  ldr      x8, [x8, #0x470]
00000000025bbb4c  09008012  mov      w9, #-1
00000000025bbb50  691200b9  str      w9, [x19, #0x10]
00000000025bbb54  f60405b0  adrp     x22, #0xc658000
00000000025bbb58  000140f9  ldr      x0, [x8]
00000000025bbb5c  741240f9  ldr      x20, [x19, #0x20]
00000000025bbb60  08e040b9  ldr      w8, [x0, #0xe0]
00000000025bbb64  d6f643f9  ldr      x22, [x22, #0x7e8]
00000000025bbb68  48000035  cbnz     w8, #0x25bbb70
00000000025bbb6c  bd09f797  bl       #0x237e260
00000000025bbb70  150405b0  adrp     x21, #0xc63c000
00000000025bbb74  b58240f9  ldr      x21, [x21, #0x100]
00000000025bbb78  e0031faa  mov      x0, xzr
00000000025bbb7c  3a7aff97  bl       #0x259a464 ; Torappu.Battle.BattleController.get_deltaPlayTime
00000000025bbb80  c00240f9  ldr      x0, [x22]
00000000025bbb84  081ca04e  mov      v8.16b, v0.16b
00000000025bbb88  08e040b9  ldr      w8, [x0, #0xe0]
00000000025bbb8c  48000035  cbnz     w8, #0x25bbb94
00000000025bbb90  b409f797  bl       #0x237e260
00000000025bbb94  001da84e  mov      v0.16b, v8.16b
00000000025bbb98  e0031faa  mov      x0, xzr
00000000025bbb9c  1351bd95  bl       #0x950ffe8 ; Torappu.FP.op_Implicit
00000000025bbba0  e10300aa  mov      x1, x0
00000000025bbba4  e00314aa  mov      x0, x20
00000000025bbba8  e2031faa  mov      x2, xzr
00000000025bbbac  dd51bd95  bl       #0x9510320 ; Torappu.FP.op_Division
00000000025bbbb0  a80240f9  ldr      x8, [x21]
00000000025bbbb4  f40300aa  mov      x20, x0
00000000025bbbb8  09e140b9  ldr      w9, [x8, #0xe0]
00000000025bbbbc  69000035  cbnz     w9, #0x25bbbc8
00000000025bbbc0  e00308aa  mov      x0, x8
00000000025bbbc4  a709f797  bl       #0x237e260
00000000025bbbc8  e00314aa  mov      x0, x20
00000000025bbbcc  e1031faa  mov      x1, xzr
00000000025bbbd0  dc44bd95  bl       #0x950cf40 ; Torappu.MathUtil.RoundToInt
00000000025bbbd4  1f040071  cmp      w0, #1
00000000025bbbd8  08c49f1a  csinc    w8, w0, wzr, gt
00000000025bbbdc  687e0629  stp      w8, wzr, [x19, #0x30]
00000000025bbbe0  94040590  adrp     x20, #0xc64b000
00000000025bbbe4  943e47f9  ldr      x20, [x20, #0xe78]
00000000025bbbe8  800240f9  ldr      x0, [x20]
00000000025bbbec  08e040b9  ldr      w8, [x0, #0xe0]
00000000025bbbf0  68000035  cbnz     w8, #0x25bbbfc
00000000025bbbf4  9b09f797  bl       #0x237e260
00000000025bbbf8  800240f9  ldr      x0, [x20]
00000000025bbbfc  085c40f9  ldr      x8, [x0, #0xb8]
00000000025bbc00  010140f9  ldr      x1, [x8]
00000000025bbc04  618e01f8  str      x1, [x19, #0x18]!
00000000025bbc08  e00313aa  mov      x0, x19
00000000025bbc0c  4209f797  bl       #0x237e114
00000000025bbc10  20008052  mov      w0, #1
00000000025bbc14  60821fb8  stur     w0, [x19, #-8]
00000000025bbc18  10000014  b        #0x25bbc58
00000000025bbc1c  681640f9  ldr      x8, [x19, #0x28]
00000000025bbc20  09008012  mov      w9, #-1
00000000025bbc24  691200b9  str      w9, [x19, #0x10]
00000000025bbc28  280200b4  cbz      x8, #0x25bbc6c
00000000025bbc2c  090d40f9  ldr      x9, [x8, #0x18]
00000000025bbc30  002140f9  ldr      x0, [x8, #0x40]
00000000025bbc34  011540f9  ldr      x1, [x8, #0x28]
00000000025bbc38  20013fd6  blr      x9
00000000025bbc3c  c0000036  tbz      w0, #0, #0x25bbc54
00000000025bbc40  69224629  ldp      w9, w8, [x19, #0x30]
00000000025bbc44  08050011  add      w8, w8, #1
00000000025bbc48  1f01096b  cmp      w8, w9
00000000025bbc4c  683600b9  str      w8, [x19, #0x34]
00000000025bbc50  8bfcff54  b.lt     #0x25bbbe0
00000000025bbc54  e0031f2a  mov      w0, wzr
00000000025bbc58  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025bbc5c  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025bbc60  f60740f9  ldr      x22, [sp, #8]
00000000025bbc64  e80743fc  ldr      d8, [sp], #0x30
00000000025bbc68  c0035fd6  ret      
00000000025bbc6c  8609f797  bl       #0x237e284
