; candidate: Torappu.Battle.BakeMuzzleController._CheckBakedEvent
; image=Assembly-CSharp.dll metadata_id=64365 token=0x600fb6e
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000025c4d18  f75bbda9  stp      x23, x22, [sp, #-0x30]!
00000000025c4d1c  f55301a9  stp      x21, x20, [sp, #0x10]
00000000025c4d20  f37b02a9  stp      x19, x30, [sp, #0x20]
00000000025c4d24  544605b0  adrp     x20, #0xce8d000
00000000025c4d28  550205b0  adrp     x21, #0xc60d000
00000000025c4d2c  88be4039  ldrb     w8, [x20, #0x2f]
00000000025c4d30  b51e40f9  ldr      x21, [x21, #0x38]
00000000025c4d34  f30300aa  mov      x19, x0
00000000025c4d38  88010037  tbnz     w8, #0, #0x25c4d68
00000000025c4d3c  400205b0  adrp     x0, #0xc60d000
00000000025c4d40  001c40f9  ldr      x0, [x0, #0x38]
00000000025c4d44  07e5f697  bl       #0x237e160
00000000025c4d48  200705b0  adrp     x0, #0xc6a9000
00000000025c4d4c  004c40f9  ldr      x0, [x0, #0x98]
00000000025c4d50  04e5f697  bl       #0x237e160
00000000025c4d54  200b05b0  adrp     x0, #0xc729000
00000000025c4d58  001c47f9  ldr      x0, [x0, #0xe38]
00000000025c4d5c  01e5f697  bl       #0x237e160
00000000025c4d60  28008052  mov      w8, #1
00000000025c4d64  88be0039  strb     w8, [x20, #0x2f]
00000000025c4d68  a80240f9  ldr      x8, [x21]
00000000025c4d6c  085d40f9  ldr      x8, [x8, #0xb8]
00000000025c4d70  005140f9  ldr      x0, [x8, #0xa0]
00000000025c4d74  e00000b4  cbz      x0, #0x25c4d90
00000000025c4d78  e10313aa  mov      x1, x19
00000000025c4d7c  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025c4d80  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025c4d84  e2031faa  mov      x2, xzr
00000000025c4d88  f75bc3a8  ldp      x23, x22, [sp], #0x30
00000000025c4d8c  384ea214  b        #0x4e5866c ; XLua.DelegateBridge.__Gen_Delegate_Imp27
00000000025c4d90  692a40f9  ldr      x9, [x19, #0x50]
00000000025c4d94  e90700b4  cbz      x9, #0x25c4e90
00000000025c4d98  280d40f9  ldr      x8, [x9, #0x18]
00000000025c4d9c  a80700b4  cbz      x8, #0x25c4e90
00000000025c4da0  350b05b0  adrp     x21, #0xc729000
00000000025c4da4  360705b0  adrp     x22, #0xc6a9000
00000000025c4da8  b51e47f9  ldr      x21, [x21, #0xe38]
00000000025c4dac  d64e40f9  ldr      x22, [x22, #0x98]
00000000025c4db0  f4031faa  mov      x20, xzr
00000000025c4db4  37008052  mov      w23, #1
00000000025c4db8  0a1940b9  ldr      w10, [x8, #0x18]
00000000025c4dbc  9fc22aeb  cmp      x20, w10, sxtw
00000000025c4dc0  8a060054  b.ge     #0x25c4e90
00000000025c4dc4  6b3240f9  ldr      x11, [x19, #0x60]
00000000025c4dc8  2b0600b4  cbz      x11, #0x25c4e8c
00000000025c4dcc  6c1940b9  ldr      w12, [x11, #0x18]
00000000025c4dd0  9f020ceb  cmp      x20, x12
00000000025c4dd4  62060054  b.hs     #0x25c4ea0
00000000025c4dd8  6b01148b  add      x11, x11, x20
00000000025c4ddc  6b814039  ldrb     w11, [x11, #0x20]
00000000025c4de0  cb040035  cbnz     w11, #0x25c4e78
00000000025c4de4  290940f9  ldr      x9, [x9, #0x10]
00000000025c4de8  290500b4  cbz      x9, #0x25c4e8c
00000000025c4dec  2b1940b9  ldr      w11, [x9, #0x18]
00000000025c4df0  9f020beb  cmp      x20, x11
00000000025c4df4  62050054  b.hs     #0x25c4ea0
00000000025c4df8  2909148b  add      x9, x9, x20, lsl #2
00000000025c4dfc  602640bd  ldr      s0, [x19, #0x24]
00000000025c4e00  212140bd  ldr      s1, [x9, #0x20]
00000000025c4e04  0020211e  fcmp     s0, s1
00000000025c4e08  8d030054  b.le     #0x25c4e78
00000000025c4e0c  9f020aeb  cmp      x20, x10
00000000025c4e10  82040054  b.hs     #0x25c4ea0
00000000025c4e14  080d148b  add      x8, x8, x20, lsl #3
00000000025c4e18  001140f9  ldr      x0, [x8, #0x20]
00000000025c4e1c  a10240f9  ldr      x1, [x21]
00000000025c4e20  e2031faa  mov      x2, xzr
00000000025c4e24  51ea9695  bl       #0x8b7f768
00000000025c4e28  80020036  tbz      w0, #0, #0x25c4e78
00000000025c4e2c  600a40f9  ldr      x0, [x19, #0x10]
00000000025c4e30  e00200b4  cbz      x0, #0x25c4e8c
00000000025c4e34  e1031faa  mov      x1, xzr
00000000025c4e38  f8e8fe97  bl       #0x257f218 ; Torappu.Battle.UnitAnimator.get_host
00000000025c4e3c  800200b4  cbz      x0, #0x25c4e8c
00000000025c4e40  e1031faa  mov      x1, xzr
00000000025c4e44  45940294  bl       #0x2669f58 ; Torappu.Battle.Entity.get_eventPool
00000000025c4e48  200200b4  cbz      x0, #0x25c4e8c
00000000025c4e4c  c30240f9  ldr      x3, [x22]
00000000025c4e50  61028052  mov      w1, #0x13
00000000025c4e54  e2031faa  mov      x2, xzr
00000000025c4e58  fecc1095  bl       #0x69f8250
00000000025c4e5c  683240f9  ldr      x8, [x19, #0x60]
00000000025c4e60  680100b4  cbz      x8, #0x25c4e8c
00000000025c4e64  091940b9  ldr      w9, [x8, #0x18]
00000000025c4e68  9f0209eb  cmp      x20, x9
00000000025c4e6c  a2010054  b.hs     #0x25c4ea0
00000000025c4e70  0801148b  add      x8, x8, x20
00000000025c4e74  17810039  strb     w23, [x8, #0x20]
00000000025c4e78  692a40f9  ldr      x9, [x19, #0x50]
00000000025c4e7c  890000b4  cbz      x9, #0x25c4e8c
00000000025c4e80  280d40f9  ldr      x8, [x9, #0x18]
00000000025c4e84  94060091  add      x20, x20, #1
00000000025c4e88  88f9ffb5  cbnz     x8, #0x25c4db8
00000000025c4e8c  fee4f697  bl       #0x237e284
00000000025c4e90  f37b42a9  ldp      x19, x30, [sp, #0x20]
00000000025c4e94  f55341a9  ldp      x21, x20, [sp, #0x10]
00000000025c4e98  f75bc3a8  ldp      x23, x22, [sp], #0x30
00000000025c4e9c  c0035fd6  ret      
00000000025c4ea0  fbe4f697  bl       #0x237e28c
