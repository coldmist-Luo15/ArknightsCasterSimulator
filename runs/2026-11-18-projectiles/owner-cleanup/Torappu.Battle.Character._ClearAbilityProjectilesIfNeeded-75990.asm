; candidate: Torappu.Battle.Character._ClearAbilityProjectilesIfNeeded
; image=Assembly-CSharp.dll metadata_id=75990 token=0x60128d7
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000029be640  f80f1cf8  str      x24, [sp, #-0x40]!
00000000029be644  f75b01a9  stp      x23, x22, [sp, #0x10]
00000000029be648  f55302a9  stp      x21, x20, [sp, #0x20]
00000000029be64c  f37b03a9  stp      x19, x30, [sp, #0x30]
00000000029be650  952605b0  adrp     x21, #0xce8f000
00000000029be654  34ec04d0  adrp     x20, #0xc744000
00000000029be658  a8ae5139  ldrb     w8, [x21, #0x46b]
00000000029be65c  94de46f9  ldr      x20, [x20, #0xdb8]
00000000029be660  f30300aa  mov      x19, x0
00000000029be664  88010037  tbnz     w8, #0, #0x29be694
00000000029be668  20ec04d0  adrp     x0, #0xc744000
00000000029be66c  00dc46f9  ldr      x0, [x0, #0xdb8]
00000000029be670  bcfee697  bl       #0x237e160
00000000029be674  80e804f0  adrp     x0, #0xc6d1000
00000000029be678  00f447f9  ldr      x0, [x0, #0xfe8]
00000000029be67c  b9fee697  bl       #0x237e160
00000000029be680  20e10490  adrp     x0, #0xc5e2000
00000000029be684  00fc40f9  ldr      x0, [x0, #0x1f8]
00000000029be688  b6fee697  bl       #0x237e160
00000000029be68c  28008052  mov      w8, #1
00000000029be690  a8ae1139  strb     w8, [x21, #0x46b]
00000000029be694  800240f9  ldr      x0, [x20]
00000000029be698  08e040b9  ldr      w8, [x0, #0xe0]
00000000029be69c  68000035  cbnz     w8, #0x29be6a8
00000000029be6a0  f0fee697  bl       #0x237e260
00000000029be6a4  800240f9  ldr      x0, [x20]
00000000029be6a8  085c40f9  ldr      x8, [x0, #0xb8]
00000000029be6ac  00a542f9  ldr      x0, [x8, #0x548]
00000000029be6b0  000100b4  cbz      x0, #0x29be6d0
00000000029be6b4  e10313aa  mov      x1, x19
00000000029be6b8  f37b43a9  ldp      x19, x30, [sp, #0x30]
00000000029be6bc  f55342a9  ldp      x21, x20, [sp, #0x20]
00000000029be6c0  f75b41a9  ldp      x23, x22, [sp, #0x10]
00000000029be6c4  e2031faa  mov      x2, xzr
00000000029be6c8  f80744f8  ldr      x24, [sp], #0x40
00000000029be6cc  e8679214  b        #0x4e5866c ; XLua.DelegateBridge.__Gen_Delegate_Imp27
00000000029be6d0  68a24d39  ldrb     w8, [x19, #0x368]
00000000029be6d4  48040034  cbz      w8, #0x29be75c
00000000029be6d8  607240f9  ldr      x0, [x19, #0xe0]
00000000029be6dc  e00300b4  cbz      x0, #0x29be758
00000000029be6e0  36e10490  adrp     x22, #0xc5e2000
00000000029be6e4  97e804f0  adrp     x23, #0xc6d1000
00000000029be6e8  d8e504b0  adrp     x24, #0xc677000
00000000029be6ec  d6fe40f9  ldr      x22, [x22, #0x1f8]
00000000029be6f0  f7f647f9  ldr      x23, [x23, #0xfe8]
00000000029be6f4  186b43f9  ldr      x24, [x24, #0x6d0]
00000000029be6f8  f4031f2a  mov      w20, wzr
00000000029be6fc  c10240f9  ldr      x1, [x22]
00000000029be700  cc410f95  bl       #0x6d8ee30
00000000029be704  9f02006b  cmp      w20, w0
00000000029be708  aa020054  b.ge     #0x29be75c
00000000029be70c  607240f9  ldr      x0, [x19, #0xe0]
00000000029be710  400200b4  cbz      x0, #0x29be758
00000000029be714  e20240f9  ldr      x2, [x23]
00000000029be718  e103142a  mov      w1, w20
00000000029be71c  e8410f95  bl       #0x6d8eebc
00000000029be720  c00100b4  cbz      x0, #0x29be758
00000000029be724  08034039  ldrb     w8, [x24]
00000000029be728  f50300aa  mov      x21, x0
00000000029be72c  68000034  cbz      w8, #0x29be738
00000000029be730  a00240f9  ldr      x0, [x21]
00000000029be734  2b2de897  bl       #0x23c9be0
00000000029be738  a80240f9  ldr      x8, [x21]
00000000029be73c  e00315aa  mov      x0, x21
00000000029be740  09b942f9  ldr      x9, [x8, #0x570]
00000000029be744  01bd42f9  ldr      x1, [x8, #0x578]
00000000029be748  20013fd6  blr      x9
00000000029be74c  607240f9  ldr      x0, [x19, #0xe0]
00000000029be750  94060011  add      w20, w20, #1
00000000029be754  40fdffb5  cbnz     x0, #0x29be6fc
00000000029be758  cbfee697  bl       #0x237e284
00000000029be75c  f37b43a9  ldp      x19, x30, [sp, #0x30]
00000000029be760  f55342a9  ldp      x21, x20, [sp, #0x20]
00000000029be764  f75b41a9  ldp      x23, x22, [sp, #0x10]
00000000029be768  f80744f8  ldr      x24, [sp], #0x40
00000000029be76c  c0035fd6  ret      
