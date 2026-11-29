; candidate: Torappu.Battle.Abilities.RangedAttack.OnCastOnTarget
; image=Assembly-CSharp.dll metadata_id=90819 token=0x60162c4
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002e4ee9c  ffc302d1  sub      sp, sp, #0xb0
0000000002e4eea0  e923066d  stp      d9, d8, [sp, #0x60]
0000000002e4eea4  f96307a9  stp      x25, x24, [sp, #0x70]
0000000002e4eea8  f75b08a9  stp      x23, x22, [sp, #0x80]
0000000002e4eeac  f55309a9  stp      x21, x20, [sp, #0x90]
0000000002e4eeb0  f37b0aa9  stp      x19, x30, [sp, #0xa0]
0000000002e4eeb4  39020590  adrp     x25, #0xce92000
0000000002e4eeb8  b8c104f0  adrp     x24, #0xc685000
0000000002e4eebc  28374939  ldrb     w8, [x25, #0x24d]
0000000002e4eec0  188741f9  ldr      x24, [x24, #0x308]
0000000002e4eec4  f60304aa  mov      x22, x4
0000000002e4eec8  f70303aa  mov      x23, x3
0000000002e4eecc  f50302aa  mov      x21, x2
0000000002e4eed0  f40301aa  mov      x20, x1
0000000002e4eed4  f30300aa  mov      x19, x0
0000000002e4eed8  a8020037  tbnz     w8, #0, #0x2e4ef2c
0000000002e4eedc  60c304b0  adrp     x0, #0xc6bb000
0000000002e4eee0  002c41f9  ldr      x0, [x0, #0x258]
0000000002e4eee4  9fbcd497  bl       #0x237e160
0000000002e4eee8  a0c004b0  adrp     x0, #0xc663000
0000000002e4eeec  00d845f9  ldr      x0, [x0, #0xbb0]
0000000002e4eef0  9cbcd497  bl       #0x237e160
0000000002e4eef4  00c104b0  adrp     x0, #0xc66f000
0000000002e4eef8  00c044f9  ldr      x0, [x0, #0x980]
0000000002e4eefc  99bcd497  bl       #0x237e160
0000000002e4ef00  00c004f0  adrp     x0, #0xc651000
0000000002e4ef04  003447f9  ldr      x0, [x0, #0xe68]
0000000002e4ef08  96bcd497  bl       #0x237e160
0000000002e4ef0c  80c20490  adrp     x0, #0xc69e000
0000000002e4ef10  00b042f9  ldr      x0, [x0, #0x560]
0000000002e4ef14  93bcd497  bl       #0x237e160
0000000002e4ef18  a0c104f0  adrp     x0, #0xc685000
0000000002e4ef1c  008441f9  ldr      x0, [x0, #0x308]
0000000002e4ef20  90bcd497  bl       #0x237e160
0000000002e4ef24  28008052  mov      w8, #1
0000000002e4ef28  28370939  strb     w8, [x25, #0x24d]
0000000002e4ef2c  080340f9  ldr      x8, [x24]
0000000002e4ef30  ff2f00f9  str      xzr, [sp, #0x58]
0000000002e4ef34  085d40f9  ldr      x8, [x8, #0xb8]
0000000002e4ef38  003540f9  ldr      x0, [x8, #0x68]
0000000002e4ef3c  200100b4  cbz      x0, #0x2e4ef60
0000000002e4ef40  e10313aa  mov      x1, x19
0000000002e4ef44  e20314aa  mov      x2, x20
0000000002e4ef48  e30315aa  mov      x3, x21
0000000002e4ef4c  e40317aa  mov      x4, x23
0000000002e4ef50  e50316aa  mov      x5, x22
0000000002e4ef54  e6031faa  mov      x6, xzr
0000000002e4ef58  c0f68094  bl       #0x4e8ca58 ; XLua.DelegateBridge.__Gen_Delegate_Imp442
0000000002e4ef5c  19010014  b        #0x2e4f3c0
0000000002e4ef60  18c004f0  adrp     x24, #0xc651000
0000000002e4ef64  17c104b0  adrp     x23, #0xc66f000
0000000002e4ef68  183747f9  ldr      x24, [x24, #0xe68]
0000000002e4ef6c  f7c244f9  ldr      x23, [x23, #0x980]
0000000002e4ef70  e00313aa  mov      x0, x19
0000000002e4ef74  e10314aa  mov      x1, x20
0000000002e4ef78  e20315aa  mov      x2, x21
0000000002e4ef7c  e3031faa  mov      x3, xzr
0000000002e4ef80  e4031faa  mov      x4, xzr
0000000002e4ef84  e5031faa  mov      x5, xzr
0000000002e4ef88  6623dc97  bl       #0x2557d20 ; Torappu.Battle.AbilityStandard.OnCastOnTarget
0000000002e4ef8c  683a42b9  ldr      w8, [x19, #0x238]
0000000002e4ef90  08050051  sub      w8, w8, #1
0000000002e4ef94  1f0d0071  cmp      w8, #3
0000000002e4ef98  e8130054  b.hi     #0x2e4f214
0000000002e4ef9c  a95c03d0  adrp     x9, #0x99e4000
0000000002e4efa0  296d0191  add      x9, x9, #0x5b
0000000002e4efa4  76c304b0  adrp     x22, #0xc6bb000
0000000002e4efa8  aa000010  adr      x10, #0x2e4efbc
0000000002e4efac  2b696838  ldrb     w11, [x9, x8]
0000000002e4efb0  4a090b8b  add      x10, x10, x11, lsl #2
0000000002e4efb4  d62e41f9  ldr      x22, [x22, #0x258]
0000000002e4efb8  40011fd6  br       x10
0000000002e4efbc  60065c2d  ldp      s0, s1, [x19, #0xe0]
0000000002e4efc0  742e41f9  ldr      x20, [x19, #0x258]
0000000002e4efc4  02e4006f  movi     v2.2d, #0000000000000000
0000000002e4efc8  e0c30091  add      x0, sp, #0x30
0000000002e4efcc  e1031faa  mov      x1, xzr
0000000002e4efd0  ff2b00f9  str      xzr, [sp, #0x50]
0000000002e4efd4  e28b01ad  stp      q2, q2, [sp, #0x30]
0000000002e4efd8  61dee097  bl       #0x268695c ; Torappu.Battle.FixedPosition..ctor
0000000002e4efdc  e08741ad  ldp      q0, q1, [sp, #0x30]
0000000002e4efe0  e82b40f9  ldr      x8, [sp, #0x50]
0000000002e4efe4  c00240f9  ldr      x0, [x22]
0000000002e4efe8  e1030091  mov      x1, sp
0000000002e4efec  e00700ad  stp      q0, q1, [sp]
0000000002e4eff0  e81300f9  str      x8, [sp, #0x20]
0000000002e4eff4  9dbcd497  bl       #0x237e268
0000000002e4eff8  48c104b0  adrp     x8, #0xc677000
0000000002e4effc  086943f9  ldr      x8, [x8, #0x6d0]
0000000002e4f000  92590014  b        #0x2e65648
0000000002e4f004  56000014  b        #0x2e4f15c
0000000002e4f008  b41e00b4  cbz      x20, #0x2e4f3dc
0000000002e4f00c  752e41f9  ldr      x21, [x19, #0x258]
0000000002e4f010  e00314aa  mov      x0, x20
0000000002e4f014  e1031faa  mov      x1, xzr
0000000002e4f018  ef33f097  bl       #0x2a5bfd4 ; Torappu.Battle.VisualObject.get_mapPositionV3
0000000002e4f01c  03e4006f  movi     v3.2d, #0000000000000000
0000000002e4f020  e0c30091  add      x0, sp, #0x30
0000000002e4f024  e1031faa  mov      x1, xzr
0000000002e4f028  ff2b00f9  str      xzr, [sp, #0x50]
0000000002e4f02c  e38f01ad  stp      q3, q3, [sp, #0x30]
0000000002e4f030  a0dee097  bl       #0x2686ab0 ; Torappu.Battle.FixedPosition..ctor
0000000002e4f034  e08741ad  ldp      q0, q1, [sp, #0x30]
0000000002e4f038  e82b40f9  ldr      x8, [sp, #0x50]
0000000002e4f03c  c00240f9  ldr      x0, [x22]
0000000002e4f040  e1030091  mov      x1, sp
0000000002e4f044  e00700ad  stp      q0, q1, [sp]
0000000002e4f048  e81300f9  str      x8, [sp, #0x20]
0000000002e4f04c  87bcd497  bl       #0x237e268
0000000002e4f050  76000014  b        #0x2e4f228
0000000002e4f054  541c00b4  cbz      x20, #0x2e4f3dc
0000000002e4f058  59c10490  adrp     x25, #0xc677000
0000000002e4f05c  396b43f9  ldr      x25, [x25, #0x6d0]
0000000002e4f060  752e41f9  ldr      x21, [x19, #0x258]
0000000002e4f064  28034039  ldrb     w8, [x25]
0000000002e4f068  68000034  cbz      w8, #0x2e4f074
0000000002e4f06c  800240f9  ldr      x0, [x20]
0000000002e4f070  dcead597  bl       #0x23c9be0
0000000002e4f074  880240f9  ldr      x8, [x20]
0000000002e4f078  e00314aa  mov      x0, x20
0000000002e4f07c  094142f9  ldr      x9, [x8, #0x480]
0000000002e4f080  014542f9  ldr      x1, [x8, #0x488]
0000000002e4f084  20013fd6  blr      x9
0000000002e4f088  e10300aa  mov      x1, x0
0000000002e4f08c  00e4006f  movi     v0.2d, #0000000000000000
0000000002e4f090  e0c30091  add      x0, sp, #0x30
0000000002e4f094  e2031faa  mov      x2, xzr
0000000002e4f098  ff2b00f9  str      xzr, [sp, #0x50]
0000000002e4f09c  e08301ad  stp      q0, q0, [sp, #0x30]
0000000002e4f0a0  a7dee097  bl       #0x2686b3c ; Torappu.Battle.FixedPosition..ctor
0000000002e4f0a4  e08741ad  ldp      q0, q1, [sp, #0x30]
0000000002e4f0a8  e82b40f9  ldr      x8, [sp, #0x50]
0000000002e4f0ac  c00240f9  ldr      x0, [x22]
0000000002e4f0b0  e1030091  mov      x1, sp
0000000002e4f0b4  e00700ad  stp      q0, q1, [sp]
0000000002e4f0b8  e81300f9  str      x8, [sp, #0x20]
0000000002e4f0bc  6bbcd497  bl       #0x237e268
0000000002e4f0c0  28034039  ldrb     w8, [x25]
0000000002e4f0c4  5c000014  b        #0x2e4f234
0000000002e4f0c8  b41800b4  cbz      x20, #0x2e4f3dc
0000000002e4f0cc  e00314aa  mov      x0, x20
0000000002e4f0d0  e1031faa  mov      x1, xzr
0000000002e4f0d4  c033f097  bl       #0x2a5bfd4 ; Torappu.Battle.VisualObject.get_mapPositionV3
0000000002e4f0d8  55c10490  adrp     x21, #0xc677000
0000000002e4f0dc  b56a43f9  ldr      x21, [x21, #0x6d0]
0000000002e4f0e0  081ca04e  mov      v8.16b, v0.16b
0000000002e4f0e4  291ca14e  mov      v9.16b, v1.16b
0000000002e4f0e8  a8024039  ldrb     w8, [x21]
0000000002e4f0ec  68000034  cbz      w8, #0x2e4f0f8
0000000002e4f0f0  800240f9  ldr      x0, [x20]
0000000002e4f0f4  bbead597  bl       #0x23c9be0
0000000002e4f0f8  880240f9  ldr      x8, [x20]
0000000002e4f0fc  e00314aa  mov      x0, x20
0000000002e4f100  094142f9  ldr      x9, [x8, #0x480]
0000000002e4f104  014542f9  ldr      x1, [x8, #0x488]
0000000002e4f108  20013fd6  blr      x9
0000000002e4f10c  801600b4  cbz      x0, #0x2e4f3dc
0000000002e4f110  e1031faa  mov      x1, xzr
0000000002e4f114  b033f097  bl       #0x2a5bfd4 ; Torappu.Battle.VisualObject.get_mapPositionV3
0000000002e4f118  742e41f9  ldr      x20, [x19, #0x258]
0000000002e4f11c  00e4006f  movi     v0.2d, #0000000000000000
0000000002e4f120  e08301ad  stp      q0, q0, [sp, #0x30]
0000000002e4f124  e0c30091  add      x0, sp, #0x30
0000000002e4f128  001da84e  mov      v0.16b, v8.16b
0000000002e4f12c  211da94e  mov      v1.16b, v9.16b
0000000002e4f130  e1031faa  mov      x1, xzr
0000000002e4f134  ff2b00f9  str      xzr, [sp, #0x50]
0000000002e4f138  5edee097  bl       #0x2686ab0 ; Torappu.Battle.FixedPosition..ctor
0000000002e4f13c  e08741ad  ldp      q0, q1, [sp, #0x30]
0000000002e4f140  e82b40f9  ldr      x8, [sp, #0x50]
0000000002e4f144  c00240f9  ldr      x0, [x22]
0000000002e4f148  e1030091  mov      x1, sp
0000000002e4f14c  e00700ad  stp      q0, q1, [sp]
0000000002e4f150  e81300f9  str      x8, [sp, #0x20]
0000000002e4f154  45bcd497  bl       #0x237e268
0000000002e4f158  a8024039  ldrb     w8, [x21]
0000000002e4f15c  f50300aa  mov      x21, x0
0000000002e4f160  68000034  cbz      w8, #0x2e4f16c
0000000002e4f164  600240f9  ldr      x0, [x19]
0000000002e4f168  9eead597  bl       #0x23c9be0
0000000002e4f16c  680240f9  ldr      x8, [x19]
0000000002e4f170  e2630191  add      x2, sp, #0x58
0000000002e4f174  e00313aa  mov      x0, x19
0000000002e4f178  e10315aa  mov      x1, x21
0000000002e4f17c  094944f9  ldr      x9, [x8, #0x890]
0000000002e4f180  034d44f9  ldr      x3, [x8, #0x898]
0000000002e4f184  20013fd6  blr      x9
0000000002e4f188  010340f9  ldr      x1, [x24]
0000000002e4f18c  009d3295  bl       #0x7af658c
0000000002e4f190  741200b4  cbz      x20, #0x2e4f3dc
0000000002e4f194  891e40b9  ldr      w9, [x20, #0x1c]
0000000002e4f198  880a40f9  ldr      x8, [x20, #0x10]
0000000002e4f19c  f90240f9  ldr      x25, [x23]
0000000002e4f1a0  29050011  add      w9, w9, #1
0000000002e4f1a4  891e00b9  str      w9, [x20, #0x1c]
0000000002e4f1a8  a81100b4  cbz      x8, #0x2e4f3dc
0000000002e4f1ac  891a80b9  ldrsw    x9, [x20, #0x18]
0000000002e4f1b0  0a1940b9  ldr      w10, [x8, #0x18]
0000000002e4f1b4  f60300aa  mov      x22, x0
0000000002e4f1b8  f50301aa  mov      x21, x1
0000000002e4f1bc  3f010a6b  cmp      w9, w10
0000000002e4f1c0  e2000054  b.hs     #0x2e4f1dc
0000000002e4f1c4  2a050011  add      w10, w9, #1
0000000002e4f1c8  0011098b  add      x0, x8, x9, lsl #4
0000000002e4f1cc  8a1a00b9  str      w10, [x20, #0x18]
0000000002e4f1d0  160c02f8  str      x22, [x0, #0x20]!
0000000002e4f1d4  150400f9  str      x21, [x0, #8]
0000000002e4f1d8  36000014  b        #0x2e4f2b0
0000000002e4f1dc  281340f9  ldr      x8, [x25, #0x20]
0000000002e4f1e0  086140f9  ldr      x8, [x8, #0xc0]
0000000002e4f1e4  032d40f9  ldr      x3, [x8, #0x58]
0000000002e4f1e8  681040f9  ldr      x8, [x3, #0x20]
0000000002e4f1ec  c80000b5  cbnz     x8, #0x2e4f204
0000000002e4f1f0  680040f9  ldr      x8, [x3]
0000000002e4f1f4  00013fd6  blr      x8
0000000002e4f1f8  281340f9  ldr      x8, [x25, #0x20]
0000000002e4f1fc  086140f9  ldr      x8, [x8, #0xc0]
0000000002e4f200  032d40f9  ldr      x3, [x8, #0x58]
0000000002e4f204  e00314aa  mov      x0, x20
0000000002e4f208  e10316aa  mov      x1, x22
0000000002e4f20c  e20315aa  mov      x2, x21
0000000002e4f210  38000014  b        #0x2e4f2f0
0000000002e4f214  540e00b4  cbz      x20, #0x2e4f3dc
0000000002e4f218  752e41f9  ldr      x21, [x19, #0x258]
0000000002e4f21c  e00314aa  mov      x0, x20
0000000002e4f220  e1031faa  mov      x1, xzr
0000000002e4f224  f175e097  bl       #0x266c9e8 ; Torappu.Battle.Entity.get_hitMountPoint
0000000002e4f228  48c10490  adrp     x8, #0xc677000
0000000002e4f22c  086943f9  ldr      x8, [x8, #0x6d0]
0000000002e4f230  08014039  ldrb     w8, [x8]
0000000002e4f234  f40300aa  mov      x20, x0
0000000002e4f238  68000034  cbz      w8, #0x2e4f244
0000000002e4f23c  600240f9  ldr      x0, [x19]
0000000002e4f240  68ead597  bl       #0x23c9be0
0000000002e4f244  680240f9  ldr      x8, [x19]
0000000002e4f248  e2630191  add      x2, sp, #0x58
0000000002e4f24c  e00313aa  mov      x0, x19
0000000002e4f250  e10314aa  mov      x1, x20
0000000002e4f254  094944f9  ldr      x9, [x8, #0x890]
0000000002e4f258  034d44f9  ldr      x3, [x8, #0x898]
0000000002e4f25c  20013fd6  blr      x9
0000000002e4f260  010340f9  ldr      x1, [x24]
0000000002e4f264  ca9c3295  bl       #0x7af658c
0000000002e4f268  b50b00b4  cbz      x21, #0x2e4f3dc
0000000002e4f26c  a91e40b9  ldr      w9, [x21, #0x1c]
0000000002e4f270  a80a40f9  ldr      x8, [x21, #0x10]
0000000002e4f274  f90240f9  ldr      x25, [x23]
0000000002e4f278  29050011  add      w9, w9, #1
0000000002e4f27c  a91e00b9  str      w9, [x21, #0x1c]
0000000002e4f280  e80a00b4  cbz      x8, #0x2e4f3dc
0000000002e4f284  a91a80b9  ldrsw    x9, [x21, #0x18]
0000000002e4f288  0a1940b9  ldr      w10, [x8, #0x18]
0000000002e4f28c  f60300aa  mov      x22, x0
0000000002e4f290  f40301aa  mov      x20, x1
0000000002e4f294  3f010a6b  cmp      w9, w10
0000000002e4f298  22010054  b.hs     #0x2e4f2bc
0000000002e4f29c  2a050011  add      w10, w9, #1
0000000002e4f2a0  0011098b  add      x0, x8, x9, lsl #4
0000000002e4f2a4  aa1a00b9  str      w10, [x21, #0x18]
0000000002e4f2a8  160c02f8  str      x22, [x0, #0x20]!
0000000002e4f2ac  140400f9  str      x20, [x0, #8]
0000000002e4f2b0  e1031faa  mov      x1, xzr
0000000002e4f2b4  98bbd497  bl       #0x237e114
0000000002e4f2b8  0f000014  b        #0x2e4f2f4
0000000002e4f2bc  281340f9  ldr      x8, [x25, #0x20]
0000000002e4f2c0  086140f9  ldr      x8, [x8, #0xc0]
0000000002e4f2c4  032d40f9  ldr      x3, [x8, #0x58]
0000000002e4f2c8  681040f9  ldr      x8, [x3, #0x20]
0000000002e4f2cc  c80000b5  cbnz     x8, #0x2e4f2e4
0000000002e4f2d0  680040f9  ldr      x8, [x3]
0000000002e4f2d4  00013fd6  blr      x8
0000000002e4f2d8  281340f9  ldr      x8, [x25, #0x20]
0000000002e4f2dc  086140f9  ldr      x8, [x8, #0xc0]
0000000002e4f2e0  032d40f9  ldr      x3, [x8, #0x58]
0000000002e4f2e4  e00315aa  mov      x0, x21
0000000002e4f2e8  e10316aa  mov      x1, x22
0000000002e4f2ec  e20314aa  mov      x2, x20
0000000002e4f2f0  417f0395  bl       #0x6f2eff4
0000000002e4f2f4  68c204f0  adrp     x8, #0xc69e000
0000000002e4f2f8  08b142f9  ldr      x8, [x8, #0x560]
0000000002e4f2fc  f42f40f9  ldr      x20, [sp, #0x58]
0000000002e4f300  000140f9  ldr      x0, [x8]
0000000002e4f304  08e040b9  ldr      w8, [x0, #0xe0]
0000000002e4f308  48000035  cbnz     w8, #0x2e4f310
0000000002e4f30c  d5bbd497  bl       #0x237e260
0000000002e4f310  e00314aa  mov      x0, x20
0000000002e4f314  e1031faa  mov      x1, xzr
0000000002e4f318  e2031faa  mov      x2, xzr
0000000002e4f31c  6f44a595  bl       #0x97a04d8
0000000002e4f320  00050036  tbz      w0, #0, #0x2e4f3c0
0000000002e4f324  e02f40f9  ldr      x0, [sp, #0x58]
0000000002e4f328  010340f9  ldr      x1, [x24]
0000000002e4f32c  732e41f9  ldr      x19, [x19, #0x258]
0000000002e4f330  979c3295  bl       #0x7af658c
0000000002e4f334  530500b4  cbz      x19, #0x2e4f3dc
0000000002e4f338  691e40b9  ldr      w9, [x19, #0x1c]
0000000002e4f33c  680a40f9  ldr      x8, [x19, #0x10]
0000000002e4f340  f60240f9  ldr      x22, [x23]
0000000002e4f344  29050011  add      w9, w9, #1
0000000002e4f348  691e00b9  str      w9, [x19, #0x1c]
0000000002e4f34c  880400b4  cbz      x8, #0x2e4f3dc
0000000002e4f350  691a80b9  ldrsw    x9, [x19, #0x18]
0000000002e4f354  0a1940b9  ldr      w10, [x8, #0x18]
0000000002e4f358  f50300aa  mov      x21, x0
0000000002e4f35c  f40301aa  mov      x20, x1
0000000002e4f360  3f010a6b  cmp      w9, w10
0000000002e4f364  22010054  b.hs     #0x2e4f388
0000000002e4f368  2a050011  add      w10, w9, #1
0000000002e4f36c  0011098b  add      x0, x8, x9, lsl #4
0000000002e4f370  6a1a00b9  str      w10, [x19, #0x18]
0000000002e4f374  150c02f8  str      x21, [x0, #0x20]!
0000000002e4f378  e1031faa  mov      x1, xzr
0000000002e4f37c  140400f9  str      x20, [x0, #8]
0000000002e4f380  65bbd497  bl       #0x237e114
0000000002e4f384  0f000014  b        #0x2e4f3c0
0000000002e4f388  c81240f9  ldr      x8, [x22, #0x20]
0000000002e4f38c  086140f9  ldr      x8, [x8, #0xc0]
0000000002e4f390  032d40f9  ldr      x3, [x8, #0x58]
0000000002e4f394  681040f9  ldr      x8, [x3, #0x20]
0000000002e4f398  c80000b5  cbnz     x8, #0x2e4f3b0
0000000002e4f39c  680040f9  ldr      x8, [x3]
0000000002e4f3a0  00013fd6  blr      x8
0000000002e4f3a4  c81240f9  ldr      x8, [x22, #0x20]
0000000002e4f3a8  086140f9  ldr      x8, [x8, #0xc0]
0000000002e4f3ac  032d40f9  ldr      x3, [x8, #0x58]
0000000002e4f3b0  e00313aa  mov      x0, x19
0000000002e4f3b4  e10315aa  mov      x1, x21
0000000002e4f3b8  e20314aa  mov      x2, x20
0000000002e4f3bc  0e7f0395  bl       #0x6f2eff4
0000000002e4f3c0  f37b4aa9  ldp      x19, x30, [sp, #0xa0]
0000000002e4f3c4  f55349a9  ldp      x21, x20, [sp, #0x90]
0000000002e4f3c8  f75b48a9  ldp      x23, x22, [sp, #0x80]
0000000002e4f3cc  f96347a9  ldp      x25, x24, [sp, #0x70]
0000000002e4f3d0  e923466d  ldp      d9, d8, [sp, #0x60]
0000000002e4f3d4  ffc30291  add      sp, sp, #0xb0
0000000002e4f3d8  c0035fd6  ret      
0000000002e4f3dc  aabbd497  bl       #0x237e284
