; candidate: .BornState._OnLocate
; image=Assembly-CSharp.dll metadata_id=76163 token=0x6012984
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000029f7c58  f553bea9  stp      x21, x20, [sp, #-0x20]!
00000000029f7c5c  f37b01a9  stp      x19, x30, [sp, #0x10]
00000000029f7c60  d4240590  adrp     x20, #0xce8f000
00000000029f7c64  75df04f0  adrp     x21, #0xc5e6000
00000000029f7c68  885a5739  ldrb     w8, [x20, #0x5d6]
00000000029f7c6c  b5c643f9  ldr      x21, [x21, #0x788]
00000000029f7c70  f30300aa  mov      x19, x0
00000000029f7c74  88010037  tbnz     w8, #0, #0x29f7ca4
00000000029f7c78  60df04f0  adrp     x0, #0xc5e6000
00000000029f7c7c  00c443f9  ldr      x0, [x0, #0x788]
00000000029f7c80  3819e697  bl       #0x237e160
00000000029f7c84  80e104f0  adrp     x0, #0xc62a000
00000000029f7c88  00e846f9  ldr      x0, [x0, #0xdd0]
00000000029f7c8c  3519e697  bl       #0x237e160
00000000029f7c90  e0e104b0  adrp     x0, #0xc634000
00000000029f7c94  000446f9  ldr      x0, [x0, #0xc08]
00000000029f7c98  3219e697  bl       #0x237e160
00000000029f7c9c  28008052  mov      w8, #1
00000000029f7ca0  885a1739  strb     w8, [x20, #0x5d6]
00000000029f7ca4  a80240f9  ldr      x8, [x21]
00000000029f7ca8  085d40f9  ldr      x8, [x8, #0xb8]
00000000029f7cac  000d40f9  ldr      x0, [x8, #0x18]
00000000029f7cb0  c00000b4  cbz      x0, #0x29f7cc8
00000000029f7cb4  e10313aa  mov      x1, x19
00000000029f7cb8  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000029f7cbc  e2031faa  mov      x2, xzr
00000000029f7cc0  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000029f7cc4  6a829114  b        #0x4e5866c ; XLua.DelegateBridge.__Gen_Delegate_Imp27
00000000029f7cc8  f5e104b0  adrp     x21, #0xc634000
00000000029f7ccc  b50646f9  ldr      x21, [x21, #0xc08]
00000000029f7cd0  e00313aa  mov      x0, x19
00000000029f7cd4  a10240f9  ldr      x1, [x21]
00000000029f7cd8  322a5595  bl       #0x7f425a0
00000000029f7cdc  a00400b4  cbz      x0, #0x29f7d70
00000000029f7ce0  08e40490  adrp     x8, #0xc677000
00000000029f7ce4  086943f9  ldr      x8, [x8, #0x6d0]
00000000029f7ce8  f40300aa  mov      x20, x0
00000000029f7cec  08014039  ldrb     w8, [x8]
00000000029f7cf0  68000034  cbz      w8, #0x29f7cfc
00000000029f7cf4  800240f9  ldr      x0, [x20]
00000000029f7cf8  ba47e797  bl       #0x23c9be0
00000000029f7cfc  880240f9  ldr      x8, [x20]
00000000029f7d00  e00314aa  mov      x0, x20
00000000029f7d04  095944f9  ldr      x9, [x8, #0x8b0]
00000000029f7d08  015d44f9  ldr      x1, [x8, #0x8b8]
00000000029f7d0c  20013fd6  blr      x9
00000000029f7d10  21008052  mov      w1, #1
00000000029f7d14  e00313aa  mov      x0, x19
00000000029f7d18  68feff97  bl       #0x29f76b8 ; .BasicState.ShouldSwitchToAbnormalState
00000000029f7d1c  80000036  tbz      w0, #0, #0x29f7d2c
00000000029f7d20  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000029f7d24  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000029f7d28  c0035fd6  ret      
00000000029f7d2c  a10240f9  ldr      x1, [x21]
00000000029f7d30  e00313aa  mov      x0, x19
00000000029f7d34  1b2a5595  bl       #0x7f425a0
00000000029f7d38  c00100b4  cbz      x0, #0x29f7d70
00000000029f7d3c  e1031faa  mov      x1, xzr
00000000029f7d40  d2e3f197  bl       #0x2670c88 ; Torappu.Battle.Entity.get_isDialogTarget
00000000029f7d44  730100b4  cbz      x19, #0x29f7d70
00000000029f7d48  88e104f0  adrp     x8, #0xc62a000
00000000029f7d4c  08e946f9  ldr      x8, [x8, #0xdd0]
00000000029f7d50  1f000072  tst      w0, #1
00000000029f7d54  e00313aa  mov      x0, x19
00000000029f7d58  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000029f7d5c  020140f9  ldr      x2, [x8]
00000000029f7d60  88018052  mov      w8, #0xc
00000000029f7d64  01159f1a  csinc    w1, w8, wzr, ne
00000000029f7d68  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000029f7d6c  382a5515  b        #0x7f4264c
00000000029f7d70  4519e697  bl       #0x237e284
