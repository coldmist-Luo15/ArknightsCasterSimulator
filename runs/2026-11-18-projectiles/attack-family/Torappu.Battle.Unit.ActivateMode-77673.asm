; candidate: Torappu.Battle.Unit.ActivateMode
; image=Assembly-CSharp.dll metadata_id=77673 token=0x6012f6a
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002a4fe98  fa0f1bf8  str      x26, [sp, #-0x50]!
0000000002a4fe9c  f96301a9  stp      x25, x24, [sp, #0x10]
0000000002a4fea0  f75b02a9  stp      x23, x22, [sp, #0x20]
0000000002a4fea4  f55303a9  stp      x21, x20, [sp, #0x30]
0000000002a4fea8  f37b04a9  stp      x19, x30, [sp, #0x40]
0000000002a4feac  17220590  adrp     x23, #0xce8f000
0000000002a4feb0  58e204d0  adrp     x24, #0xc699000
0000000002a4feb4  e81a6939  ldrb     w8, [x23, #0xa46]
0000000002a4feb8  18bb40f9  ldr      x24, [x24, #0x170]
0000000002a4febc  f403032a  mov      w20, w3
0000000002a4fec0  f60302aa  mov      x22, x2
0000000002a4fec4  f30301aa  mov      x19, x1
0000000002a4fec8  f50300aa  mov      x21, x0
0000000002a4fecc  e8010037  tbnz     w8, #0, #0x2a4ff08
0000000002a4fed0  a0dc0490  adrp     x0, #0xc5e3000
0000000002a4fed4  000c44f9  ldr      x0, [x0, #0x818]
0000000002a4fed8  a2b8e497  bl       #0x237e160
0000000002a4fedc  80e004d0  adrp     x0, #0xc661000
0000000002a4fee0  00b841f9  ldr      x0, [x0, #0x370]
0000000002a4fee4  9fb8e497  bl       #0x237e160
0000000002a4fee8  60e204f0  adrp     x0, #0xc69e000
0000000002a4feec  00b042f9  ldr      x0, [x0, #0x560]
0000000002a4fef0  9cb8e497  bl       #0x237e160
0000000002a4fef4  40e204d0  adrp     x0, #0xc699000
0000000002a4fef8  00b840f9  ldr      x0, [x0, #0x170]
0000000002a4fefc  99b8e497  bl       #0x237e160
0000000002a4ff00  28008052  mov      w8, #1
0000000002a4ff04  e81a2939  strb     w8, [x23, #0xa46]
0000000002a4ff08  080340f9  ldr      x8, [x24]
0000000002a4ff0c  085d40f9  ldr      x8, [x8, #0xb8]
0000000002a4ff10  00b141f9  ldr      x0, [x8, #0x360]
0000000002a4ff14  800100b4  cbz      x0, #0x2a4ff44
0000000002a4ff18  84020012  and      w4, w20, #1
0000000002a4ff1c  e10315aa  mov      x1, x21
0000000002a4ff20  e20313aa  mov      x2, x19
0000000002a4ff24  e30316aa  mov      x3, x22
0000000002a4ff28  f37b44a9  ldp      x19, x30, [sp, #0x40]
0000000002a4ff2c  f55343a9  ldp      x21, x20, [sp, #0x30]
0000000002a4ff30  f75b42a9  ldp      x23, x22, [sp, #0x20]
0000000002a4ff34  f96341a9  ldp      x25, x24, [sp, #0x10]
0000000002a4ff38  e5031faa  mov      x5, xzr
0000000002a4ff3c  fa0745f8  ldr      x26, [sp], #0x50
0000000002a4ff40  f4229114  b        #0x4e98b10 ; XLua.DelegateBridge.__Gen_Delegate_Imp539
0000000002a4ff44  79e204f0  adrp     x25, #0xc69e000
0000000002a4ff48  39b342f9  ldr      x25, [x25, #0x560]
0000000002a4ff4c  94050036  tbz      w20, #0, #0x2a4fffc
0000000002a4ff50  57e10490  adrp     x23, #0xc677000
0000000002a4ff54  f76a43f9  ldr      x23, [x23, #0x6d0]
0000000002a4ff58  e8024039  ldrb     w8, [x23]
0000000002a4ff5c  68000034  cbz      w8, #0x2a4ff68
0000000002a4ff60  a00240f9  ldr      x0, [x21]
0000000002a4ff64  1fe7e597  bl       #0x23c9be0
0000000002a4ff68  a80240f9  ldr      x8, [x21]
0000000002a4ff6c  e00315aa  mov      x0, x21
0000000002a4ff70  09b145f9  ldr      x9, [x8, #0xb60]
0000000002a4ff74  01b545f9  ldr      x1, [x8, #0xb68]
0000000002a4ff78  20013fd6  blr      x9
0000000002a4ff7c  280340f9  ldr      x8, [x25]
0000000002a4ff80  f60300aa  mov      x22, x0
0000000002a4ff84  09e140b9  ldr      w9, [x8, #0xe0]
0000000002a4ff88  69000035  cbnz     w9, #0x2a4ff94
0000000002a4ff8c  e00308aa  mov      x0, x8
0000000002a4ff90  b4b8e497  bl       #0x237e260
0000000002a4ff94  e00316aa  mov      x0, x22
0000000002a4ff98  e1031faa  mov      x1, xzr
0000000002a4ff9c  e2031faa  mov      x2, xzr
0000000002a4ffa0  4e41b595  bl       #0x97a04d8
0000000002a4ffa4  c0020036  tbz      w0, #0, #0x2a4fffc
0000000002a4ffa8  e8024039  ldrb     w8, [x23]
0000000002a4ffac  68000034  cbz      w8, #0x2a4ffb8
0000000002a4ffb0  a00240f9  ldr      x0, [x21]
0000000002a4ffb4  0be7e597  bl       #0x23c9be0
0000000002a4ffb8  a80240f9  ldr      x8, [x21]
0000000002a4ffbc  e00315aa  mov      x0, x21
0000000002a4ffc0  09b145f9  ldr      x9, [x8, #0xb60]
0000000002a4ffc4  01b545f9  ldr      x1, [x8, #0xb68]
0000000002a4ffc8  20013fd6  blr      x9
0000000002a4ffcc  000800b4  cbz      x0, #0x2a500cc
0000000002a4ffd0  e8024039  ldrb     w8, [x23]
0000000002a4ffd4  f60300aa  mov      x22, x0
0000000002a4ffd8  68000034  cbz      w8, #0x2a4ffe4
0000000002a4ffdc  c00240f9  ldr      x0, [x22]
0000000002a4ffe0  00e7e597  bl       #0x23c9be0
0000000002a4ffe4  c80240f9  ldr      x8, [x22]
0000000002a4ffe8  e00316aa  mov      x0, x22
0000000002a4ffec  e1031faa  mov      x1, xzr
0000000002a4fff0  098141f9  ldr      x9, [x8, #0x300]
0000000002a4fff4  028541f9  ldr      x2, [x8, #0x308]
0000000002a4fff8  20013fd6  blr      x9
0000000002a4fffc  930600b4  cbz      x19, #0x2a500cc
0000000002a50000  e00313aa  mov      x0, x19
0000000002a50004  e1031faa  mov      x1, xzr
0000000002a50008  bd3bb595  bl       #0x979eefc
0000000002a5000c  000600b4  cbz      x0, #0x2a500cc
0000000002a50010  21008052  mov      w1, #1
0000000002a50014  e2031faa  mov      x2, xzr
0000000002a50018  8842b595  bl       #0x97a0a38
0000000002a5001c  e00315aa  mov      x0, x21
0000000002a50020  e1031faa  mov      x1, xzr
0000000002a50024  876df097  bl       #0x266b640 ; Torappu.Battle.Entity.get_startIniting
0000000002a50028  20040036  tbz      w0, #0, #0x2a500ac
0000000002a5002c  764a40f9  ldr      x22, [x19, #0x90]
0000000002a50030  f60400b4  cbz      x22, #0x2a500cc
0000000002a50034  c81a40b9  ldr      w8, [x22, #0x18]
0000000002a50038  1f050071  cmp      w8, #1
0000000002a5003c  8b030054  b.lt     #0x2a500ac
0000000002a50040  9ae004b0  adrp     x26, #0xc661000
0000000002a50044  5abb41f9  ldr      x26, [x26, #0x370]
0000000002a50048  f7031f2a  mov      w23, wzr
0000000002a5004c  420340f9  ldr      x2, [x26]
0000000002a50050  e00316aa  mov      x0, x22
0000000002a50054  e103172a  mov      w1, w23
0000000002a50058  239f1d95  bl       #0x71b7ce4
0000000002a5005c  280340f9  ldr      x8, [x25]
0000000002a50060  f80300aa  mov      x24, x0
0000000002a50064  09e140b9  ldr      w9, [x8, #0xe0]
0000000002a50068  69000035  cbnz     w9, #0x2a50074
0000000002a5006c  e00308aa  mov      x0, x8
0000000002a50070  7cb8e497  bl       #0x237e260
0000000002a50074  e00318aa  mov      x0, x24
0000000002a50078  e1031faa  mov      x1, xzr
0000000002a5007c  e2031faa  mov      x2, xzr
0000000002a50080  1641b595  bl       #0x97a04d8
0000000002a50084  c0000036  tbz      w0, #0, #0x2a5009c
0000000002a50088  380200b4  cbz      x24, #0x2a500cc
0000000002a5008c  e00318aa  mov      x0, x24
0000000002a50090  e10315aa  mov      x1, x21
0000000002a50094  e2031faa  mov      x2, xzr
0000000002a50098  f102ec97  bl       #0x2550c5c ; Torappu.Battle.Ability.Attach
0000000002a5009c  c81a40b9  ldr      w8, [x22, #0x18]
0000000002a500a0  f7060011  add      w23, w23, #1
0000000002a500a4  ff02086b  cmp      w23, w8
0000000002a500a8  2bfdff54  b.lt     #0x2a5004c
0000000002a500ac  82020012  and      w2, w20, #1
0000000002a500b0  e00313aa  mov      x0, x19
0000000002a500b4  f37b44a9  ldp      x19, x30, [sp, #0x40]
0000000002a500b8  f55343a9  ldp      x21, x20, [sp, #0x30]
0000000002a500bc  f75b42a9  ldp      x23, x22, [sp, #0x20]
0000000002a500c0  f96341a9  ldp      x25, x24, [sp, #0x10]
0000000002a500c4  fa0745f8  ldr      x26, [sp], #0x50
0000000002a500c8  02000014  b        #0x2a500d0 ; Torappu.Battle.UnitMode.OnActivate
0000000002a500cc  6eb8e497  bl       #0x237e284
