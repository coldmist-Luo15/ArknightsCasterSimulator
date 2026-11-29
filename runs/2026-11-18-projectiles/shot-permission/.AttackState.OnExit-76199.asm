; candidate: .AttackState.OnExit
; image=Assembly-CSharp.dll metadata_id=76199 token=0x60129a8
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000029fa7ac  f80f1cf8  str      x24, [sp, #-0x40]!
00000000029fa7b0  f75b01a9  stp      x23, x22, [sp, #0x10]
00000000029fa7b4  f55302a9  stp      x21, x20, [sp, #0x20]
00000000029fa7b8  f37b03a9  stp      x19, x30, [sp, #0x30]
00000000029fa7bc  b52405b0  adrp     x21, #0xce8f000
00000000029fa7c0  96e304b0  adrp     x22, #0xc66b000
00000000029fa7c4  a8c65739  ldrb     w8, [x21, #0x5f1]
00000000029fa7c8  d69644f9  ldr      x22, [x22, #0x928]
00000000029fa7cc  f403012a  mov      w20, w1
00000000029fa7d0  f30300aa  mov      x19, x0
00000000029fa7d4  88010037  tbnz     w8, #0, #0x29fa804
00000000029fa7d8  80e304b0  adrp     x0, #0xc66b000
00000000029fa7dc  009444f9  ldr      x0, [x0, #0x928]
00000000029fa7e0  600ee697  bl       #0x237e160
00000000029fa7e4  20e50490  adrp     x0, #0xc69e000
00000000029fa7e8  00b042f9  ldr      x0, [x0, #0x560]
00000000029fa7ec  5d0ee697  bl       #0x237e160
00000000029fa7f0  c0e104d0  adrp     x0, #0xc634000
00000000029fa7f4  000446f9  ldr      x0, [x0, #0xc08]
00000000029fa7f8  5a0ee697  bl       #0x237e160
00000000029fa7fc  28008052  mov      w8, #1
00000000029fa800  a8c61739  strb     w8, [x21, #0x5f1]
00000000029fa804  c80240f9  ldr      x8, [x22]
00000000029fa808  085d40f9  ldr      x8, [x8, #0xb8]
00000000029fa80c  000940f9  ldr      x0, [x8, #0x10]
00000000029fa810  200100b4  cbz      x0, #0x29fa834
00000000029fa814  e10313aa  mov      x1, x19
00000000029fa818  e203142a  mov      w2, w20
00000000029fa81c  f37b43a9  ldp      x19, x30, [sp, #0x30]
00000000029fa820  f55342a9  ldp      x21, x20, [sp, #0x20]
00000000029fa824  f75b41a9  ldp      x23, x22, [sp, #0x10]
00000000029fa828  e3031faa  mov      x3, xzr
00000000029fa82c  f80744f8  ldr      x24, [sp], #0x40
00000000029fa830  48859114  b        #0x4e5bd50 ; XLua.DelegateBridge.__Gen_Delegate_Imp55
00000000029fa834  d6e104d0  adrp     x22, #0xc634000
00000000029fa838  d60646f9  ldr      x22, [x22, #0xc08]
00000000029fa83c  e00313aa  mov      x0, x19
00000000029fa840  c10240f9  ldr      x1, [x22]
00000000029fa844  571f5595  bl       #0x7f425a0
00000000029fa848  200b00b4  cbz      x0, #0x29fa9ac
00000000029fa84c  f7e304b0  adrp     x23, #0xc677000
00000000029fa850  f76a43f9  ldr      x23, [x23, #0x6d0]
00000000029fa854  38e50490  adrp     x24, #0xc69e000
00000000029fa858  f40300aa  mov      x20, x0
00000000029fa85c  e8024039  ldrb     w8, [x23]
00000000029fa860  18b342f9  ldr      x24, [x24, #0x560]
00000000029fa864  68000034  cbz      w8, #0x29fa870
00000000029fa868  800240f9  ldr      x0, [x20]
00000000029fa86c  dd3ce797  bl       #0x23c9be0
00000000029fa870  880240f9  ldr      x8, [x20]
00000000029fa874  e00314aa  mov      x0, x20
00000000029fa878  095145f9  ldr      x9, [x8, #0xaa0]
00000000029fa87c  015545f9  ldr      x1, [x8, #0xaa8]
00000000029fa880  20013fd6  blr      x9
00000000029fa884  080340f9  ldr      x8, [x24]
00000000029fa888  f40300aa  mov      x20, x0
00000000029fa88c  09e140b9  ldr      w9, [x8, #0xe0]
00000000029fa890  69000035  cbnz     w9, #0x29fa89c
00000000029fa894  e00308aa  mov      x0, x8
00000000029fa898  720ee697  bl       #0x237e260
00000000029fa89c  e00314aa  mov      x0, x20
00000000029fa8a0  e1031faa  mov      x1, xzr
00000000029fa8a4  e2031faa  mov      x2, xzr
00000000029fa8a8  0c97b695  bl       #0x97a04d8
00000000029fa8ac  60010036  tbz      w0, #0, #0x29fa8d8
00000000029fa8b0  f40700b4  cbz      x20, #0x29fa9ac
00000000029fa8b4  e8024039  ldrb     w8, [x23]
00000000029fa8b8  68000034  cbz      w8, #0x29fa8c4
00000000029fa8bc  800240f9  ldr      x0, [x20]
00000000029fa8c0  c83ce797  bl       #0x23c9be0
00000000029fa8c4  880240f9  ldr      x8, [x20]
00000000029fa8c8  e00314aa  mov      x0, x20
00000000029fa8cc  09c141f9  ldr      x9, [x8, #0x380]
00000000029fa8d0  01c541f9  ldr      x1, [x8, #0x388]
00000000029fa8d4  20013fd6  blr      x9
00000000029fa8d8  c10240f9  ldr      x1, [x22]
00000000029fa8dc  e00313aa  mov      x0, x19
00000000029fa8e0  301f5595  bl       #0x7f425a0
00000000029fa8e4  400600b4  cbz      x0, #0x29fa9ac
00000000029fa8e8  e1031faa  mov      x1, xzr
00000000029fa8ec  e8eefe97  bl       #0x29b648c ; Torappu.Battle.Character.get_hasReplacement
00000000029fa8f0  a0040036  tbz      w0, #0, #0x29fa984
00000000029fa8f4  c10240f9  ldr      x1, [x22]
00000000029fa8f8  e00313aa  mov      x0, x19
00000000029fa8fc  291f5595  bl       #0x7f425a0
00000000029fa900  600500b4  cbz      x0, #0x29fa9ac
00000000029fa904  e1031faa  mov      x1, xzr
00000000029fa908  f8e3fe97  bl       #0x29b38e8 ; Torappu.Battle.Character.get_rawAttackWithoutReplacement
00000000029fa90c  080340f9  ldr      x8, [x24]
00000000029fa910  f50300aa  mov      x21, x0
00000000029fa914  09e140b9  ldr      w9, [x8, #0xe0]
00000000029fa918  69000035  cbnz     w9, #0x29fa924
00000000029fa91c  e00308aa  mov      x0, x8
00000000029fa920  500ee697  bl       #0x237e260
00000000029fa924  e00315aa  mov      x0, x21
00000000029fa928  e1031faa  mov      x1, xzr
00000000029fa92c  e2031faa  mov      x2, xzr
00000000029fa930  ea96b695  bl       #0x97a04d8
00000000029fa934  80020036  tbz      w0, #0, #0x29fa984
00000000029fa938  000340f9  ldr      x0, [x24]
00000000029fa93c  08e040b9  ldr      w8, [x0, #0xe0]
00000000029fa940  48000035  cbnz     w8, #0x29fa948
00000000029fa944  470ee697  bl       #0x237e260
00000000029fa948  e00315aa  mov      x0, x21
00000000029fa94c  e10314aa  mov      x1, x20
00000000029fa950  e2031faa  mov      x2, xzr
00000000029fa954  e196b695  bl       #0x97a04d8
00000000029fa958  60010036  tbz      w0, #0, #0x29fa984
00000000029fa95c  950200b4  cbz      x21, #0x29fa9ac
00000000029fa960  e8024039  ldrb     w8, [x23]
00000000029fa964  68000034  cbz      w8, #0x29fa970
00000000029fa968  a00240f9  ldr      x0, [x21]
00000000029fa96c  9d3ce797  bl       #0x23c9be0
00000000029fa970  a80240f9  ldr      x8, [x21]
00000000029fa974  e00315aa  mov      x0, x21
00000000029fa978  09c141f9  ldr      x9, [x8, #0x380]
00000000029fa97c  01c541f9  ldr      x1, [x8, #0x388]
00000000029fa980  20013fd6  blr      x9
00000000029fa984  c10240f9  ldr      x1, [x22]
00000000029fa988  e00313aa  mov      x0, x19
00000000029fa98c  051f5595  bl       #0x7f425a0
00000000029fa990  e00000b4  cbz      x0, #0x29fa9ac
00000000029fa994  f37b43a9  ldp      x19, x30, [sp, #0x30]
00000000029fa998  f55342a9  ldp      x21, x20, [sp, #0x20]
00000000029fa99c  f75b41a9  ldp      x23, x22, [sp, #0x10]
00000000029fa9a0  e1031faa  mov      x1, xzr
00000000029fa9a4  f80744f8  ldr      x24, [sp], #0x40
00000000029fa9a8  2f600114  b        #0x2a52a64 ; Torappu.Battle.Unit.OnFinishAttack
00000000029fa9ac  360ee697  bl       #0x237e284
