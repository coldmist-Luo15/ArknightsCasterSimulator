; candidate: .TokenCard.get_isMaxDeployed
; image=Assembly-CSharp.dll metadata_id=66082 token=0x6010223
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002658a24  ff4301d1  sub      sp, sp, #0x50
0000000002658a28  f55303a9  stp      x21, x20, [sp, #0x30]
0000000002658a2c  f37b04a9  stp      x19, x30, [sp, #0x40]
0000000002658a30  b44105b0  adrp     x20, #0xce8d000
0000000002658a34  f5fb04b0  adrp     x21, #0xc5d5000
0000000002658a38  88665539  ldrb     w8, [x20, #0x559]
0000000002658a3c  b54e43f9  ldr      x21, [x21, #0x698]
0000000002658a40  f30300aa  mov      x19, x0
0000000002658a44  28010037  tbnz     w8, #0, #0x2658a68
0000000002658a48  c0040590  adrp     x0, #0xc6f0000
0000000002658a4c  000443f9  ldr      x0, [x0, #0x608]
0000000002658a50  c495f497  bl       #0x237e160
0000000002658a54  e0fb04b0  adrp     x0, #0xc5d5000
0000000002658a58  004c43f9  ldr      x0, [x0, #0x698]
0000000002658a5c  c195f497  bl       #0x237e160
0000000002658a60  28008052  mov      w8, #1
0000000002658a64  88661539  strb     w8, [x20, #0x559]
0000000002658a68  a80240f9  ldr      x8, [x21]
0000000002658a6c  085d40f9  ldr      x8, [x8, #0xb8]
0000000002658a70  002d40f9  ldr      x0, [x8, #0x58]
0000000002658a74  e00000b4  cbz      x0, #0x2658a90
0000000002658a78  e10313aa  mov      x1, x19
0000000002658a7c  f37b44a9  ldp      x19, x30, [sp, #0x40]
0000000002658a80  f55343a9  ldp      x21, x20, [sp, #0x30]
0000000002658a84  e2031faa  mov      x2, xzr
0000000002658a88  ff430191  add      sp, sp, #0x50
0000000002658a8c  62fc9f14  b        #0x4e57c14 ; XLua.DelegateBridge.__Gen_Delegate_Imp21
0000000002658a90  68a64239  ldrb     w8, [x19, #0xa9]
0000000002658a94  68000034  cbz      w8, #0x2658aa0
0000000002658a98  e0031f2a  mov      w0, wzr
0000000002658a9c  14000014  b        #0x2658aec
0000000002658aa0  d5040590  adrp     x21, #0xc6f0000
0000000002658aa4  74d241b9  ldr      w20, [x19, #0x1d0]
0000000002658aa8  b50643f9  ldr      x21, [x21, #0x608]
0000000002658aac  e8630091  add      x8, sp, #0x18
0000000002658ab0  e00313aa  mov      x0, x19
0000000002658ab4  12000094  bl       #0x2658afc ; .TokenCard.get_maxDeployCnt
0000000002658ab8  a00240f9  ldr      x0, [x21]
0000000002658abc  08e040b9  ldr      w8, [x0, #0xe0]
0000000002658ac0  48000035  cbnz     w8, #0x2658ac8
0000000002658ac4  e795f497  bl       #0x237e260
0000000002658ac8  e083c13c  ldur     q0, [sp, #0x18]
0000000002658acc  e82b40b9  ldr      w8, [sp, #0x28]
0000000002658ad0  e0030091  mov      x0, sp
0000000002658ad4  e1031faa  mov      x1, xzr
0000000002658ad8  e003803d  str      q0, [sp]
0000000002658adc  e81300b9  str      w8, [sp, #0x10]
0000000002658ae0  099eb795  bl       #0x9440304
0000000002658ae4  9f02006b  cmp      w20, w0
0000000002658ae8  e0b79f1a  cset     w0, ge
0000000002658aec  f37b44a9  ldp      x19, x30, [sp, #0x40]
0000000002658af0  f55343a9  ldp      x21, x20, [sp, #0x30]
0000000002658af4  ff430191  add      sp, sp, #0x50
0000000002658af8  c0035fd6  ret      
