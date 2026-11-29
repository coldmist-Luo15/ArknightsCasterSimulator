; candidate: Torappu.Battle.WangS3CastSkillWithLimitTimes.OnDiscard
; image=Assembly-CSharp.dll metadata_id=73245 token=0x6011e1e
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002905ba0  f75bbda9  stp      x23, x22, [sp, #-0x30]!
0000000002905ba4  f55301a9  stp      x21, x20, [sp, #0x10]
0000000002905ba8  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000002905bac  542c05b0  adrp     x20, #0xce8e000
0000000002905bb0  15ee04d0  adrp     x21, #0xc6c7000
0000000002905bb4  88427139  ldrb     w8, [x20, #0xc50]
0000000002905bb8  b5d643f9  ldr      x21, [x21, #0x7a8]
0000000002905bbc  f30300aa  mov      x19, x0
0000000002905bc0  c8000037  tbnz     w8, #0, #0x2905bd8
0000000002905bc4  00ee04d0  adrp     x0, #0xc6c7000
0000000002905bc8  00d443f9  ldr      x0, [x0, #0x7a8]
0000000002905bcc  65e1e997  bl       #0x237e160
0000000002905bd0  28008052  mov      w8, #1
0000000002905bd4  88423139  strb     w8, [x20, #0xc50]
0000000002905bd8  a80240f9  ldr      x8, [x21]
0000000002905bdc  085d40f9  ldr      x8, [x8, #0xb8]
0000000002905be0  001140f9  ldr      x0, [x8, #0x20]
0000000002905be4  e00000b4  cbz      x0, #0x2905c00
0000000002905be8  e10313aa  mov      x1, x19
0000000002905bec  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002905bf0  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002905bf4  e2031faa  mov      x2, xzr
0000000002905bf8  f75bc3a8  ldp      x23, x22, [sp], #0x30
0000000002905bfc  9c4a9514  b        #0x4e5866c ; XLua.DelegateBridge.__Gen_Delegate_Imp27
0000000002905c00  e00313aa  mov      x0, x19
0000000002905c04  e1031faa  mov      x1, xzr
0000000002905c08  d4b5ff97  bl       #0x28f3358 ; Torappu.Battle.CastSkillWithLimitTimes.OnDiscard
0000000002905c0c  e00313aa  mov      x0, x19
0000000002905c10  e1031faa  mov      x1, xzr
0000000002905c14  eab5ff97  bl       #0x28f33bc ; Torappu.Battle.CastSkillWithLimitTimes.get_remainingCount
0000000002905c18  1f040071  cmp      w0, #1
0000000002905c1c  8b050054  b.lt     #0x2905ccc
0000000002905c20  e00313aa  mov      x0, x19
0000000002905c24  e1031faa  mov      x1, xzr
0000000002905c28  7379ff97  bl       #0x28e41f4 ; Torappu.Battle.BasicSkill.get_blackboard
0000000002905c2c  74d240f9  ldr      x20, [x19, #0x1a0]
0000000002905c30  f50300aa  mov      x21, x0
0000000002905c34  e00313aa  mov      x0, x19
0000000002905c38  e1031faa  mov      x1, xzr
0000000002905c3c  e0b5ff97  bl       #0x28f33bc ; Torappu.Battle.CastSkillWithLimitTimes.get_remainingCount
0000000002905c40  f50400b4  cbz      x21, #0x2905cdc
0000000002905c44  0000221e  scvtf    s0, w0
0000000002905c48  e00315aa  mov      x0, x21
0000000002905c4c  e10314aa  mov      x1, x20
0000000002905c50  e2031faa  mov      x2, xzr
0000000002905c54  56b56394  bl       #0x41f31ac ; Torappu.Blackboard.Assign
0000000002905c58  e00313aa  mov      x0, x19
0000000002905c5c  e1031faa  mov      x1, xzr
0000000002905c60  ca6bff97  bl       #0x28e0b88 ; Torappu.Battle.BasicSkill.get_owner
0000000002905c64  74ce40f9  ldr      x20, [x19, #0x198]
0000000002905c68  f50300aa  mov      x21, x0
0000000002905c6c  e00313aa  mov      x0, x19
0000000002905c70  e1031faa  mov      x1, xzr
0000000002905c74  c56bff97  bl       #0x28e0b88 ; Torappu.Battle.BasicSkill.get_owner
0000000002905c78  f60300aa  mov      x22, x0
0000000002905c7c  e00313aa  mov      x0, x19
0000000002905c80  e1031faa  mov      x1, xzr
0000000002905c84  4f6dff97  bl       #0x28e11c0 ; Torappu.Battle.BasicSkill.get_ability
0000000002905c88  f70300aa  mov      x23, x0
0000000002905c8c  e00313aa  mov      x0, x19
0000000002905c90  e1031faa  mov      x1, xzr
0000000002905c94  5879ff97  bl       #0x28e41f4 ; Torappu.Battle.BasicSkill.get_blackboard
0000000002905c98  350200b4  cbz      x21, #0x2905cdc
0000000002905c9c  e40300aa  mov      x4, x0
0000000002905ca0  e00315aa  mov      x0, x21
0000000002905ca4  e10314aa  mov      x1, x20
0000000002905ca8  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002905cac  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002905cb0  e20316aa  mov      x2, x22
0000000002905cb4  e30317aa  mov      x3, x23
0000000002905cb8  e5031faa  mov      x5, xzr
0000000002905cbc  e6031faa  mov      x6, xzr
0000000002905cc0  e7031faa  mov      x7, xzr
0000000002905cc4  f75bc3a8  ldp      x23, x22, [sp], #0x30
0000000002905cc8  eab0f517  b        #0x2672070 ; Torappu.Battle.Entity.AddBuffs
0000000002905ccc  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002905cd0  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002905cd4  f75bc3a8  ldp      x23, x22, [sp], #0x30
0000000002905cd8  c0035fd6  ret      
0000000002905cdc  6ae1e997  bl       #0x237e284
