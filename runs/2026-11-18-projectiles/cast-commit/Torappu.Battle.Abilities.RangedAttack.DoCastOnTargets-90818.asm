; candidate: Torappu.Battle.Abilities.RangedAttack.DoCastOnTargets
; image=Assembly-CSharp.dll metadata_id=90818 token=0x60162c3
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002e4f7a8  ff4303d1  sub      sp, sp, #0xd0
0000000002e4f7ac  e923076d  stp      d9, d8, [sp, #0x70]
0000000002e4f7b0  fa4300f9  str      x26, [sp, #0x80]
0000000002e4f7b4  f96309a9  stp      x25, x24, [sp, #0x90]
0000000002e4f7b8  f75b0aa9  stp      x23, x22, [sp, #0xa0]
0000000002e4f7bc  f5530ba9  stp      x21, x20, [sp, #0xb0]
0000000002e4f7c0  f37b0ca9  stp      x19, x30, [sp, #0xc0]
0000000002e4f7c4  180205f0  adrp     x24, #0xce92000
0000000002e4f7c8  b7c104d0  adrp     x23, #0xc685000
0000000002e4f7cc  08334939  ldrb     w8, [x24, #0x24c]
0000000002e4f7d0  f78641f9  ldr      x23, [x23, #0x308]
0000000002e4f7d4  f40303aa  mov      x20, x3
0000000002e4f7d8  f50302aa  mov      x21, x2
0000000002e4f7dc  f60301aa  mov      x22, x1
0000000002e4f7e0  f30300aa  mov      x19, x0
0000000002e4f7e4  08030037  tbnz     w8, #0, #0x2e4f844
0000000002e4f7e8  60c30490  adrp     x0, #0xc6bb000
0000000002e4f7ec  002c41f9  ldr      x0, [x0, #0x258]
0000000002e4f7f0  5cbad497  bl       #0x237e160
0000000002e4f7f4  20bf04d0  adrp     x0, #0xc635000
0000000002e4f7f8  006445f9  ldr      x0, [x0, #0xac8]
0000000002e4f7fc  59bad497  bl       #0x237e160
0000000002e4f800  a0c00490  adrp     x0, #0xc663000
0000000002e4f804  00d845f9  ldr      x0, [x0, #0xbb0]
0000000002e4f808  56bad497  bl       #0x237e160
0000000002e4f80c  00c10490  adrp     x0, #0xc66f000
0000000002e4f810  00c044f9  ldr      x0, [x0, #0x980]
0000000002e4f814  53bad497  bl       #0x237e160
0000000002e4f818  00c004d0  adrp     x0, #0xc651000
0000000002e4f81c  003447f9  ldr      x0, [x0, #0xe68]
0000000002e4f820  50bad497  bl       #0x237e160
0000000002e4f824  60c204f0  adrp     x0, #0xc69e000
0000000002e4f828  00b042f9  ldr      x0, [x0, #0x560]
0000000002e4f82c  4dbad497  bl       #0x237e160
0000000002e4f830  a0c104d0  adrp     x0, #0xc685000
0000000002e4f834  008441f9  ldr      x0, [x0, #0x308]
0000000002e4f838  4abad497  bl       #0x237e160
0000000002e4f83c  28008052  mov      w8, #1
0000000002e4f840  08330939  strb     w8, [x24, #0x24c]
0000000002e4f844  e80240f9  ldr      x8, [x23]
0000000002e4f848  ff4700f9  str      xzr, [sp, #0x88]
0000000002e4f84c  ff7f06a9  stp      xzr, xzr, [sp, #0x60]
0000000002e4f850  085d40f9  ldr      x8, [x8, #0xb8]
0000000002e4f854  003140f9  ldr      x0, [x8, #0x60]
0000000002e4f858  000100b4  cbz      x0, #0x2e4f878
0000000002e4f85c  e10313aa  mov      x1, x19
0000000002e4f860  e20316aa  mov      x2, x22
0000000002e4f864  e30315aa  mov      x3, x21
0000000002e4f868  e40314aa  mov      x4, x20
0000000002e4f86c  e5031faa  mov      x5, xzr
0000000002e4f870  bf2a8094  bl       #0x4e5a36c ; XLua.DelegateBridge.__Gen_Delegate_Imp42
0000000002e4f874  f7000014  b        #0x2e4fc50
0000000002e4f878  e00313aa  mov      x0, x19
0000000002e4f87c  e10316aa  mov      x1, x22
0000000002e4f880  e20315aa  mov      x2, x21
0000000002e4f884  e30314aa  mov      x3, x20
0000000002e4f888  e4031faa  mov      x4, xzr
0000000002e4f88c  ec28dc97  bl       #0x2559c3c ; Torappu.Battle.AbilityStandard.DoCastOnTargets
0000000002e4f890  60000036  tbz      w0, #0, #0x2e4f89c
0000000002e4f894  20008052  mov      w0, #1
0000000002e4f898  ee000014  b        #0x2e4fc50
0000000002e4f89c  55c10490  adrp     x21, #0xc677000
0000000002e4f8a0  b56a43f9  ldr      x21, [x21, #0x6d0]
0000000002e4f8a4  a8024039  ldrb     w8, [x21]
0000000002e4f8a8  68000034  cbz      w8, #0x2e4f8b4
0000000002e4f8ac  600240f9  ldr      x0, [x19]
0000000002e4f8b0  cce8d597  bl       #0x23c9be0
0000000002e4f8b4  680240f9  ldr      x8, [x19]
0000000002e4f8b8  e00313aa  mov      x0, x19
0000000002e4f8bc  093141f9  ldr      x9, [x8, #0x260]
0000000002e4f8c0  013541f9  ldr      x1, [x8, #0x268]
0000000002e4f8c4  20013fd6  blr      x9
0000000002e4f8c8  201c0036  tbz      w0, #0, #0x2e4fc4c
0000000002e4f8cc  76c30490  adrp     x22, #0xc6bb000
0000000002e4f8d0  18c004d0  adrp     x24, #0xc651000
0000000002e4f8d4  17c10490  adrp     x23, #0xc66f000
0000000002e4f8d8  79c204f0  adrp     x25, #0xc69e000
0000000002e4f8dc  68064939  ldrb     w8, [x19, #0x241]
0000000002e4f8e0  d62e41f9  ldr      x22, [x22, #0x258]
0000000002e4f8e4  183747f9  ldr      x24, [x24, #0xe68]
0000000002e4f8e8  f7c244f9  ldr      x23, [x23, #0x980]
0000000002e4f8ec  39b342f9  ldr      x25, [x25, #0x560]
0000000002e4f8f0  28080034  cbz      w8, #0x2e4f9f4
0000000002e4f8f4  28bf04d0  adrp     x8, #0xc635000
0000000002e4f8f8  086545f9  ldr      x8, [x8, #0xac8]
0000000002e4f8fc  69225c2d  ldp      s9, s8, [x19, #0xe0]
0000000002e4f900  000140f9  ldr      x0, [x8]
0000000002e4f904  08e040b9  ldr      w8, [x0, #0xe0]
0000000002e4f908  48000035  cbnz     w8, #0x2e4f910
0000000002e4f90c  55bad497  bl       #0x237e260
0000000002e4f910  201da94e  mov      v0.16b, v9.16b
0000000002e4f914  011da84e  mov      v1.16b, v8.16b
0000000002e4f918  e0031faa  mov      x0, xzr
0000000002e4f91c  b0e64694  bl       #0x40093dc ; Torappu.GridPosition.FromVectorPosition
0000000002e4f920  e03700f9  str      x0, [sp, #0x68]
0000000002e4f924  742e41f9  ldr      x20, [x19, #0x258]
0000000002e4f928  e0a30191  add      x0, sp, #0x68
0000000002e4f92c  e1031faa  mov      x1, xzr
0000000002e4f930  20e64694  bl       #0x40091b0 ; Torappu.GridPosition.get_asLocalPosition
0000000002e4f934  02e4006f  movi     v2.2d, #0000000000000000
0000000002e4f938  e0c30091  add      x0, sp, #0x30
0000000002e4f93c  e1031faa  mov      x1, xzr
0000000002e4f940  ff2b00f9  str      xzr, [sp, #0x50]
0000000002e4f944  e28b01ad  stp      q2, q2, [sp, #0x30]
0000000002e4f948  05dce097  bl       #0x268695c ; Torappu.Battle.FixedPosition..ctor
0000000002e4f94c  e08741ad  ldp      q0, q1, [sp, #0x30]
0000000002e4f950  e82b40f9  ldr      x8, [sp, #0x50]
0000000002e4f954  c00240f9  ldr      x0, [x22]
0000000002e4f958  e1030091  mov      x1, sp
0000000002e4f95c  e00700ad  stp      q0, q1, [sp]
0000000002e4f960  e81300f9  str      x8, [sp, #0x20]
0000000002e4f964  41bad497  bl       #0x237e268
0000000002e4f968  a8024039  ldrb     w8, [x21]
0000000002e4f96c  f50300aa  mov      x21, x0
0000000002e4f970  68000034  cbz      w8, #0x2e4f97c
0000000002e4f974  600240f9  ldr      x0, [x19]
0000000002e4f978  9ae8d597  bl       #0x23c9be0
0000000002e4f97c  680240f9  ldr      x8, [x19]
0000000002e4f980  e2230291  add      x2, sp, #0x88
0000000002e4f984  e00313aa  mov      x0, x19
0000000002e4f988  e10315aa  mov      x1, x21
0000000002e4f98c  094944f9  ldr      x9, [x8, #0x890]
0000000002e4f990  034d44f9  ldr      x3, [x8, #0x898]
0000000002e4f994  20013fd6  blr      x9
0000000002e4f998  010340f9  ldr      x1, [x24]
0000000002e4f99c  fc9a3295  bl       #0x7af658c
0000000002e4f9a0  b41600b4  cbz      x20, #0x2e4fc74
0000000002e4f9a4  891e40b9  ldr      w9, [x20, #0x1c]
0000000002e4f9a8  880a40f9  ldr      x8, [x20, #0x10]
0000000002e4f9ac  fa0240f9  ldr      x26, [x23]
0000000002e4f9b0  29050011  add      w9, w9, #1
0000000002e4f9b4  891e00b9  str      w9, [x20, #0x1c]
0000000002e4f9b8  e81500b4  cbz      x8, #0x2e4fc74
0000000002e4f9bc  891a80b9  ldrsw    x9, [x20, #0x18]
0000000002e4f9c0  0a1940b9  ldr      w10, [x8, #0x18]
0000000002e4f9c4  f60300aa  mov      x22, x0
0000000002e4f9c8  f50301aa  mov      x21, x1
0000000002e4f9cc  3f010a6b  cmp      w9, w10
0000000002e4f9d0  a2080054  b.hs     #0x2e4fae4
0000000002e4f9d4  2a050011  add      w10, w9, #1
0000000002e4f9d8  0011098b  add      x0, x8, x9, lsl #4
0000000002e4f9dc  8a1a00b9  str      w10, [x20, #0x18]
0000000002e4f9e0  160c02f8  str      x22, [x0, #0x20]!
0000000002e4f9e4  e1031faa  mov      x1, xzr
0000000002e4f9e8  150400f9  str      x21, [x0, #8]
0000000002e4f9ec  cab9d497  bl       #0x237e114
0000000002e4f9f0  4b000014  b        #0x2e4fb1c
0000000002e4f9f4  a8024039  ldrb     w8, [x21]
0000000002e4f9f8  68000034  cbz      w8, #0x2e4fa04
0000000002e4f9fc  600240f9  ldr      x0, [x19]
0000000002e4fa00  78e8d597  bl       #0x23c9be0
0000000002e4fa04  680240f9  ldr      x8, [x19]
0000000002e4fa08  e00313aa  mov      x0, x19
0000000002e4fa0c  094144f9  ldr      x9, [x8, #0x880]
0000000002e4fa10  014544f9  ldr      x1, [x8, #0x888]
0000000002e4fa14  20013fd6  blr      x9
0000000002e4fa18  a0110036  tbz      w0, #0, #0x2e4fc4c
0000000002e4fa1c  60065c2d  ldp      s0, s1, [x19, #0xe0]
0000000002e4fa20  742e41f9  ldr      x20, [x19, #0x258]
0000000002e4fa24  02e4006f  movi     v2.2d, #0000000000000000
0000000002e4fa28  e0c30091  add      x0, sp, #0x30
0000000002e4fa2c  e1031faa  mov      x1, xzr
0000000002e4fa30  ff2b00f9  str      xzr, [sp, #0x50]
0000000002e4fa34  e28b01ad  stp      q2, q2, [sp, #0x30]
0000000002e4fa38  c9dbe097  bl       #0x268695c ; Torappu.Battle.FixedPosition..ctor
0000000002e4fa3c  e08741ad  ldp      q0, q1, [sp, #0x30]
0000000002e4fa40  e82b40f9  ldr      x8, [sp, #0x50]
0000000002e4fa44  c00240f9  ldr      x0, [x22]
0000000002e4fa48  e1030091  mov      x1, sp
0000000002e4fa4c  e00700ad  stp      q0, q1, [sp]
0000000002e4fa50  e81300f9  str      x8, [sp, #0x20]
0000000002e4fa54  05bad497  bl       #0x237e268
0000000002e4fa58  a8024039  ldrb     w8, [x21]
0000000002e4fa5c  f50300aa  mov      x21, x0
0000000002e4fa60  68000034  cbz      w8, #0x2e4fa6c
0000000002e4fa64  600240f9  ldr      x0, [x19]
0000000002e4fa68  5ee8d597  bl       #0x23c9be0
0000000002e4fa6c  680240f9  ldr      x8, [x19]
0000000002e4fa70  e2830191  add      x2, sp, #0x60
0000000002e4fa74  e00313aa  mov      x0, x19
0000000002e4fa78  e10315aa  mov      x1, x21
0000000002e4fa7c  094944f9  ldr      x9, [x8, #0x890]
0000000002e4fa80  034d44f9  ldr      x3, [x8, #0x898]
0000000002e4fa84  20013fd6  blr      x9
0000000002e4fa88  010340f9  ldr      x1, [x24]
0000000002e4fa8c  c09a3295  bl       #0x7af658c
0000000002e4fa90  340f00b4  cbz      x20, #0x2e4fc74
0000000002e4fa94  891e40b9  ldr      w9, [x20, #0x1c]
0000000002e4fa98  880a40f9  ldr      x8, [x20, #0x10]
0000000002e4fa9c  fa0240f9  ldr      x26, [x23]
0000000002e4faa0  29050011  add      w9, w9, #1
0000000002e4faa4  891e00b9  str      w9, [x20, #0x1c]
0000000002e4faa8  680e00b4  cbz      x8, #0x2e4fc74
0000000002e4faac  891a80b9  ldrsw    x9, [x20, #0x18]
0000000002e4fab0  0a1940b9  ldr      w10, [x8, #0x18]
0000000002e4fab4  f60300aa  mov      x22, x0
0000000002e4fab8  f50301aa  mov      x21, x1
0000000002e4fabc  3f010a6b  cmp      w9, w10
0000000002e4fac0  82040054  b.hs     #0x2e4fb50
0000000002e4fac4  2a050011  add      w10, w9, #1
0000000002e4fac8  0011098b  add      x0, x8, x9, lsl #4
0000000002e4facc  8a1a00b9  str      w10, [x20, #0x18]
0000000002e4fad0  160c02f8  str      x22, [x0, #0x20]!
0000000002e4fad4  e1031faa  mov      x1, xzr
0000000002e4fad8  150400f9  str      x21, [x0, #8]
0000000002e4fadc  8eb9d497  bl       #0x237e114
0000000002e4fae0  2a000014  b        #0x2e4fb88
0000000002e4fae4  481340f9  ldr      x8, [x26, #0x20]
0000000002e4fae8  086140f9  ldr      x8, [x8, #0xc0]
0000000002e4faec  032d40f9  ldr      x3, [x8, #0x58]
0000000002e4faf0  681040f9  ldr      x8, [x3, #0x20]
0000000002e4faf4  c80000b5  cbnz     x8, #0x2e4fb0c
0000000002e4faf8  680040f9  ldr      x8, [x3]
0000000002e4fafc  00013fd6  blr      x8
0000000002e4fb00  481340f9  ldr      x8, [x26, #0x20]
0000000002e4fb04  086140f9  ldr      x8, [x8, #0xc0]
0000000002e4fb08  032d40f9  ldr      x3, [x8, #0x58]
0000000002e4fb0c  e00314aa  mov      x0, x20
0000000002e4fb10  e10316aa  mov      x1, x22
0000000002e4fb14  e20315aa  mov      x2, x21
0000000002e4fb18  377d0395  bl       #0x6f2eff4
0000000002e4fb1c  200340f9  ldr      x0, [x25]
0000000002e4fb20  f44740f9  ldr      x20, [sp, #0x88]
0000000002e4fb24  08e040b9  ldr      w8, [x0, #0xe0]
0000000002e4fb28  48000035  cbnz     w8, #0x2e4fb30
0000000002e4fb2c  cdb9d497  bl       #0x237e260
0000000002e4fb30  e00314aa  mov      x0, x20
0000000002e4fb34  e1031faa  mov      x1, xzr
0000000002e4fb38  e2031faa  mov      x2, xzr
0000000002e4fb3c  6742a595  bl       #0x97a04d8
0000000002e4fb40  60080036  tbz      w0, #0, #0x2e4fc4c
0000000002e4fb44  732e41f9  ldr      x19, [x19, #0x258]
0000000002e4fb48  e04740f9  ldr      x0, [sp, #0x88]
0000000002e4fb4c  1b000014  b        #0x2e4fbb8
0000000002e4fb50  481340f9  ldr      x8, [x26, #0x20]
0000000002e4fb54  086140f9  ldr      x8, [x8, #0xc0]
0000000002e4fb58  032d40f9  ldr      x3, [x8, #0x58]
0000000002e4fb5c  681040f9  ldr      x8, [x3, #0x20]
0000000002e4fb60  c80000b5  cbnz     x8, #0x2e4fb78
0000000002e4fb64  680040f9  ldr      x8, [x3]
0000000002e4fb68  00013fd6  blr      x8
0000000002e4fb6c  481340f9  ldr      x8, [x26, #0x20]
0000000002e4fb70  086140f9  ldr      x8, [x8, #0xc0]
0000000002e4fb74  032d40f9  ldr      x3, [x8, #0x58]
0000000002e4fb78  e00314aa  mov      x0, x20
0000000002e4fb7c  e10316aa  mov      x1, x22
0000000002e4fb80  e20315aa  mov      x2, x21
0000000002e4fb84  1c7d0395  bl       #0x6f2eff4
0000000002e4fb88  200340f9  ldr      x0, [x25]
0000000002e4fb8c  f43340f9  ldr      x20, [sp, #0x60]
0000000002e4fb90  08e040b9  ldr      w8, [x0, #0xe0]
0000000002e4fb94  48000035  cbnz     w8, #0x2e4fb9c
0000000002e4fb98  b2b9d497  bl       #0x237e260
0000000002e4fb9c  e00314aa  mov      x0, x20
0000000002e4fba0  e1031faa  mov      x1, xzr
0000000002e4fba4  e2031faa  mov      x2, xzr
0000000002e4fba8  4c42a595  bl       #0x97a04d8
0000000002e4fbac  00050036  tbz      w0, #0, #0x2e4fc4c
0000000002e4fbb0  732e41f9  ldr      x19, [x19, #0x258]
0000000002e4fbb4  e03340f9  ldr      x0, [sp, #0x60]
0000000002e4fbb8  010340f9  ldr      x1, [x24]
0000000002e4fbbc  749a3295  bl       #0x7af658c
0000000002e4fbc0  b30500b4  cbz      x19, #0x2e4fc74
0000000002e4fbc4  691e40b9  ldr      w9, [x19, #0x1c]
0000000002e4fbc8  680a40f9  ldr      x8, [x19, #0x10]
0000000002e4fbcc  f60240f9  ldr      x22, [x23]
0000000002e4fbd0  29050011  add      w9, w9, #1
0000000002e4fbd4  691e00b9  str      w9, [x19, #0x1c]
0000000002e4fbd8  e80400b4  cbz      x8, #0x2e4fc74
0000000002e4fbdc  691a80b9  ldrsw    x9, [x19, #0x18]
0000000002e4fbe0  0a1940b9  ldr      w10, [x8, #0x18]
0000000002e4fbe4  f50300aa  mov      x21, x0
0000000002e4fbe8  f40301aa  mov      x20, x1
0000000002e4fbec  3f010a6b  cmp      w9, w10
0000000002e4fbf0  22010054  b.hs     #0x2e4fc14
0000000002e4fbf4  2a050011  add      w10, w9, #1
0000000002e4fbf8  0011098b  add      x0, x8, x9, lsl #4
0000000002e4fbfc  6a1a00b9  str      w10, [x19, #0x18]
0000000002e4fc00  150c02f8  str      x21, [x0, #0x20]!
0000000002e4fc04  e1031faa  mov      x1, xzr
0000000002e4fc08  140400f9  str      x20, [x0, #8]
0000000002e4fc0c  42b9d497  bl       #0x237e114
0000000002e4fc10  0f000014  b        #0x2e4fc4c
0000000002e4fc14  c81240f9  ldr      x8, [x22, #0x20]
0000000002e4fc18  086140f9  ldr      x8, [x8, #0xc0]
0000000002e4fc1c  032d40f9  ldr      x3, [x8, #0x58]
0000000002e4fc20  681040f9  ldr      x8, [x3, #0x20]
0000000002e4fc24  c80000b5  cbnz     x8, #0x2e4fc3c
0000000002e4fc28  680040f9  ldr      x8, [x3]
0000000002e4fc2c  00013fd6  blr      x8
0000000002e4fc30  c81240f9  ldr      x8, [x22, #0x20]
0000000002e4fc34  086140f9  ldr      x8, [x8, #0xc0]
0000000002e4fc38  032d40f9  ldr      x3, [x8, #0x58]
0000000002e4fc3c  e00313aa  mov      x0, x19
0000000002e4fc40  e10315aa  mov      x1, x21
0000000002e4fc44  e20314aa  mov      x2, x20
0000000002e4fc48  eb7c0395  bl       #0x6f2eff4
0000000002e4fc4c  e0031f2a  mov      w0, wzr
0000000002e4fc50  f37b4ca9  ldp      x19, x30, [sp, #0xc0]
0000000002e4fc54  f5534ba9  ldp      x21, x20, [sp, #0xb0]
0000000002e4fc58  f75b4aa9  ldp      x23, x22, [sp, #0xa0]
0000000002e4fc5c  f96349a9  ldp      x25, x24, [sp, #0x90]
0000000002e4fc60  fa4340f9  ldr      x26, [sp, #0x80]
0000000002e4fc64  e923476d  ldp      d9, d8, [sp, #0x70]
0000000002e4fc68  00000012  and      w0, w0, #1
0000000002e4fc6c  ff430391  add      sp, sp, #0xd0
0000000002e4fc70  c0035fd6  ret      
0000000002e4fc74  84b9d497  bl       #0x237e284
