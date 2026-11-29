; candidate: Torappu.Battle.UnitMode._SetAbilityDataAndAttachIfNeed
; image=Assembly-CSharp.dll metadata_id=77840 token=0x6013011
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002a5a104  ffc302d1  sub      sp, sp, #0xb0
0000000002a5a108  e83300fd  str      d8, [sp, #0x60]
0000000002a5a10c  f96307a9  stp      x25, x24, [sp, #0x70]
0000000002a5a110  f75b08a9  stp      x23, x22, [sp, #0x80]
0000000002a5a114  f55309a9  stp      x21, x20, [sp, #0x90]
0000000002a5a118  f37b0aa9  stp      x19, x30, [sp, #0xa0]
0000000002a5a11c  b72105b0  adrp     x23, #0xce8f000
0000000002a5a120  19df0490  adrp     x25, #0xc63a000
0000000002a5a124  e8a66a39  ldrb     w8, [x23, #0xaa9]
0000000002a5a128  390b46f9  ldr      x25, [x25, #0xc10]
0000000002a5a12c  f503032a  mov      w21, w3
0000000002a5a130  081ca04e  mov      v8.16b, v0.16b
0000000002a5a134  f60302aa  mov      x22, x2
0000000002a5a138  f30301aa  mov      x19, x1
0000000002a5a13c  f40300aa  mov      x20, x0
0000000002a5a140  88010037  tbnz     w8, #0, #0x2a5a170
0000000002a5a144  00df0490  adrp     x0, #0xc63a000
0000000002a5a148  000846f9  ldr      x0, [x0, #0xc10]
0000000002a5a14c  0590e497  bl       #0x237e160
0000000002a5a150  60df04f0  adrp     x0, #0xc649000
0000000002a5a154  00ac44f9  ldr      x0, [x0, #0x958]
0000000002a5a158  0290e497  bl       #0x237e160
0000000002a5a15c  60de04f0  adrp     x0, #0xc629000
0000000002a5a160  000445f9  ldr      x0, [x0, #0xa08]
0000000002a5a164  ff8fe497  bl       #0x237e160
0000000002a5a168  28008052  mov      w8, #1
0000000002a5a16c  e8a62a39  strb     w8, [x23, #0xaa9]
0000000002a5a170  f8030191  add      x24, sp, #0x40
0000000002a5a174  e0030191  add      x0, sp, #0x40
0000000002a5a178  e10316aa  mov      x1, x22
0000000002a5a17c  ff7f05a9  stp      xzr, xzr, [sp, #0x50]
0000000002a5a180  17230091  add      x23, x24, #8
0000000002a5a184  f67f04a9  stp      x22, xzr, [sp, #0x40]
0000000002a5a188  e38fe497  bl       #0x237e114
0000000002a5a18c  280340f9  ldr      x8, [x25]
0000000002a5a190  e00317aa  mov      x0, x23
0000000002a5a194  085d40f9  ldr      x8, [x8, #0xb8]
0000000002a5a198  010140f9  ldr      x1, [x8]
0000000002a5a19c  e12700f9  str      x1, [sp, #0x48]
0000000002a5a1a0  dd8fe497  bl       #0x237e114
0000000002a5a1a4  960600b4  cbz      x22, #0x2a5a274
0000000002a5a1a8  68de04f0  adrp     x8, #0xc629000
0000000002a5a1ac  080545f9  ldr      x8, [x8, #0xa08]
0000000002a5a1b0  825240f9  ldr      x2, [x20, #0xa0]
0000000002a5a1b4  77df04f0  adrp     x23, #0xc649000
0000000002a5a1b8  23008052  mov      w3, #1
0000000002a5a1bc  010140f9  ldr      x1, [x8]
0000000002a5a1c0  f7ae44f9  ldr      x23, [x23, #0x958]
0000000002a5a1c4  e00316aa  mov      x0, x22
0000000002a5a1c8  e4031faa  mov      x4, xzr
0000000002a5a1cc  ac6a5e94  bl       #0x41f4c7c ; Torappu.Blackboard.GetStringOrDefault
0000000002a5a1d0  e10300aa  mov      x1, x0
0000000002a5a1d4  00430091  add      x0, x24, #0x10
0000000002a5a1d8  e12b00f9  str      x1, [sp, #0x50]
0000000002a5a1dc  ce8fe497  bl       #0x237e114
0000000002a5a1e0  e10240f9  ldr      x1, [x23]
0000000002a5a1e4  22008052  mov      w2, #1
0000000002a5a1e8  e00316aa  mov      x0, x22
0000000002a5a1ec  001da84e  mov      v0.16b, v8.16b
0000000002a5a1f0  e3031faa  mov      x3, xzr
0000000002a5a1f4  f7695e94  bl       #0x41f49d0 ; Torappu.Blackboard.GetFloatOrDefault
0000000002a5a1f8  88008052  mov      w8, #4
0000000002a5a1fc  e05b00bd  str      s0, [sp, #0x58]
0000000002a5a200  e85f00b9  str      w8, [sp, #0x5c]
0000000002a5a204  e10342ad  ldp      q1, q0, [sp, #0x40]
0000000002a5a208  815640f9  ldr      x1, [x20, #0xa8]
0000000002a5a20c  e10301ad  stp      q1, q0, [sp, #0x20]
0000000002a5a210  330300b4  cbz      x19, #0x2a5a274
0000000002a5a214  e00741ad  ldp      q0, q1, [sp, #0x20]
0000000002a5a218  e2030091  mov      x2, sp
0000000002a5a21c  e00313aa  mov      x0, x19
0000000002a5a220  e3031faa  mov      x3, xzr
0000000002a5a224  e00700ad  stp      q0, q1, [sp]
0000000002a5a228  11d9eb97  bl       #0x255066c ; Torappu.Battle.Ability.SetData
0000000002a5a22c  75010036  tbz      w21, #0, #0x2a5a258
0000000002a5a230  805640f9  ldr      x0, [x20, #0xa8]
0000000002a5a234  000200b4  cbz      x0, #0x2a5a274
0000000002a5a238  d0b8ff97  bl       #0x2a48578 ; Torappu.Battle.Unit.get_currentModeIndex
0000000002a5a23c  88b240b9  ldr      w8, [x20, #0xb0]
0000000002a5a240  1f00086b  cmp      w0, w8
0000000002a5a244  a1000054  b.ne     #0x2a5a258
0000000002a5a248  815640f9  ldr      x1, [x20, #0xa8]
0000000002a5a24c  e00313aa  mov      x0, x19
0000000002a5a250  e2031faa  mov      x2, xzr
0000000002a5a254  82daeb97  bl       #0x2550c5c ; Torappu.Battle.Ability.Attach
0000000002a5a258  f37b4aa9  ldp      x19, x30, [sp, #0xa0]
0000000002a5a25c  f55349a9  ldp      x21, x20, [sp, #0x90]
0000000002a5a260  f75b48a9  ldp      x23, x22, [sp, #0x80]
0000000002a5a264  f96347a9  ldp      x25, x24, [sp, #0x70]
0000000002a5a268  e83340fd  ldr      d8, [sp, #0x60]
0000000002a5a26c  ffc30291  add      sp, sp, #0xb0
0000000002a5a270  c0035fd6  ret      
0000000002a5a274  0490e497  bl       #0x237e284
