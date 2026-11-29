; candidate: .CombatState.OnExit
; image=Assembly-CSharp.dll metadata_id=76705 token=0x6012ba2
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002a1c018  f60f1df8  str      x22, [sp, #-0x30]!
0000000002a1c01c  f55301a9  stp      x21, x20, [sp, #0x10]
0000000002a1c020  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000002a1c024  952305f0  adrp     x21, #0xce8f000
0000000002a1c028  f6e304b0  adrp     x22, #0xc699000
0000000002a1c02c  a8365e39  ldrb     w8, [x21, #0x78d]
0000000002a1c030  d68644f9  ldr      x22, [x22, #0x908]
0000000002a1c034  f403012a  mov      w20, w1
0000000002a1c038  f30300aa  mov      x19, x0
0000000002a1c03c  88010037  tbnz     w8, #0, #0x2a1c06c
0000000002a1c040  e0e304b0  adrp     x0, #0xc699000
0000000002a1c044  008444f9  ldr      x0, [x0, #0x908]
0000000002a1c048  4688e597  bl       #0x237e160
0000000002a1c04c  00e404d0  adrp     x0, #0xc69e000
0000000002a1c050  00b042f9  ldr      x0, [x0, #0x560]
0000000002a1c054  4388e597  bl       #0x237e160
0000000002a1c058  a0e10490  adrp     x0, #0xc650000
0000000002a1c05c  007c46f9  ldr      x0, [x0, #0xcf8]
0000000002a1c060  4088e597  bl       #0x237e160
0000000002a1c064  28008052  mov      w8, #1
0000000002a1c068  a8361e39  strb     w8, [x21, #0x78d]
0000000002a1c06c  c80240f9  ldr      x8, [x22]
0000000002a1c070  085d40f9  ldr      x8, [x8, #0xb8]
0000000002a1c074  000940f9  ldr      x0, [x8, #0x10]
0000000002a1c078  000100b4  cbz      x0, #0x2a1c098
0000000002a1c07c  e10313aa  mov      x1, x19
0000000002a1c080  e203142a  mov      w2, w20
0000000002a1c084  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002a1c088  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002a1c08c  e3031faa  mov      x3, xzr
0000000002a1c090  f60743f8  ldr      x22, [sp], #0x30
0000000002a1c094  2fff9014  b        #0x4e5bd50 ; XLua.DelegateBridge.__Gen_Delegate_Imp55
0000000002a1c098  b5e10490  adrp     x21, #0xc650000
0000000002a1c09c  b57e46f9  ldr      x21, [x21, #0xcf8]
0000000002a1c0a0  e00313aa  mov      x0, x19
0000000002a1c0a4  a10240f9  ldr      x1, [x21]
0000000002a1c0a8  3e995495  bl       #0x7f425a0
0000000002a1c0ac  400500b4  cbz      x0, #0x2a1c154
0000000002a1c0b0  14e404d0  adrp     x20, #0xc69e000
0000000002a1c0b4  94b242f9  ldr      x20, [x20, #0x560]
0000000002a1c0b8  e1031faa  mov      x1, xzr
0000000002a1c0bc  1b8eff97  bl       #0x29ff928 ; Torappu.Battle.Enemy.get_combatAbilityCasted
0000000002a1c0c0  880240f9  ldr      x8, [x20]
0000000002a1c0c4  f40300aa  mov      x20, x0
0000000002a1c0c8  09e140b9  ldr      w9, [x8, #0xe0]
0000000002a1c0cc  69000035  cbnz     w9, #0x2a1c0d8
0000000002a1c0d0  e00308aa  mov      x0, x8
0000000002a1c0d4  6388e597  bl       #0x237e260
0000000002a1c0d8  e00314aa  mov      x0, x20
0000000002a1c0dc  e1031faa  mov      x1, xzr
0000000002a1c0e0  e2031faa  mov      x2, xzr
0000000002a1c0e4  fd10b695  bl       #0x97a04d8
0000000002a1c0e8  e0020036  tbz      w0, #0, #0x2a1c144
0000000002a1c0ec  a10240f9  ldr      x1, [x21]
0000000002a1c0f0  e00313aa  mov      x0, x19
0000000002a1c0f4  2b995495  bl       #0x7f425a0
0000000002a1c0f8  e00200b4  cbz      x0, #0x2a1c154
0000000002a1c0fc  e1031faa  mov      x1, xzr
0000000002a1c100  0a8eff97  bl       #0x29ff928 ; Torappu.Battle.Enemy.get_combatAbilityCasted
0000000002a1c104  800200b4  cbz      x0, #0x2a1c154
0000000002a1c108  c8e204f0  adrp     x8, #0xc677000
0000000002a1c10c  086943f9  ldr      x8, [x8, #0x6d0]
0000000002a1c110  f30300aa  mov      x19, x0
0000000002a1c114  08014039  ldrb     w8, [x8]
0000000002a1c118  68000034  cbz      w8, #0x2a1c124
0000000002a1c11c  600240f9  ldr      x0, [x19]
0000000002a1c120  b0b6e697  bl       #0x23c9be0
0000000002a1c124  680240f9  ldr      x8, [x19]
0000000002a1c128  e00313aa  mov      x0, x19
0000000002a1c12c  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002a1c130  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002a1c134  02c141f9  ldr      x2, [x8, #0x380]
0000000002a1c138  01c541f9  ldr      x1, [x8, #0x388]
0000000002a1c13c  f60743f8  ldr      x22, [sp], #0x30
0000000002a1c140  40001fd6  br       x2
0000000002a1c144  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002a1c148  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002a1c14c  f60743f8  ldr      x22, [sp], #0x30
0000000002a1c150  c0035fd6  ret      
0000000002a1c154  4c88e597  bl       #0x237e284
