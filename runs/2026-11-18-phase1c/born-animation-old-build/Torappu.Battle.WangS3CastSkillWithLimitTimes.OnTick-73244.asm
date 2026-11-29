; candidate: Torappu.Battle.WangS3CastSkillWithLimitTimes.OnTick
; image=Assembly-CSharp.dll metadata_id=73244 token=0x6011e1d
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002905a48  f60f1df8  str      x22, [sp, #-0x30]!
0000000002905a4c  f55301a9  stp      x21, x20, [sp, #0x10]
0000000002905a50  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000002905a54  552c05b0  adrp     x21, #0xce8e000
0000000002905a58  16ee04d0  adrp     x22, #0xc6c7000
0000000002905a5c  a83e7139  ldrb     w8, [x21, #0xc4f]
0000000002905a60  d6d643f9  ldr      x22, [x22, #0x7a8]
0000000002905a64  f40301aa  mov      x20, x1
0000000002905a68  f30300aa  mov      x19, x0
0000000002905a6c  28010037  tbnz     w8, #0, #0x2905a90
0000000002905a70  a0e904f0  adrp     x0, #0xc63c000
0000000002905a74  008040f9  ldr      x0, [x0, #0x100]
0000000002905a78  bae1e997  bl       #0x237e160
0000000002905a7c  00ee04d0  adrp     x0, #0xc6c7000
0000000002905a80  00d443f9  ldr      x0, [x0, #0x7a8]
0000000002905a84  b7e1e997  bl       #0x237e160
0000000002905a88  28008052  mov      w8, #1
0000000002905a8c  a83e3139  strb     w8, [x21, #0xc4f]
0000000002905a90  c80240f9  ldr      x8, [x22]
0000000002905a94  085d40f9  ldr      x8, [x8, #0xb8]
0000000002905a98  000d40f9  ldr      x0, [x8, #0x18]
0000000002905a9c  000100b4  cbz      x0, #0x2905abc
0000000002905aa0  e10313aa  mov      x1, x19
0000000002905aa4  e20314aa  mov      x2, x20
0000000002905aa8  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002905aac  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002905ab0  e3031faa  mov      x3, xzr
0000000002905ab4  f60743f8  ldr      x22, [sp], #0x30
0000000002905ab8  f3139614  b        #0x4e8aa84 ; XLua.DelegateBridge.__Gen_Delegate_Imp427
0000000002905abc  e00313aa  mov      x0, x19
0000000002905ac0  e10314aa  mov      x1, x20
0000000002905ac4  e2031faa  mov      x2, xzr
0000000002905ac8  c2c9ff97  bl       #0x28f81d0 ; Torappu.Battle.CastSkillWithLimitTimes.OnTick
0000000002905acc  88eb04d0  adrp     x8, #0xc677000
0000000002905ad0  086943f9  ldr      x8, [x8, #0x6d0]
0000000002905ad4  08014039  ldrb     w8, [x8]
0000000002905ad8  68000034  cbz      w8, #0x2905ae4
0000000002905adc  600240f9  ldr      x0, [x19]
0000000002905ae0  4010eb97  bl       #0x23c9be0
0000000002905ae4  680240f9  ldr      x8, [x19]
0000000002905ae8  e00313aa  mov      x0, x19
0000000002905aec  097141f9  ldr      x9, [x8, #0x2e0]
0000000002905af0  017541f9  ldr      x1, [x8, #0x2e8]
0000000002905af4  20013fd6  blr      x9
0000000002905af8  a0000036  tbz      w0, #0, #0x2905b0c
0000000002905afc  68b241b9  ldr      w8, [x19, #0x1b0]
0000000002905b00  08050071  subs     w8, w8, #1
0000000002905b04  cb000054  b.lt     #0x2905b1c
0000000002905b08  68b201b9  str      w8, [x19, #0x1b0]
0000000002905b0c  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002905b10  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002905b14  f60743f8  ldr      x22, [sp], #0x30
0000000002905b18  c0035fd6  ret      
0000000002905b1c  e00313aa  mov      x0, x19
0000000002905b20  0fffff97  bl       #0x290575c ; Torappu.Battle.WangS3CastSkillWithLimitTimes.get_tokenCard
0000000002905b24  000300b4  cbz      x0, #0x2905b84
0000000002905b28  e00313aa  mov      x0, x19
0000000002905b2c  0cffff97  bl       #0x290575c ; Torappu.Battle.WangS3CastSkillWithLimitTimes.get_tokenCard
0000000002905b30  600300b4  cbz      x0, #0x2905b9c
0000000002905b34  b4e904f0  adrp     x20, #0xc63c000
0000000002905b38  948240f9  ldr      x20, [x20, #0x100]
0000000002905b3c  e1031faa  mov      x1, xzr
0000000002905b40  da0ff597  bl       #0x2649aa8 ; .Card.get_remainingCnt
0000000002905b44  880240f9  ldr      x8, [x20]
0000000002905b48  f403002a  mov      w20, w0
0000000002905b4c  09e140b9  ldr      w9, [x8, #0xe0]
0000000002905b50  69000035  cbnz     w9, #0x2905b5c
0000000002905b54  e00308aa  mov      x0, x8
0000000002905b58  c2e1e997  bl       #0x237e260
0000000002905b5c  8002221e  scvtf    s0, w20
0000000002905b60  e103271e  fmov     s1, wzr
0000000002905b64  e0031faa  mov      x0, xzr
0000000002905b68  3c0ab095  bl       #0x9508458 ; Torappu.MathUtil.Equals
0000000002905b6c  00fd0736  tbz      w0, #0, #0x2905b0c
0000000002905b70  60ca40f9  ldr      x0, [x19, #0x190]
0000000002905b74  400100b4  cbz      x0, #0x2905b9c
0000000002905b78  e1031faa  mov      x1, xzr
0000000002905b7c  af591894  bl       #0x2f1c238 ; Torappu.Battle.Abilities.WangVisualStoneCtrlAbility.get_hasRemainingBuildCnt
0000000002905b80  60fc0737  tbnz     w0, #0, #0x2905b0c
0000000002905b84  e00313aa  mov      x0, x19
0000000002905b88  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002905b8c  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002905b90  e1031faa  mov      x1, xzr
0000000002905b94  f60743f8  ldr      x22, [sp], #0x30
0000000002905b98  4dcaff17  b        #0x28f84cc ; Torappu.Battle.CastSkillWithLimitTimes.DiscardRemainingCountInternal
0000000002905b9c  bae1e997  bl       #0x237e284
