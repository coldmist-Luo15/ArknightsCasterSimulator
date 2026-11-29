; candidate: .<WaitForNextEvent>d__15.MoveNext
; image=Assembly-CSharp.dll metadata_id=91867 token=0x60166dc
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002ea9e84  f80f1cf8  str      x24, [sp, #-0x40]!
0000000002ea9e88  f75b01a9  stp      x23, x22, [sp, #0x10]
0000000002ea9e8c  f55302a9  stp      x21, x20, [sp, #0x20]
0000000002ea9e90  f37b03a9  stp      x19, x30, [sp, #0x30]
0000000002ea9e94  54ff04b0  adrp     x20, #0xce92000
0000000002ea9e98  888a5539  ldrb     w8, [x20, #0x562]
0000000002ea9e9c  f30300aa  mov      x19, x0
0000000002ea9ea0  c8030037  tbnz     w8, #0, #0x2ea9f18
0000000002ea9ea4  c0c304f0  adrp     x0, #0xc724000
0000000002ea9ea8  00a844f9  ldr      x0, [x0, #0x950]
0000000002ea9eac  ad50d397  bl       #0x237e160
0000000002ea9eb0  80b904b0  adrp     x0, #0xc5da000
0000000002ea9eb4  004443f9  ldr      x0, [x0, #0x688]
0000000002ea9eb8  aa50d397  bl       #0x237e160
0000000002ea9ebc  00c304b0  adrp     x0, #0xc70a000
0000000002ea9ec0  00c840f9  ldr      x0, [x0, #0x190]
0000000002ea9ec4  a750d397  bl       #0x237e160
0000000002ea9ec8  a0c204f0  adrp     x0, #0xc700000
0000000002ea9ecc  004846f9  ldr      x0, [x0, #0xc90]
0000000002ea9ed0  a450d397  bl       #0x237e160
0000000002ea9ed4  a0c404f0  adrp     x0, #0xc740000
0000000002ea9ed8  003c46f9  ldr      x0, [x0, #0xc78]
0000000002ea9edc  a150d397  bl       #0x237e160
0000000002ea9ee0  60c10490  adrp     x0, #0xc6d5000
0000000002ea9ee4  000042f9  ldr      x0, [x0, #0x400]
0000000002ea9ee8  9e50d397  bl       #0x237e160
0000000002ea9eec  60c204d0  adrp     x0, #0xc6f7000
0000000002ea9ef0  007c47f9  ldr      x0, [x0, #0xef8]
0000000002ea9ef4  9b50d397  bl       #0x237e160
0000000002ea9ef8  a0bf04b0  adrp     x0, #0xc69e000
0000000002ea9efc  00b042f9  ldr      x0, [x0, #0x560]
0000000002ea9f00  9850d397  bl       #0x237e160
0000000002ea9f04  00bd04d0  adrp     x0, #0xc64b000
0000000002ea9f08  003c47f9  ldr      x0, [x0, #0xe78]
0000000002ea9f0c  9550d397  bl       #0x237e160
0000000002ea9f10  28008052  mov      w8, #1
0000000002ea9f14  888a1539  strb     w8, [x20, #0x562]
0000000002ea9f18  681240b9  ldr      w8, [x19, #0x10]
0000000002ea9f1c  b7c204f0  adrp     x23, #0xc700000
0000000002ea9f20  18c304b0  adrp     x24, #0xc70a000
0000000002ea9f24  f74a46f9  ldr      x23, [x23, #0xc90]
0000000002ea9f28  741240f9  ldr      x20, [x19, #0x20]
0000000002ea9f2c  18cb40f9  ldr      x24, [x24, #0x190]
0000000002ea9f30  09090051  sub      w9, w8, #2
0000000002ea9f34  3f090071  cmp      w9, #2
0000000002ea9f38  43050054  b.lo     #0x2ea9fe0
0000000002ea9f3c  1f050071  cmp      w8, #1
0000000002ea9f40  a0080054  b.eq     #0x2eaa054
0000000002ea9f44  08090035  cbnz     w8, #0x2eaa064
0000000002ea9f48  08008012  mov      w8, #-1
0000000002ea9f4c  681200b9  str      w8, [x19, #0x10]
0000000002ea9f50  f41100b4  cbz      x20, #0x2eaa18c
0000000002ea9f54  b6bf04b0  adrp     x22, #0xc69e000
0000000002ea9f58  d6b242f9  ldr      x22, [x22, #0x560]
0000000002ea9f5c  e00314aa  mov      x0, x20
0000000002ea9f60  e1031faa  mov      x1, xzr
0000000002ea9f64  f694da97  bl       #0x254f33c ; Torappu.Battle.Ability.get_owner
0000000002ea9f68  f50313aa  mov      x21, x19
0000000002ea9f6c  a08e03f8  str      x0, [x21, #0x38]!
0000000002ea9f70  e10300aa  mov      x1, x0
0000000002ea9f74  e00315aa  mov      x0, x21
0000000002ea9f78  6750d397  bl       #0x237e114
0000000002ea9f7c  c00240f9  ldr      x0, [x22]
0000000002ea9f80  b60240f9  ldr      x22, [x21]
0000000002ea9f84  08e040b9  ldr      w8, [x0, #0xe0]
0000000002ea9f88  48000035  cbnz     w8, #0x2ea9f90
0000000002ea9f8c  b550d397  bl       #0x237e260
0000000002ea9f90  e00316aa  mov      x0, x22
0000000002ea9f94  e1031faa  mov      x1, xzr
0000000002ea9f98  e2031faa  mov      x2, xzr
0000000002ea9f9c  5be9a395  bl       #0x97a4508
0000000002ea9fa0  60060036  tbz      w0, #0, #0x2eaa06c
0000000002ea9fa4  14bd04d0  adrp     x20, #0xc64b000
0000000002ea9fa8  943e47f9  ldr      x20, [x20, #0xe78]
0000000002ea9fac  800240f9  ldr      x0, [x20]
0000000002ea9fb0  08e040b9  ldr      w8, [x0, #0xe0]
0000000002ea9fb4  68000035  cbnz     w8, #0x2ea9fc0
0000000002ea9fb8  aa50d397  bl       #0x237e260
0000000002ea9fbc  800240f9  ldr      x0, [x20]
0000000002ea9fc0  085c40f9  ldr      x8, [x0, #0xb8]
0000000002ea9fc4  010140f9  ldr      x1, [x8]
0000000002ea9fc8  618e01f8  str      x1, [x19, #0x18]!
0000000002ea9fcc  e00313aa  mov      x0, x19
0000000002ea9fd0  5150d397  bl       #0x237e114
0000000002ea9fd4  20008052  mov      w0, #1
0000000002ea9fd8  60821fb8  stur     w0, [x19, #-8]
0000000002ea9fdc  67000014  b        #0x2eaa178
0000000002ea9fe0  601e40f9  ldr      x0, [x19, #0x38]
0000000002ea9fe4  08008012  mov      w8, #-1
0000000002ea9fe8  681200b9  str      w8, [x19, #0x10]
0000000002ea9fec  000d00b4  cbz      x0, #0x2eaa18c
0000000002ea9ff0  e1031faa  mov      x1, xzr
0000000002ea9ff4  d9ffde97  bl       #0x2669f58 ; Torappu.Battle.Entity.get_eventPool
0000000002ea9ff8  e80240f9  ldr      x8, [x23]
0000000002ea9ffc  732a40b9  ldr      w19, [x19, #0x28]
0000000002eaa000  f50300aa  mov      x21, x0
0000000002eaa004  e00308aa  mov      x0, x8
0000000002eaa008  9b50d397  bl       #0x237e274
0000000002eaa00c  000c00b4  cbz      x0, #0x2eaa18c
0000000002eaa010  020340f9  ldr      x2, [x24]
0000000002eaa014  e10314aa  mov      x1, x20
0000000002eaa018  e3031faa  mov      x3, xzr
0000000002eaa01c  f60300aa  mov      x22, x0
0000000002eaa020  69e69995  bl       #0x95239c4 ; .EventCallbackDelegate..ctor
0000000002eaa024  550b00b4  cbz      x21, #0x2eaa18c
0000000002eaa028  48c104f0  adrp     x8, #0xc6d5000
0000000002eaa02c  080142f9  ldr      x8, [x8, #0x400]
0000000002eaa030  e00315aa  mov      x0, x21
0000000002eaa034  e103132a  mov      w1, w19
0000000002eaa038  e20316aa  mov      x2, x22
0000000002eaa03c  030140f9  ldr      x3, [x8]
0000000002eaa040  c238ed94  bl       #0x69f8348
0000000002eaa044  540a00b4  cbz      x20, #0x2eaa18c
0000000002eaa048  e0031f2a  mov      w0, wzr
0000000002eaa04c  9fa20439  strb     wzr, [x20, #0x128]
0000000002eaa050  4a000014  b        #0x2eaa178
0000000002eaa054  08008012  mov      w8, #-1
0000000002eaa058  e0031f2a  mov      w0, wzr
0000000002eaa05c  681200b9  str      w8, [x19, #0x10]
0000000002eaa060  46000014  b        #0x2eaa178
0000000002eaa064  e0031f2a  mov      w0, wzr
0000000002eaa068  44000014  b        #0x2eaa178
0000000002eaa06c  9fa20439  strb     wzr, [x20, #0x128]
0000000002eaa070  a00240f9  ldr      x0, [x21]
0000000002eaa074  c00800b4  cbz      x0, #0x2eaa18c
0000000002eaa078  e1031faa  mov      x1, xzr
0000000002eaa07c  b7ffde97  bl       #0x2669f58 ; Torappu.Battle.Entity.get_eventPool
0000000002eaa080  e80240f9  ldr      x8, [x23]
0000000002eaa084  752a40b9  ldr      w21, [x19, #0x28]
0000000002eaa088  f60300aa  mov      x22, x0
0000000002eaa08c  e00308aa  mov      x0, x8
0000000002eaa090  7950d397  bl       #0x237e274
0000000002eaa094  c00700b4  cbz      x0, #0x2eaa18c
0000000002eaa098  020340f9  ldr      x2, [x24]
0000000002eaa09c  e10314aa  mov      x1, x20
0000000002eaa0a0  e3031faa  mov      x3, xzr
0000000002eaa0a4  f70300aa  mov      x23, x0
0000000002eaa0a8  47e69995  bl       #0x95239c4 ; .EventCallbackDelegate..ctor
0000000002eaa0ac  160700b4  cbz      x22, #0x2eaa18c
0000000002eaa0b0  a8c404d0  adrp     x8, #0xc740000
0000000002eaa0b4  083d46f9  ldr      x8, [x8, #0xc78]
0000000002eaa0b8  78c204b0  adrp     x24, #0xc6f7000
0000000002eaa0bc  e00316aa  mov      x0, x22
0000000002eaa0c0  e103152a  mov      w1, w21
0000000002eaa0c4  030140f9  ldr      x3, [x8]
0000000002eaa0c8  187f47f9  ldr      x24, [x24, #0xef8]
0000000002eaa0cc  e20317aa  mov      x2, x23
0000000002eaa0d0  4938ed94  bl       #0x69f81f4
0000000002eaa0d4  000340f9  ldr      x0, [x24]
0000000002eaa0d8  96624439  ldrb     w22, [x20, #0x118]
0000000002eaa0dc  6650d397  bl       #0x237e274
0000000002eaa0e0  600500b4  cbz      x0, #0x2eaa18c
0000000002eaa0e4  f50300aa  mov      x21, x0
0000000002eaa0e8  56020034  cbz      w22, #0x2eaa130
0000000002eaa0ec  c8c304d0  adrp     x8, #0xc724000
0000000002eaa0f0  08a944f9  ldr      x8, [x8, #0x950]
0000000002eaa0f4  e00315aa  mov      x0, x21
0000000002eaa0f8  e10314aa  mov      x1, x20
0000000002eaa0fc  e3031faa  mov      x3, xzr
0000000002eaa100  020140f9  ldr      x2, [x8]
0000000002eaa104  bb0cee94  bl       #0x6a2d3f0
0000000002eaa108  611a40f9  ldr      x1, [x19, #0x30]
0000000002eaa10c  e00315aa  mov      x0, x21
0000000002eaa110  e2031faa  mov      x2, xzr
0000000002eaa114  bd42dc97  bl       #0x25bac08 ; Torappu.Battle.AsyncUtil.WaitWhileForFixedSeconds
0000000002eaa118  608e01f8  str      x0, [x19, #0x18]!
0000000002eaa11c  e10300aa  mov      x1, x0
0000000002eaa120  e00313aa  mov      x0, x19
0000000002eaa124  fc4fd397  bl       #0x237e114
0000000002eaa128  48008052  mov      w8, #2
0000000002eaa12c  11000014  b        #0x2eaa170
0000000002eaa130  88b90490  adrp     x8, #0xc5da000
0000000002eaa134  084543f9  ldr      x8, [x8, #0x688]
0000000002eaa138  e00315aa  mov      x0, x21
0000000002eaa13c  e10314aa  mov      x1, x20
0000000002eaa140  e3031faa  mov      x3, xzr
0000000002eaa144  020140f9  ldr      x2, [x8]
0000000002eaa148  aa0cee94  bl       #0x6a2d3f0
0000000002eaa14c  611a40f9  ldr      x1, [x19, #0x30]
0000000002eaa150  e00315aa  mov      x0, x21
0000000002eaa154  e2031faa  mov      x2, xzr
0000000002eaa158  ac42dc97  bl       #0x25bac08 ; Torappu.Battle.AsyncUtil.WaitWhileForFixedSeconds
0000000002eaa15c  608e01f8  str      x0, [x19, #0x18]!
0000000002eaa160  e10300aa  mov      x1, x0
0000000002eaa164  e00313aa  mov      x0, x19
0000000002eaa168  eb4fd397  bl       #0x237e114
0000000002eaa16c  68008052  mov      w8, #3
0000000002eaa170  68821fb8  stur     w8, [x19, #-8]
0000000002eaa174  20008052  mov      w0, #1
0000000002eaa178  f37b43a9  ldp      x19, x30, [sp, #0x30]
0000000002eaa17c  f55342a9  ldp      x21, x20, [sp, #0x20]
0000000002eaa180  f75b41a9  ldp      x23, x22, [sp, #0x10]
0000000002eaa184  f80744f8  ldr      x24, [sp], #0x40
0000000002eaa188  c0035fd6  ret      
0000000002eaa18c  3e50d397  bl       #0x237e284
