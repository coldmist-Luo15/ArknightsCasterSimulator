; candidate: Torappu.Battle.Abilities.BuffToOwner.OnEvent
; image=Assembly-CSharp.dll metadata_id=94170 token=0x6016fdb
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002f27c04  f963bca9  stp      x25, x24, [sp, #-0x40]!
0000000002f27c08  f75b01a9  stp      x23, x22, [sp, #0x10]
0000000002f27c0c  f55302a9  stp      x21, x20, [sp, #0x20]
0000000002f27c10  f37b03a9  stp      x19, x30, [sp, #0x30]
0000000002f27c14  55fb04f0  adrp     x21, #0xce92000
0000000002f27c18  76c004f0  adrp     x22, #0xc736000
0000000002f27c1c  a8ee6c39  ldrb     w8, [x21, #0xb3b]
0000000002f27c20  d62e42f9  ldr      x22, [x22, #0x458]
0000000002f27c24  f403012a  mov      w20, w1
0000000002f27c28  f30300aa  mov      x19, x0
0000000002f27c2c  e8010037  tbnz     w8, #0, #0x2f27c68
0000000002f27c30  20bc04d0  adrp     x0, #0xc6ad000
0000000002f27c34  006442f9  ldr      x0, [x0, #0x4c8]
0000000002f27c38  4a59d197  bl       #0x237e160
0000000002f27c3c  60c004f0  adrp     x0, #0xc736000
0000000002f27c40  002c42f9  ldr      x0, [x0, #0x458]
0000000002f27c44  4759d197  bl       #0x237e160
0000000002f27c48  20b804b0  adrp     x0, #0xc62c000
0000000002f27c4c  004046f9  ldr      x0, [x0, #0xc80]
0000000002f27c50  4459d197  bl       #0x237e160
0000000002f27c54  40b704f0  adrp     x0, #0xc612000
0000000002f27c58  00c841f9  ldr      x0, [x0, #0x390]
0000000002f27c5c  4159d197  bl       #0x237e160
0000000002f27c60  28008052  mov      w8, #1
0000000002f27c64  a8ee2c39  strb     w8, [x21, #0xb3b]
0000000002f27c68  c80240f9  ldr      x8, [x22]
0000000002f27c6c  085d40f9  ldr      x8, [x8, #0xb8]
0000000002f27c70  000d40f9  ldr      x0, [x8, #0x18]
0000000002f27c74  200100b4  cbz      x0, #0x2f27c98
0000000002f27c78  e10313aa  mov      x1, x19
0000000002f27c7c  e203142a  mov      w2, w20
0000000002f27c80  f37b43a9  ldp      x19, x30, [sp, #0x30]
0000000002f27c84  f55342a9  ldp      x21, x20, [sp, #0x20]
0000000002f27c88  f75b41a9  ldp      x23, x22, [sp, #0x10]
0000000002f27c8c  e3031faa  mov      x3, xzr
0000000002f27c90  f963c4a8  ldp      x25, x24, [sp], #0x40
0000000002f27c94  dc4c8214  b        #0x4fbb004 ; XLua.DelegateBridge.__Gen_Delegate_Imp2656
0000000002f27c98  682240b9  ldr      w8, [x19, #0x20]
0000000002f27c9c  280a0034  cbz      w8, #0x2f27de0
0000000002f27ca0  692640b9  ldr      w9, [x19, #0x24]
0000000002f27ca4  3f01146b  cmp      w9, w20
0000000002f27ca8  c1090054  b.ne     #0x2f27de0
0000000002f27cac  1f090071  cmp      w8, #2
0000000002f27cb0  c0040054  b.eq     #0x2f27d48
0000000002f27cb4  1f050071  cmp      w8, #1
0000000002f27cb8  41090054  b.ne     #0x2f27de0
0000000002f27cbc  36b804b0  adrp     x22, #0xc62c000
0000000002f27cc0  d64246f9  ldr      x22, [x22, #0xc80]
0000000002f27cc4  e00313aa  mov      x0, x19
0000000002f27cc8  e1031faa  mov      x1, xzr
0000000002f27ccc  32d0d897  bl       #0x255bd94 ; .Behaviour.get_castTargets
0000000002f27cd0  c10240f9  ldr      x1, [x22]
0000000002f27cd4  c7f8d194  bl       #0x63a5ff0
0000000002f27cd8  1f040071  cmp      w0, #1
0000000002f27cdc  8b070054  b.lt     #0x2f27dcc
0000000002f27ce0  58b704f0  adrp     x24, #0xc612000
0000000002f27ce4  39bc04d0  adrp     x25, #0xc6ad000
0000000002f27ce8  18cb41f9  ldr      x24, [x24, #0x390]
0000000002f27cec  396742f9  ldr      x25, [x25, #0x4c8]
0000000002f27cf0  f7031f2a  mov      w23, wzr
0000000002f27cf4  f5031f2a  mov      w21, wzr
0000000002f27cf8  e00313aa  mov      x0, x19
0000000002f27cfc  e1031faa  mov      x1, xzr
0000000002f27d00  25d0d897  bl       #0x255bd94 ; .Behaviour.get_castTargets
0000000002f27d04  e00500b4  cbz      x0, #0x2f27dc0
0000000002f27d08  020340f9  ldr      x2, [x24]
0000000002f27d0c  e103152a  mov      w1, w21
0000000002f27d10  b11b0095  bl       #0x6f2ebd4
0000000002f27d14  220340f9  ldr      x2, [x25]
0000000002f27d18  eb66d194  bl       #0x63818c4
0000000002f27d1c  08000012  and      w8, w0, #1
0000000002f27d20  e00313aa  mov      x0, x19
0000000002f27d24  e1031faa  mov      x1, xzr
0000000002f27d28  f702080b  add      w23, w23, w8
0000000002f27d2c  b5060011  add      w21, w21, #1
0000000002f27d30  19d0d897  bl       #0x255bd94 ; .Behaviour.get_castTargets
0000000002f27d34  c10240f9  ldr      x1, [x22]
0000000002f27d38  aef8d194  bl       #0x63a5ff0
0000000002f27d3c  bf02006b  cmp      w21, w0
0000000002f27d40  cbfdff54  b.lt     #0x2f27cf8
0000000002f27d44  23000014  b        #0x2f27dd0
0000000002f27d48  681e40f9  ldr      x8, [x19, #0x38]
0000000002f27d4c  29008052  mov      w9, #1
0000000002f27d50  69220139  strb     w9, [x19, #0x48]
0000000002f27d54  680300b4  cbz      x8, #0x2f27dc0
0000000002f27d58  f5031faa  mov      x21, xzr
0000000002f27d5c  081940b9  ldr      w8, [x8, #0x18]
0000000002f27d60  bf02086b  cmp      w21, w8
0000000002f27d64  ea030054  b.ge     #0x2f27de0
0000000002f27d68  e00313aa  mov      x0, x19
0000000002f27d6c  e1031faa  mov      x1, xzr
0000000002f27d70  4fcfd897  bl       #0x255baac ; .Behaviour.get_ability
0000000002f27d74  600200b4  cbz      x0, #0x2f27dc0
0000000002f27d78  e1031faa  mov      x1, xzr
0000000002f27d7c  709dd897  bl       #0x254f33c ; Torappu.Battle.Ability.get_owner
0000000002f27d80  681e40f9  ldr      x8, [x19, #0x38]
0000000002f27d84  e80100b4  cbz      x8, #0x2f27dc0
0000000002f27d88  091940b9  ldr      w9, [x8, #0x18]
0000000002f27d8c  bf02096b  cmp      w21, w9
0000000002f27d90  22050054  b.hs     #0x2f27e34
0000000002f27d94  080d158b  add      x8, x8, x21, lsl #3
0000000002f27d98  081140f9  ldr      x8, [x8, #0x20]
0000000002f27d9c  280100b4  cbz      x8, #0x2f27dc0
0000000002f27da0  000100b4  cbz      x0, #0x2f27dc0
0000000002f27da4  010d40f9  ldr      x1, [x8, #0x18]
0000000002f27da8  e2031faa  mov      x2, xzr
0000000002f27dac  442ddd97  bl       #0x26732bc ; Torappu.Battle.Entity.ContainsBuff
0000000002f27db0  a0000037  tbnz     w0, #0, #0x2f27dc4
0000000002f27db4  681e40f9  ldr      x8, [x19, #0x38]
0000000002f27db8  b5060091  add      x21, x21, #1
0000000002f27dbc  08fdffb5  cbnz     x8, #0x2f27d5c
0000000002f27dc0  3159d197  bl       #0x237e284
0000000002f27dc4  7f220139  strb     wzr, [x19, #0x48]
0000000002f27dc8  06000014  b        #0x2f27de0
0000000002f27dcc  f7031f2a  mov      w23, wzr
0000000002f27dd0  684640b9  ldr      w8, [x19, #0x44]
0000000002f27dd4  ff02086b  cmp      w23, w8
0000000002f27dd8  e8a79f1a  cset     w8, lt
0000000002f27ddc  68220139  strb     w8, [x19, #0x48]
0000000002f27de0  683240b9  ldr      w8, [x19, #0x30]
0000000002f27de4  1f01146b  cmp      w8, w20
0000000002f27de8  c1010054  b.ne     #0x2f27e20
0000000002f27dec  682240b9  ldr      w8, [x19, #0x20]
0000000002f27df0  88000034  cbz      w8, #0x2f27e00
0000000002f27df4  68224139  ldrb     w8, [x19, #0x48]
0000000002f27df8  48010034  cbz      w8, #0x2f27e20
0000000002f27dfc  7f220139  strb     wzr, [x19, #0x48]
0000000002f27e00  68024139  ldrb     w8, [x19, #0x40]
0000000002f27e04  68000034  cbz      w8, #0x2f27e10
0000000002f27e08  68064139  ldrb     w8, [x19, #0x41]
0000000002f27e0c  a8000035  cbnz     w8, #0x2f27e20
0000000002f27e10  e00313aa  mov      x0, x19
0000000002f27e14  09000094  bl       #0x2f27e38 ; Torappu.Battle.Abilities.BuffToOwner._AddBuffs
0000000002f27e18  28008052  mov      w8, #1
0000000002f27e1c  68060139  strb     w8, [x19, #0x41]
0000000002f27e20  f37b43a9  ldp      x19, x30, [sp, #0x30]
0000000002f27e24  f55342a9  ldp      x21, x20, [sp, #0x20]
0000000002f27e28  f75b41a9  ldp      x23, x22, [sp, #0x10]
0000000002f27e2c  f963c4a8  ldp      x25, x24, [sp], #0x40
0000000002f27e30  c0035fd6  ret      
0000000002f27e34  1659d197  bl       #0x237e28c
