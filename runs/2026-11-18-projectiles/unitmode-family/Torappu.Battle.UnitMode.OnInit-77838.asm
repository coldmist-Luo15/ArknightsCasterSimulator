; candidate: Torappu.Battle.UnitMode.OnInit
; image=Assembly-CSharp.dll metadata_id=77838 token=0x601300f
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002a4ec54  ffc304d1  sub      sp, sp, #0x130
0000000002a4ec58  e9230c6d  stp      d9, d8, [sp, #0xc0]
0000000002a4ec5c  fc6f0da9  stp      x28, x27, [sp, #0xd0]
0000000002a4ec60  fa670ea9  stp      x26, x25, [sp, #0xe0]
0000000002a4ec64  f85f0fa9  stp      x24, x23, [sp, #0xf0]
0000000002a4ec68  f65710a9  stp      x22, x21, [sp, #0x100]
0000000002a4ec6c  f44f11a9  stp      x20, x19, [sp, #0x110]
0000000002a4ec70  fd7b12a9  stp      x29, x30, [sp, #0x120]
0000000002a4ec74  142205b0  adrp     x20, #0xce8f000
0000000002a4ec78  889e6a39  ldrb     w8, [x20, #0xaa7]
0000000002a4ec7c  f30300aa  mov      x19, x0
0000000002a4ec80  28040037  tbnz     w8, #0, #0x2a4ed04
0000000002a4ec84  40df04f0  adrp     x0, #0xc639000
0000000002a4ec88  009c44f9  ldr      x0, [x0, #0x938]
0000000002a4ec8c  35bde497  bl       #0x237e160
0000000002a4ec90  20e20490  adrp     x0, #0xc692000
0000000002a4ec94  007445f9  ldr      x0, [x0, #0xae8]
0000000002a4ec98  32bde497  bl       #0x237e160
0000000002a4ec9c  e0dd0490  adrp     x0, #0xc60a000
0000000002a4eca0  006043f9  ldr      x0, [x0, #0x6c0]
0000000002a4eca4  2fbde497  bl       #0x237e160
0000000002a4eca8  a0e204b0  adrp     x0, #0xc6a3000
0000000002a4ecac  00d845f9  ldr      x0, [x0, #0xbb0]
0000000002a4ecb0  2cbde497  bl       #0x237e160
0000000002a4ecb4  80e20490  adrp     x0, #0xc69e000
0000000002a4ecb8  00b042f9  ldr      x0, [x0, #0x560]
0000000002a4ecbc  29bde497  bl       #0x237e160
0000000002a4ecc0  60df0490  adrp     x0, #0xc63a000
0000000002a4ecc4  000846f9  ldr      x0, [x0, #0xc10]
0000000002a4ecc8  26bde497  bl       #0x237e160
0000000002a4eccc  a0e70490  adrp     x0, #0xc742000
0000000002a4ecd0  004046f9  ldr      x0, [x0, #0xc80]
0000000002a4ecd4  23bde497  bl       #0x237e160
0000000002a4ecd8  c0e70490  adrp     x0, #0xc746000
0000000002a4ecdc  00b046f9  ldr      x0, [x0, #0xd60]
0000000002a4ece0  20bde497  bl       #0x237e160
0000000002a4ece4  20dd04d0  adrp     x0, #0xc5f4000
0000000002a4ece8  009847f9  ldr      x0, [x0, #0xf30]
0000000002a4ecec  1dbde497  bl       #0x237e160
0000000002a4ecf0  20e204f0  adrp     x0, #0xc695000
0000000002a4ecf4  00f443f9  ldr      x0, [x0, #0x7e8]
0000000002a4ecf8  1abde497  bl       #0x237e160
0000000002a4ecfc  28008052  mov      w8, #1
0000000002a4ed00  889e2a39  strb     w8, [x20, #0xaa7]
0000000002a4ed04  00e4006f  movi     v0.2d, #0000000000000000
0000000002a4ed08  ffbf00b9  str      wzr, [sp, #0xbc]
0000000002a4ed0c  e08304ad  stp      q0, q0, [sp, #0x90]
0000000002a4ed10  745640f9  ldr      x20, [x19, #0xa8]
0000000002a4ed14  143000b4  cbz      x20, #0x2a4f314
0000000002a4ed18  48e104b0  adrp     x8, #0xc677000
0000000002a4ed1c  086943f9  ldr      x8, [x8, #0x6d0]
0000000002a4ed20  08014039  ldrb     w8, [x8]
0000000002a4ed24  68000034  cbz      w8, #0x2a4ed30
0000000002a4ed28  800240f9  ldr      x0, [x20]
0000000002a4ed2c  adebe597  bl       #0x23c9be0
0000000002a4ed30  880240f9  ldr      x8, [x20]
0000000002a4ed34  e00314aa  mov      x0, x20
0000000002a4ed38  e10313aa  mov      x1, x19
0000000002a4ed3c  091946f9  ldr      x9, [x8, #0xc30]
0000000002a4ed40  021d46f9  ldr      x2, [x8, #0xc38]
0000000002a4ed44  20013fd6  blr      x9
0000000002a4ed48  755640f9  ldr      x21, [x19, #0xa8]
0000000002a4ed4c  7fc200b9  str      wzr, [x19, #0xc0]
0000000002a4ed50  352e00b4  cbz      x21, #0x2a4f314
0000000002a4ed54  48e104b0  adrp     x8, #0xc677000
0000000002a4ed58  086943f9  ldr      x8, [x8, #0x6d0]
0000000002a4ed5c  f40300aa  mov      x20, x0
0000000002a4ed60  08014039  ldrb     w8, [x8]
0000000002a4ed64  68000034  cbz      w8, #0x2a4ed70
0000000002a4ed68  a00240f9  ldr      x0, [x21]
0000000002a4ed6c  9debe597  bl       #0x23c9be0
0000000002a4ed70  a80240f9  ldr      x8, [x21]
0000000002a4ed74  e00315aa  mov      x0, x21
0000000002a4ed78  e10313aa  mov      x1, x19
0000000002a4ed7c  094146f9  ldr      x9, [x8, #0xc80]
0000000002a4ed80  024546f9  ldr      x2, [x8, #0xc88]
0000000002a4ed84  20013fd6  blr      x9
0000000002a4ed88  081ca04e  mov      v8.16b, v0.16b
0000000002a4ed8c  f40100b4  cbz      x20, #0x2a4edc8
0000000002a4ed90  28dd04d0  adrp     x8, #0xc5f4000
0000000002a4ed94  089947f9  ldr      x8, [x8, #0xf30]
0000000002a4ed98  e2f30291  add      x2, sp, #0xbc
0000000002a4ed9c  e00314aa  mov      x0, x20
0000000002a4eda0  e3031faa  mov      x3, xzr
0000000002a4eda4  010140f9  ldr      x1, [x8]
0000000002a4eda8  da955e94  bl       #0x41f4510 ; Torappu.Blackboard.TryGetFloat
0000000002a4edac  e0000036  tbz      w0, #0, #0x2a4edc8
0000000002a4edb0  e0bf40bd  ldr      s0, [sp, #0xbc]
0000000002a4edb4  0821201e  fcmp     s8, #0.0
0000000002a4edb8  65000054  b.pl     #0x2a4edc4
0000000002a4edbc  081ca04e  mov      v8.16b, v0.16b
0000000002a4edc0  02000014  b        #0x2a4edc8
0000000002a4edc4  0809201e  fmul     s8, s8, s0
0000000002a4edc8  755640f9  ldr      x21, [x19, #0xa8]
0000000002a4edcc  552a00b4  cbz      x21, #0x2a4f314
0000000002a4edd0  48e104b0  adrp     x8, #0xc677000
0000000002a4edd4  086943f9  ldr      x8, [x8, #0x6d0]
0000000002a4edd8  08014039  ldrb     w8, [x8]
0000000002a4eddc  68000034  cbz      w8, #0x2a4ede8
0000000002a4ede0  a00240f9  ldr      x0, [x21]
0000000002a4ede4  7febe597  bl       #0x23c9be0
0000000002a4ede8  a80240f9  ldr      x8, [x21]
0000000002a4edec  9be20490  adrp     x27, #0xc69e000
0000000002a4edf0  42008052  mov      w2, #2
0000000002a4edf4  e00315aa  mov      x0, x21
0000000002a4edf8  093946f9  ldr      x9, [x8, #0xc70]
0000000002a4edfc  033d46f9  ldr      x3, [x8, #0xc78]
0000000002a4ee00  7bb342f9  ldr      x27, [x27, #0x560]
0000000002a4ee04  e10313aa  mov      x1, x19
0000000002a4ee08  20013fd6  blr      x9
0000000002a4ee0c  e10300aa  mov      x1, x0
0000000002a4ee10  e00313aa  mov      x0, x19
0000000002a4ee14  010c0af8  str      x1, [x0, #0xa0]!
0000000002a4ee18  bfbce497  bl       #0x237e114
0000000002a4ee1c  091da84e  mov      v9.16b, v8.16b
0000000002a4ee20  540100b4  cbz      x20, #0x2a4ee48
0000000002a4ee24  c8e70490  adrp     x8, #0xc746000
0000000002a4ee28  08b146f9  ldr      x8, [x8, #0xd60]
0000000002a4ee2c  e00314aa  mov      x0, x20
0000000002a4ee30  001da84e  mov      v0.16b, v8.16b
0000000002a4ee34  e2031f2a  mov      w2, wzr
0000000002a4ee38  010140f9  ldr      x1, [x8]
0000000002a4ee3c  e3031faa  mov      x3, xzr
0000000002a4ee40  e4965e94  bl       #0x41f49d0 ; Torappu.Blackboard.GetFloatOrDefault
0000000002a4ee44  091ca04e  mov      v9.16b, v0.16b
0000000002a4ee48  600340f9  ldr      x0, [x27]
0000000002a4ee4c  751e40f9  ldr      x21, [x19, #0x38]
0000000002a4ee50  08e040b9  ldr      w8, [x0, #0xe0]
0000000002a4ee54  48000035  cbnz     w8, #0x2a4ee5c
0000000002a4ee58  02bde497  bl       #0x237e260
0000000002a4ee5c  e00315aa  mov      x0, x21
0000000002a4ee60  e1031faa  mov      x1, xzr
0000000002a4ee64  e2031faa  mov      x2, xzr
0000000002a4ee68  9c45b595  bl       #0x97a04d8
0000000002a4ee6c  00080036  tbz      w0, #0, #0x2a4ef6c
0000000002a4ee70  751e40f9  ldr      x21, [x19, #0x38]
0000000002a4ee74  765640f9  ldr      x22, [x19, #0xa8]
0000000002a4ee78  e0430291  add      x0, sp, #0x90
0000000002a4ee7c  e10314aa  mov      x1, x20
0000000002a4ee80  ff7f0aa9  stp      xzr, xzr, [sp, #0xa0]
0000000002a4ee84  f47f09a9  stp      x20, xzr, [sp, #0x90]
0000000002a4ee88  a3bce497  bl       #0x237e114
0000000002a4ee8c  605640f9  ldr      x0, [x19, #0xa8]
0000000002a4ee90  202400b4  cbz      x0, #0x2a4f314
0000000002a4ee94  e1031faa  mov      x1, xzr
0000000002a4ee98  4d69f097  bl       #0x26693cc ; Torappu.Battle.Entity.get_id
0000000002a4ee9c  685640f9  ldr      x8, [x19, #0xa8]
0000000002a4eea0  a82300b4  cbz      x8, #0x2a4f314
0000000002a4eea4  38e204f0  adrp     x24, #0xc695000
0000000002a4eea8  18f743f9  ldr      x24, [x24, #0x7e8]
0000000002a4eeac  f70300aa  mov      x23, x0
0000000002a4eeb0  e00308aa  mov      x0, x8
0000000002a4eeb4  e1031faa  mov      x1, xzr
0000000002a4eeb8  8869f097  bl       #0x26694d8 ; Torappu.Battle.Entity.get_tmplId
0000000002a4eebc  64b240b9  ldr      w4, [x19, #0xb0]
0000000002a4eec0  030340f9  ldr      x3, [x24]
0000000002a4eec4  e20300aa  mov      x2, x0
0000000002a4eec8  e00313aa  mov      x0, x19
0000000002a4eecc  e10317aa  mov      x1, x23
0000000002a4eed0  cffdff97  bl       #0x2a4e60c ; Torappu.Battle.UnitMode.GenerateSignalId
0000000002a4eed4  f7430291  add      x23, sp, #0x90
0000000002a4eed8  e10300aa  mov      x1, x0
0000000002a4eedc  e0027db2  orr      x0, x23, #8
0000000002a4eee0  e14f00f9  str      x1, [sp, #0x98]
0000000002a4eee4  8cbce497  bl       #0x237e114
0000000002a4eee8  615240f9  ldr      x1, [x19, #0xa0]
0000000002a4eeec  e0420091  add      x0, x23, #0x10
0000000002a4eef0  e15300f9  str      x1, [sp, #0xa0]
0000000002a4eef4  88bce497  bl       #0x237e114
0000000002a4eef8  28008052  mov      w8, #1
0000000002a4eefc  e9ab00bd  str      s9, [sp, #0xa8]
0000000002a4ef00  e8af00b9  str      w8, [sp, #0xac]
0000000002a4ef04  e18344ad  ldp      q1, q0, [sp, #0x90]
0000000002a4ef08  e18303ad  stp      q1, q0, [sp, #0x70]
0000000002a4ef0c  552000b4  cbz      x21, #0x2a4f314
0000000002a4ef10  e08743ad  ldp      q0, q1, [sp, #0x70]
0000000002a4ef14  e2430191  add      x2, sp, #0x50
0000000002a4ef18  e00315aa  mov      x0, x21
0000000002a4ef1c  e10316aa  mov      x1, x22
0000000002a4ef20  e3031faa  mov      x3, xzr
0000000002a4ef24  e08702ad  stp      q0, q1, [sp, #0x50]
0000000002a4ef28  d105ec97  bl       #0x255066c ; Torappu.Battle.Ability.SetData
0000000002a4ef2c  751e40f9  ldr      x21, [x19, #0x38]
0000000002a4ef30  351f00b4  cbz      x21, #0x2a4f314
0000000002a4ef34  48e104b0  adrp     x8, #0xc677000
0000000002a4ef38  086943f9  ldr      x8, [x8, #0x6d0]
0000000002a4ef3c  76c240b9  ldr      w22, [x19, #0xc0]
0000000002a4ef40  08014039  ldrb     w8, [x8]
0000000002a4ef44  68000034  cbz      w8, #0x2a4ef50
0000000002a4ef48  a00240f9  ldr      x0, [x21]
0000000002a4ef4c  25ebe597  bl       #0x23c9be0
0000000002a4ef50  a80240f9  ldr      x8, [x21]
0000000002a4ef54  e00315aa  mov      x0, x21
0000000002a4ef58  095941f9  ldr      x9, [x8, #0x2b0]
0000000002a4ef5c  015d41f9  ldr      x1, [x8, #0x2b8]
0000000002a4ef60  20013fd6  blr      x9
0000000002a4ef64  0800162a  orr      w8, w0, w22
0000000002a4ef68  68c200b9  str      w8, [x19, #0xc0]
0000000002a4ef6c  600340f9  ldr      x0, [x27]
0000000002a4ef70  752240f9  ldr      x21, [x19, #0x40]
0000000002a4ef74  08e040b9  ldr      w8, [x0, #0xe0]
0000000002a4ef78  48000035  cbnz     w8, #0x2a4ef80
0000000002a4ef7c  b9bce497  bl       #0x237e260
0000000002a4ef80  e00315aa  mov      x0, x21
0000000002a4ef84  e1031faa  mov      x1, xzr
0000000002a4ef88  e2031faa  mov      x2, xzr
0000000002a4ef8c  5345b595  bl       #0x97a04d8
0000000002a4ef90  80090036  tbz      w0, #0, #0x2a4f0c0
0000000002a4ef94  752240f9  ldr      x21, [x19, #0x40]
0000000002a4ef98  765640f9  ldr      x22, [x19, #0xa8]
0000000002a4ef9c  e0430291  add      x0, sp, #0x90
0000000002a4efa0  e10314aa  mov      x1, x20
0000000002a4efa4  ff7f0aa9  stp      xzr, xzr, [sp, #0xa0]
0000000002a4efa8  f47f09a9  stp      x20, xzr, [sp, #0x90]
0000000002a4efac  5abce497  bl       #0x237e114
0000000002a4efb0  605640f9  ldr      x0, [x19, #0xa8]
0000000002a4efb4  001b00b4  cbz      x0, #0x2a4f314
0000000002a4efb8  e1031faa  mov      x1, xzr
0000000002a4efbc  0469f097  bl       #0x26693cc ; Torappu.Battle.Entity.get_id
0000000002a4efc0  685640f9  ldr      x8, [x19, #0xa8]
0000000002a4efc4  881a00b4  cbz      x8, #0x2a4f314
0000000002a4efc8  b8e70490  adrp     x24, #0xc742000
0000000002a4efcc  184346f9  ldr      x24, [x24, #0xc80]
0000000002a4efd0  f70300aa  mov      x23, x0
0000000002a4efd4  e00308aa  mov      x0, x8
0000000002a4efd8  e1031faa  mov      x1, xzr
0000000002a4efdc  3f69f097  bl       #0x26694d8 ; Torappu.Battle.Entity.get_tmplId
0000000002a4efe0  64b240b9  ldr      w4, [x19, #0xb0]
0000000002a4efe4  030340f9  ldr      x3, [x24]
0000000002a4efe8  e20300aa  mov      x2, x0
0000000002a4efec  e00313aa  mov      x0, x19
0000000002a4eff0  e10317aa  mov      x1, x23
0000000002a4eff4  86fdff97  bl       #0x2a4e60c ; Torappu.Battle.UnitMode.GenerateSignalId
0000000002a4eff8  f7430291  add      x23, sp, #0x90
0000000002a4effc  e10300aa  mov      x1, x0
0000000002a4f000  e0027db2  orr      x0, x23, #8
0000000002a4f004  e14f00f9  str      x1, [sp, #0x98]
0000000002a4f008  43bce497  bl       #0x237e114
0000000002a4f00c  615240f9  ldr      x1, [x19, #0xa0]
0000000002a4f010  e0420091  add      x0, x23, #0x10
0000000002a4f014  e15300f9  str      x1, [sp, #0xa0]
0000000002a4f018  3fbce497  bl       #0x237e114
0000000002a4f01c  e9ab00bd  str      s9, [sp, #0xa8]
0000000002a4f020  ffaf00b9  str      wzr, [sp, #0xac]
0000000002a4f024  e18344ad  ldp      q1, q0, [sp, #0x90]
0000000002a4f028  e18303ad  stp      q1, q0, [sp, #0x70]
0000000002a4f02c  551700b4  cbz      x21, #0x2a4f314
0000000002a4f030  e08743ad  ldp      q0, q1, [sp, #0x70]
0000000002a4f034  e2c30091  add      x2, sp, #0x30
0000000002a4f038  e00315aa  mov      x0, x21
0000000002a4f03c  e10316aa  mov      x1, x22
0000000002a4f040  e3031faa  mov      x3, xzr
0000000002a4f044  e08701ad  stp      q0, q1, [sp, #0x30]
0000000002a4f048  8905ec97  bl       #0x255066c ; Torappu.Battle.Ability.SetData
0000000002a4f04c  752640f9  ldr      x21, [x19, #0x48]
0000000002a4f050  351600b4  cbz      x21, #0x2a4f314
0000000002a4f054  48e10490  adrp     x8, #0xc677000
0000000002a4f058  086943f9  ldr      x8, [x8, #0x6d0]
0000000002a4f05c  08014039  ldrb     w8, [x8]
0000000002a4f060  68000034  cbz      w8, #0x2a4f06c
0000000002a4f064  a00240f9  ldr      x0, [x21]
0000000002a4f068  deeae597  bl       #0x23c9be0
0000000002a4f06c  a80240f9  ldr      x8, [x21]
0000000002a4f070  e00315aa  mov      x0, x21
0000000002a4f074  e10314aa  mov      x1, x20
0000000002a4f078  09095fa9  ldp      x9, x2, [x8, #0x1f0]
0000000002a4f07c  20013fd6  blr      x9
0000000002a4f080  752240f9  ldr      x21, [x19, #0x40]
0000000002a4f084  951400b4  cbz      x21, #0x2a4f314
0000000002a4f088  48e10490  adrp     x8, #0xc677000
0000000002a4f08c  086943f9  ldr      x8, [x8, #0x6d0]
0000000002a4f090  76c240b9  ldr      w22, [x19, #0xc0]
0000000002a4f094  08014039  ldrb     w8, [x8]
0000000002a4f098  68000034  cbz      w8, #0x2a4f0a4
0000000002a4f09c  a00240f9  ldr      x0, [x21]
0000000002a4f0a0  d0eae597  bl       #0x23c9be0
0000000002a4f0a4  a80240f9  ldr      x8, [x21]
0000000002a4f0a8  e00315aa  mov      x0, x21
0000000002a4f0ac  095941f9  ldr      x9, [x8, #0x2b0]
0000000002a4f0b0  015d41f9  ldr      x1, [x8, #0x2b8]
0000000002a4f0b4  20013fd6  blr      x9
0000000002a4f0b8  0800162a  orr      w8, w0, w22
0000000002a4f0bc  68c200b9  str      w8, [x19, #0xc0]
0000000002a4f0c0  683640f9  ldr      x8, [x19, #0x68]
0000000002a4f0c4  881200b4  cbz      x8, #0x2a4f314
0000000002a4f0c8  090d40f9  ldr      x9, [x8, #0x18]
0000000002a4f0cc  3f050071  cmp      w9, #1
0000000002a4f0d0  2b090054  b.lt     #0x2a4f1f4
0000000002a4f0d4  3a7d4092  and      x26, x9, #0xffffffff
0000000002a4f0d8  e9430291  add      x9, sp, #0x90
0000000002a4f0dc  fc031faa  mov      x28, xzr
0000000002a4f0e0  35017db2  orr      x21, x9, #8
0000000002a4f0e4  36410091  add      x22, x9, #0x10
0000000002a4f0e8  9d008052  mov      w29, #4
0000000002a4f0ec  091940b9  ldr      w9, [x8, #0x18]
0000000002a4f0f0  9f0309eb  cmp      x28, x9
0000000002a4f0f4  22110054  b.hs     #0x2a4f318
0000000002a4f0f8  600340f9  ldr      x0, [x27]
0000000002a4f0fc  080d1c8b  add      x8, x8, x28, lsl #3
0000000002a4f100  171140f9  ldr      x23, [x8, #0x20]
0000000002a4f104  09e040b9  ldr      w9, [x0, #0xe0]
0000000002a4f108  49000035  cbnz     w9, #0x2a4f110
0000000002a4f10c  55bce497  bl       #0x237e260
0000000002a4f110  e00317aa  mov      x0, x23
0000000002a4f114  e1031faa  mov      x1, xzr
0000000002a4f118  e2031faa  mov      x2, xzr
0000000002a4f11c  ef44b595  bl       #0x97a04d8
0000000002a4f120  e0050036  tbz      w0, #0, #0x2a4f1dc
0000000002a4f124  785640f9  ldr      x24, [x19, #0xa8]
0000000002a4f128  e0430291  add      x0, sp, #0x90
0000000002a4f12c  e10314aa  mov      x1, x20
0000000002a4f130  bf7e00a9  stp      xzr, xzr, [x21]
0000000002a4f134  bf0a00f9  str      xzr, [x21, #0x10]
0000000002a4f138  f44b00f9  str      x20, [sp, #0x90]
0000000002a4f13c  f6bbe497  bl       #0x237e114
0000000002a4f140  48df04f0  adrp     x8, #0xc63a000
0000000002a4f144  080946f9  ldr      x8, [x8, #0xc10]
0000000002a4f148  e00315aa  mov      x0, x21
0000000002a4f14c  080140f9  ldr      x8, [x8]
0000000002a4f150  085d40f9  ldr      x8, [x8, #0xb8]
0000000002a4f154  010140f9  ldr      x1, [x8]
0000000002a4f158  e14f00f9  str      x1, [sp, #0x98]
0000000002a4f15c  eebbe497  bl       #0x237e114
0000000002a4f160  795640f9  ldr      x25, [x19, #0xa8]
0000000002a4f164  990d00b4  cbz      x25, #0x2a4f314
0000000002a4f168  48e10490  adrp     x8, #0xc677000
0000000002a4f16c  086943f9  ldr      x8, [x8, #0x6d0]
0000000002a4f170  08014039  ldrb     w8, [x8]
0000000002a4f174  68000034  cbz      w8, #0x2a4f180
0000000002a4f178  200340f9  ldr      x0, [x25]
0000000002a4f17c  99eae597  bl       #0x23c9be0
0000000002a4f180  280340f9  ldr      x8, [x25]
0000000002a4f184  82008052  mov      w2, #4
0000000002a4f188  e00319aa  mov      x0, x25
0000000002a4f18c  e10313aa  mov      x1, x19
0000000002a4f190  093946f9  ldr      x9, [x8, #0xc70]
0000000002a4f194  033d46f9  ldr      x3, [x8, #0xc78]
0000000002a4f198  20013fd6  blr      x9
0000000002a4f19c  e10300aa  mov      x1, x0
0000000002a4f1a0  e05300f9  str      x0, [sp, #0xa0]
0000000002a4f1a4  e00316aa  mov      x0, x22
0000000002a4f1a8  dbbbe497  bl       #0x237e114
0000000002a4f1ac  e9ab00bd  str      s9, [sp, #0xa8]
0000000002a4f1b0  fdaf00b9  str      w29, [sp, #0xac]
0000000002a4f1b4  e18344ad  ldp      q1, q0, [sp, #0x90]
0000000002a4f1b8  e18303ad  stp      q1, q0, [sp, #0x70]
0000000002a4f1bc  d70a00b4  cbz      x23, #0x2a4f314
0000000002a4f1c0  e08743ad  ldp      q0, q1, [sp, #0x70]
0000000002a4f1c4  e2430091  add      x2, sp, #0x10
0000000002a4f1c8  e00317aa  mov      x0, x23
0000000002a4f1cc  e10318aa  mov      x1, x24
0000000002a4f1d0  e3031faa  mov      x3, xzr
0000000002a4f1d4  e08700ad  stp      q0, q1, [sp, #0x10]
0000000002a4f1d8  2505ec97  bl       #0x255066c ; Torappu.Battle.Ability.SetData
0000000002a4f1dc  9c070091  add      x28, x28, #1
0000000002a4f1e0  5f031ceb  cmp      x26, x28
0000000002a4f1e4  80000054  b.eq     #0x2a4f1f4
0000000002a4f1e8  683640f9  ldr      x8, [x19, #0x68]
0000000002a4f1ec  08f8ffb5  cbnz     x8, #0x2a4f0ec
0000000002a4f1f0  49000014  b        #0x2a4f314
0000000002a4f1f4  48df04d0  adrp     x8, #0xc639000
0000000002a4f1f8  089d44f9  ldr      x8, [x8, #0x938]
0000000002a4f1fc  604e40f9  ldr      x0, [x19, #0x98]
0000000002a4f200  010140f9  ldr      x1, [x8]
0000000002a4f204  1759e594  bl       #0x63a5660
0000000002a4f208  1f040071  cmp      w0, #1
0000000002a4f20c  cb030054  b.lt     #0x2a4f284
0000000002a4f210  b8e20490  adrp     x24, #0xc6a3000
0000000002a4f214  18db45f9  ldr      x24, [x24, #0xbb0]
0000000002a4f218  f403002a  mov      w20, w0
0000000002a4f21c  f5031f2a  mov      w21, wzr
0000000002a4f220  604e40f9  ldr      x0, [x19, #0x98]
0000000002a4f224  800700b4  cbz      x0, #0x2a4f314
0000000002a4f228  020340f9  ldr      x2, [x24]
0000000002a4f22c  e103152a  mov      w1, w21
0000000002a4f230  47481195  bl       #0x6ea134c
0000000002a4f234  f60300aa  mov      x22, x0
0000000002a4f238  600340f9  ldr      x0, [x27]
0000000002a4f23c  f70301aa  mov      x23, x1
0000000002a4f240  08e040b9  ldr      w8, [x0, #0xe0]
0000000002a4f244  48000035  cbnz     w8, #0x2a4f24c
0000000002a4f248  06bce497  bl       #0x237e260
0000000002a4f24c  e00316aa  mov      x0, x22
0000000002a4f250  e1031faa  mov      x1, xzr
0000000002a4f254  e2031faa  mov      x2, xzr
0000000002a4f258  a044b595  bl       #0x97a04d8
0000000002a4f25c  e0000036  tbz      w0, #0, #0x2a4f278
0000000002a4f260  e00313aa  mov      x0, x19
0000000002a4f264  e10316aa  mov      x1, x22
0000000002a4f268  e20317aa  mov      x2, x23
0000000002a4f26c  001da84e  mov      v0.16b, v8.16b
0000000002a4f270  e3031f2a  mov      w3, wzr
0000000002a4f274  a42b0094  bl       #0x2a5a104 ; Torappu.Battle.UnitMode._SetAbilityDataAndAttachIfNeed
0000000002a4f278  b5060011  add      w21, w21, #1
0000000002a4f27c  9f02156b  cmp      w20, w21
0000000002a4f280  01fdff54  b.ne     #0x2a4f220
0000000002a4f284  600340f9  ldr      x0, [x27]
0000000002a4f288  742640f9  ldr      x20, [x19, #0x48]
0000000002a4f28c  08e040b9  ldr      w8, [x0, #0xe0]
0000000002a4f290  48000035  cbnz     w8, #0x2a4f298
0000000002a4f294  f3bbe497  bl       #0x237e260
0000000002a4f298  e00314aa  mov      x0, x20
0000000002a4f29c  e1031faa  mov      x1, xzr
0000000002a4f2a0  e2031faa  mov      x2, xzr
0000000002a4f2a4  8d44b595  bl       #0x97a04d8
0000000002a4f2a8  40020036  tbz      w0, #0, #0x2a4f2f0
0000000002a4f2ac  742640f9  ldr      x20, [x19, #0x48]
0000000002a4f2b0  340300b4  cbz      x20, #0x2a4f314
0000000002a4f2b4  48e10490  adrp     x8, #0xc677000
0000000002a4f2b8  752240f9  ldr      x21, [x19, #0x40]
0000000002a4f2bc  086943f9  ldr      x8, [x8, #0x6d0]
0000000002a4f2c0  735640f9  ldr      x19, [x19, #0xa8]
0000000002a4f2c4  08014039  ldrb     w8, [x8]
0000000002a4f2c8  68000034  cbz      w8, #0x2a4f2d4
0000000002a4f2cc  800240f9  ldr      x0, [x20]
0000000002a4f2d0  44eae597  bl       #0x23c9be0
0000000002a4f2d4  880240f9  ldr      x8, [x20]
0000000002a4f2d8  e00314aa  mov      x0, x20
0000000002a4f2dc  e10313aa  mov      x1, x19
0000000002a4f2e0  e20315aa  mov      x2, x21
0000000002a4f2e4  090141f9  ldr      x9, [x8, #0x200]
0000000002a4f2e8  030541f9  ldr      x3, [x8, #0x208]
0000000002a4f2ec  20013fd6  blr      x9
0000000002a4f2f0  fd7b52a9  ldp      x29, x30, [sp, #0x120]
0000000002a4f2f4  f44f51a9  ldp      x20, x19, [sp, #0x110]
0000000002a4f2f8  f65750a9  ldp      x22, x21, [sp, #0x100]
0000000002a4f2fc  f85f4fa9  ldp      x24, x23, [sp, #0xf0]
0000000002a4f300  fa674ea9  ldp      x26, x25, [sp, #0xe0]
0000000002a4f304  fc6f4da9  ldp      x28, x27, [sp, #0xd0]
0000000002a4f308  e9234c6d  ldp      d9, d8, [sp, #0xc0]
0000000002a4f30c  ffc30491  add      sp, sp, #0x130
0000000002a4f310  c0035fd6  ret      
0000000002a4f314  dcbbe497  bl       #0x237e284
0000000002a4f318  ddbbe497  bl       #0x237e28c
