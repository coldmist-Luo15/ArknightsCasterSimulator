; candidate: Torappu.Battle.AbilityStandard.CheckFinished
; image=Assembly-CSharp.dll metadata_id=63182 token=0x600f6cf
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002559e84  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002559e88  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002559e8c  944905f0  adrp     x20, #0xce8c000
0000000002559e90  b50705f0  adrp     x21, #0xc650000
0000000002559e94  88a26e39  ldrb     w8, [x20, #0xba8]
0000000002559e98  b51246f9  ldr      x21, [x21, #0xc20]
0000000002559e9c  f30300aa  mov      x19, x0
0000000002559ea0  28010037  tbnz     w8, #0, #0x2559ec4
0000000002559ea4  a00705f0  adrp     x0, #0xc650000
0000000002559ea8  001046f9  ldr      x0, [x0, #0xc20]
0000000002559eac  ad90f897  bl       #0x237e160
0000000002559eb0  000c05b0  adrp     x0, #0xc6da000
0000000002559eb4  006446f9  ldr      x0, [x0, #0xcc8]
0000000002559eb8  aa90f897  bl       #0x237e160
0000000002559ebc  28008052  mov      w8, #1
0000000002559ec0  88a22e39  strb     w8, [x20, #0xba8]
0000000002559ec4  a80240f9  ldr      x8, [x21]
0000000002559ec8  085d40f9  ldr      x8, [x8, #0xb8]
0000000002559ecc  00d140f9  ldr      x0, [x8, #0x1a0]
0000000002559ed0  c00000b4  cbz      x0, #0x2559ee8
0000000002559ed4  e10313aa  mov      x1, x19
0000000002559ed8  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002559edc  e2031faa  mov      x2, xzr
0000000002559ee0  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002559ee4  4cf7a314  b        #0x4e57c14 ; XLua.DelegateBridge.__Gen_Delegate_Imp21
0000000002559ee8  e00313aa  mov      x0, x19
0000000002559eec  61d8ff97  bl       #0x2550070 ; Torappu.Battle.Ability.get_isCasting
0000000002559ef0  e0020036  tbz      w0, #0, #0x2559f4c
0000000002559ef4  080c05b0  adrp     x8, #0xc6da000
0000000002559ef8  086546f9  ldr      x8, [x8, #0xcc8]
0000000002559efc  600645a9  ldp      x0, x1, [x19, #0x50]
0000000002559f00  62424339  ldrb     w2, [x19, #0xd0]
0000000002559f04  030140f9  ldr      x3, [x8]
0000000002559f08  c49ef894  bl       #0x6381a18
0000000002559f0c  60000036  tbz      w0, #0, #0x2559f18
0000000002559f10  e0031f2a  mov      w0, wzr
0000000002559f14  0f000014  b        #0x2559f50
0000000002559f18  e80805d0  adrp     x8, #0xc677000
0000000002559f1c  086943f9  ldr      x8, [x8, #0x6d0]
0000000002559f20  08014039  ldrb     w8, [x8]
0000000002559f24  68000034  cbz      w8, #0x2559f30
0000000002559f28  600240f9  ldr      x0, [x19]
0000000002559f2c  2dbff997  bl       #0x23c9be0
0000000002559f30  680240f9  ldr      x8, [x19]
0000000002559f34  41008052  mov      w1, #2
0000000002559f38  e00313aa  mov      x0, x19
0000000002559f3c  e2031f2a  mov      w2, wzr
0000000002559f40  099942f9  ldr      x9, [x8, #0x530]
0000000002559f44  039d42f9  ldr      x3, [x8, #0x538]
0000000002559f48  20013fd6  blr      x9
0000000002559f4c  20008052  mov      w0, #1
0000000002559f50  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002559f54  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002559f58  c0035fd6  ret      
