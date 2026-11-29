; candidate: Torappu.Battle.Abilities.AbilitySequenceGroup._MoveToNextActiveAbility
; image=Assembly-CSharp.dll metadata_id=91734 token=0x6016657
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002ea4820  f60f1df8  str      x22, [sp, #-0x30]!
0000000002ea4824  f55301a9  stp      x21, x20, [sp, #0x10]
0000000002ea4828  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000002ea482c  75ff04d0  adrp     x21, #0xce92000
0000000002ea4830  f6c204b0  adrp     x22, #0xc701000
0000000002ea4834  a8425439  ldrb     w8, [x21, #0x510]
0000000002ea4838  d67640f9  ldr      x22, [x22, #0xe8]
0000000002ea483c  f30301aa  mov      x19, x1
0000000002ea4840  f40300aa  mov      x20, x0
0000000002ea4844  c8000037  tbnz     w8, #0, #0x2ea485c
0000000002ea4848  e0c204b0  adrp     x0, #0xc701000
0000000002ea484c  007440f9  ldr      x0, [x0, #0xe8]
0000000002ea4850  4466d397  bl       #0x237e160
0000000002ea4854  28008052  mov      w8, #1
0000000002ea4858  a8421439  strb     w8, [x21, #0x510]
0000000002ea485c  c80240f9  ldr      x8, [x22]
0000000002ea4860  085d40f9  ldr      x8, [x8, #0xb8]
0000000002ea4864  006540f9  ldr      x0, [x8, #0xc8]
0000000002ea4868  000100b4  cbz      x0, #0x2ea4888
0000000002ea486c  e10314aa  mov      x1, x20
0000000002ea4870  e20313aa  mov      x2, x19
0000000002ea4874  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002ea4878  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002ea487c  e3031faa  mov      x3, xzr
0000000002ea4880  f60743f8  ldr      x22, [sp], #0x30
0000000002ea4884  90438814  b        #0x50b56c4 ; XLua.DelegateBridge.__Gen_Delegate_Imp4425
0000000002ea4888  88824439  ldrb     w8, [x20, #0x120]
0000000002ea488c  48050034  cbz      w8, #0x2ea4934
0000000002ea4890  888e40f9  ldr      x8, [x20, #0x118]
0000000002ea4894  480300b4  cbz      x8, #0x2ea48fc
0000000002ea4898  96be04f0  adrp     x22, #0xc677000
0000000002ea489c  895241b9  ldr      w9, [x20, #0x150]
0000000002ea48a0  d66a43f9  ldr      x22, [x22, #0x6d0]
0000000002ea48a4  0a1940b9  ldr      w10, [x8, #0x18]
0000000002ea48a8  3f010a6b  cmp      w9, w10
0000000002ea48ac  4a050054  b.ge     #0x2ea4954
0000000002ea48b0  42060054  b.hs     #0x2ea4978
0000000002ea48b4  08cd298b  add      x8, x8, w9, sxtw #3
0000000002ea48b8  151140f9  ldr      x21, [x8, #0x20]
0000000002ea48bc  150200b4  cbz      x21, #0x2ea48fc
0000000002ea48c0  c8024039  ldrb     w8, [x22]
0000000002ea48c4  68000034  cbz      w8, #0x2ea48d0
0000000002ea48c8  a00240f9  ldr      x0, [x21]
0000000002ea48cc  c594d497  bl       #0x23c9be0
0000000002ea48d0  a80240f9  ldr      x8, [x21]
0000000002ea48d4  e00315aa  mov      x0, x21
0000000002ea48d8  091141f9  ldr      x9, [x8, #0x220]
0000000002ea48dc  011541f9  ldr      x1, [x8, #0x228]
0000000002ea48e0  20013fd6  blr      x9
0000000002ea48e4  e0001037  tbnz     w0, #2, #0x2ea4900
0000000002ea48e8  895241b9  ldr      w9, [x20, #0x150]
0000000002ea48ec  888e40f9  ldr      x8, [x20, #0x118]
0000000002ea48f0  29050011  add      w9, w9, #1
0000000002ea48f4  895201b9  str      w9, [x20, #0x150]
0000000002ea48f8  68fdffb5  cbnz     x8, #0x2ea48a4
0000000002ea48fc  6266d397  bl       #0x237e284
0000000002ea4900  888e40f9  ldr      x8, [x20, #0x118]
0000000002ea4904  c8ffffb4  cbz      x8, #0x2ea48fc
0000000002ea4908  895281b9  ldrsw    x9, [x20, #0x150]
0000000002ea490c  0a1940b9  ldr      w10, [x8, #0x18]
0000000002ea4910  3f010a6b  cmp      w9, w10
0000000002ea4914  22030054  b.hs     #0x2ea4978
0000000002ea4918  080d098b  add      x8, x8, x9, lsl #3
0000000002ea491c  011140f9  ldr      x1, [x8, #0x20]
0000000002ea4920  e00313aa  mov      x0, x19
0000000002ea4924  610200f9  str      x1, [x19]
0000000002ea4928  fb65d397  bl       #0x237e114
0000000002ea492c  20008052  mov      w0, #1
0000000002ea4930  0e000014  b        #0x2ea4968
0000000002ea4934  88964439  ldrb     w8, [x20, #0x125]
0000000002ea4938  c8faff34  cbz      w8, #0x2ea4890
0000000002ea493c  885241b9  ldr      w8, [x20, #0x150]
0000000002ea4940  88faff34  cbz      w8, #0x2ea4890
0000000002ea4944  e00314aa  mov      x0, x20
0000000002ea4948  e1031faa  mov      x1, xzr
0000000002ea494c  c9adda97  bl       #0x2550070 ; Torappu.Battle.Ability.get_isCasting
0000000002ea4950  00fa0737  tbnz     w0, #0, #0x2ea4890
0000000002ea4954  e00313aa  mov      x0, x19
0000000002ea4958  e1031faa  mov      x1, xzr
0000000002ea495c  7f0200f9  str      xzr, [x19]
0000000002ea4960  ed65d397  bl       #0x237e114
0000000002ea4964  e0031f2a  mov      w0, wzr
0000000002ea4968  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002ea496c  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002ea4970  f60743f8  ldr      x22, [sp], #0x30
0000000002ea4974  c0035fd6  ret      
0000000002ea4978  4566d397  bl       #0x237e28c
