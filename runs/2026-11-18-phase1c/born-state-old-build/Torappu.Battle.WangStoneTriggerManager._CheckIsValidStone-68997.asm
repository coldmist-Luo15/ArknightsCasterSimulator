; candidate: Torappu.Battle.WangStoneTriggerManager._CheckIsValidStone
; image=Assembly-CSharp.dll metadata_id=68997 token=0x6010d86
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000027948d4  f60f1df8  str      x22, [sp, #-0x30]!
00000000027948d8  f55301a9  stp      x21, x20, [sp, #0x10]
00000000027948dc  f37b02a9  stp      x19, x30, [sp, #0x20]
00000000027948e0  d53705b0  adrp     x21, #0xce8d000
00000000027948e4  96fd0490  adrp     x22, #0xc744000
00000000027948e8  a8d27d39  ldrb     w8, [x21, #0xf74]
00000000027948ec  d6fe46f9  ldr      x22, [x22, #0xdf8]
00000000027948f0  f30301aa  mov      x19, x1
00000000027948f4  f40300aa  mov      x20, x0
00000000027948f8  c8000037  tbnz     w8, #0, #0x2794910
00000000027948fc  80fd0490  adrp     x0, #0xc744000
0000000002794900  00fc46f9  ldr      x0, [x0, #0xdf8]
0000000002794904  17a6ef97  bl       #0x237e160
0000000002794908  28008052  mov      w8, #1
000000000279490c  a8d23d39  strb     w8, [x21, #0xf74]
0000000002794910  c80240f9  ldr      x8, [x22]
0000000002794914  085d40f9  ldr      x8, [x8, #0xb8]
0000000002794918  001d40f9  ldr      x0, [x8, #0x38]
000000000279491c  000100b4  cbz      x0, #0x279493c
0000000002794920  e10314aa  mov      x1, x20
0000000002794924  e20313aa  mov      x2, x19
0000000002794928  f37b42a9  ldp      x19, x30, [sp, #0x20]
000000000279492c  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002794930  e3031faa  mov      x3, xzr
0000000002794934  f60743f8  ldr      x22, [sp], #0x30
0000000002794938  1c109b14  b        #0x4e589a8 ; XLua.DelegateBridge.__Gen_Delegate_Imp29
000000000279493c  e00313aa  mov      x0, x19
0000000002794940  e1031faa  mov      x1, xzr
0000000002794944  25f28f95  bl       #0x8b911d8
0000000002794948  c0000036  tbz      w0, #0, #0x2794960
000000000279494c  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002794950  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002794954  e0031f2a  mov      w0, wzr
0000000002794958  f60743f8  ldr      x22, [sp], #0x30
000000000279495c  c0035fd6  ret      
0000000002794960  802a40f9  ldr      x0, [x20, #0x50]
0000000002794964  e00000b4  cbz      x0, #0x2794980
0000000002794968  e10313aa  mov      x1, x19
000000000279496c  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002794970  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002794974  e2031faa  mov      x2, xzr
0000000002794978  f60743f8  ldr      x22, [sp], #0x30
000000000279497c  0aeb8f15  b        #0x8b8f5a4
0000000002794980  41a6ef97  bl       #0x237e284
