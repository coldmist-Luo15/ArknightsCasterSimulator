; candidate: .AttackState.OnExit
; image=Assembly-CSharp.dll metadata_id=76668 token=0x6012b7d
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002a19984  f60f1df8  str      x22, [sp, #-0x30]!
0000000002a19988  f55301a9  stp      x21, x20, [sp, #0x10]
0000000002a1998c  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000002a19990  b52305d0  adrp     x21, #0xce8f000
0000000002a19994  16e904b0  adrp     x22, #0xc73a000
0000000002a19998  a8da5d39  ldrb     w8, [x21, #0x776]
0000000002a1999c  d65646f9  ldr      x22, [x22, #0xca8]
0000000002a199a0  f403012a  mov      w20, w1
0000000002a199a4  f30300aa  mov      x19, x0
0000000002a199a8  88010037  tbnz     w8, #0, #0x2a199d8
0000000002a199ac  00e904b0  adrp     x0, #0xc73a000
0000000002a199b0  005446f9  ldr      x0, [x0, #0xca8]
0000000002a199b4  eb91e597  bl       #0x237e160
0000000002a199b8  20e404b0  adrp     x0, #0xc69e000
0000000002a199bc  00b042f9  ldr      x0, [x0, #0x560]
0000000002a199c0  e891e597  bl       #0x237e160
0000000002a199c4  a0e104f0  adrp     x0, #0xc650000
0000000002a199c8  007c46f9  ldr      x0, [x0, #0xcf8]
0000000002a199cc  e591e597  bl       #0x237e160
0000000002a199d0  28008052  mov      w8, #1
0000000002a199d4  a8da1d39  strb     w8, [x21, #0x776]
0000000002a199d8  c80240f9  ldr      x8, [x22]
0000000002a199dc  085d40f9  ldr      x8, [x8, #0xb8]
0000000002a199e0  000940f9  ldr      x0, [x8, #0x10]
0000000002a199e4  000100b4  cbz      x0, #0x2a19a04
0000000002a199e8  e10313aa  mov      x1, x19
0000000002a199ec  e203142a  mov      w2, w20
0000000002a199f0  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002a199f4  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002a199f8  e3031faa  mov      x3, xzr
0000000002a199fc  f60743f8  ldr      x22, [sp], #0x30
0000000002a19a00  d4089114  b        #0x4e5bd50 ; XLua.DelegateBridge.__Gen_Delegate_Imp55
0000000002a19a04  b5e104f0  adrp     x21, #0xc650000
0000000002a19a08  b57e46f9  ldr      x21, [x21, #0xcf8]
0000000002a19a0c  e00313aa  mov      x0, x19
0000000002a19a10  a10240f9  ldr      x1, [x21]
0000000002a19a14  e3a25495  bl       #0x7f425a0
0000000002a19a18  800500b4  cbz      x0, #0x2a19ac8
0000000002a19a1c  34e404b0  adrp     x20, #0xc69e000
0000000002a19a20  94b242f9  ldr      x20, [x20, #0x560]
0000000002a19a24  e1031faa  mov      x1, xzr
0000000002a19a28  a297ff97  bl       #0x29ff8b0 ; Torappu.Battle.Enemy.get_attackAbilityCasted
0000000002a19a2c  880240f9  ldr      x8, [x20]
0000000002a19a30  f40300aa  mov      x20, x0
0000000002a19a34  09e140b9  ldr      w9, [x8, #0xe0]
0000000002a19a38  69000035  cbnz     w9, #0x2a19a44
0000000002a19a3c  e00308aa  mov      x0, x8
0000000002a19a40  0892e597  bl       #0x237e260
0000000002a19a44  e00314aa  mov      x0, x20
0000000002a19a48  e1031faa  mov      x1, xzr
0000000002a19a4c  e2031faa  mov      x2, xzr
0000000002a19a50  a21ab695  bl       #0x97a04d8
0000000002a19a54  80020036  tbz      w0, #0, #0x2a19aa4
0000000002a19a58  a10240f9  ldr      x1, [x21]
0000000002a19a5c  e00313aa  mov      x0, x19
0000000002a19a60  d0a25495  bl       #0x7f425a0
0000000002a19a64  200300b4  cbz      x0, #0x2a19ac8
0000000002a19a68  e1031faa  mov      x1, xzr
0000000002a19a6c  9197ff97  bl       #0x29ff8b0 ; Torappu.Battle.Enemy.get_attackAbilityCasted
0000000002a19a70  c00200b4  cbz      x0, #0x2a19ac8
0000000002a19a74  e8e204d0  adrp     x8, #0xc677000
0000000002a19a78  086943f9  ldr      x8, [x8, #0x6d0]
0000000002a19a7c  f40300aa  mov      x20, x0
0000000002a19a80  08014039  ldrb     w8, [x8]
0000000002a19a84  68000034  cbz      w8, #0x2a19a90
0000000002a19a88  800240f9  ldr      x0, [x20]
0000000002a19a8c  55c0e697  bl       #0x23c9be0
0000000002a19a90  880240f9  ldr      x8, [x20]
0000000002a19a94  e00314aa  mov      x0, x20
0000000002a19a98  09c141f9  ldr      x9, [x8, #0x380]
0000000002a19a9c  01c541f9  ldr      x1, [x8, #0x388]
0000000002a19aa0  20013fd6  blr      x9
0000000002a19aa4  a10240f9  ldr      x1, [x21]
0000000002a19aa8  e00313aa  mov      x0, x19
0000000002a19aac  bda25495  bl       #0x7f425a0
0000000002a19ab0  c00000b4  cbz      x0, #0x2a19ac8
0000000002a19ab4  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002a19ab8  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002a19abc  e1031faa  mov      x1, xzr
0000000002a19ac0  f60743f8  ldr      x22, [sp], #0x30
0000000002a19ac4  e8e30014  b        #0x2a52a64 ; Torappu.Battle.Unit.OnFinishAttack
0000000002a19ac8  ef91e597  bl       #0x237e284
