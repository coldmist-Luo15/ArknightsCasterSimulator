; candidate: .<>c.<AddBuildStoneSequence>b__43_0
; image=Assembly-CSharp.dll metadata_id=69039 token=0x6010db0
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002798648  f553bea9  stp      x21, x20, [sp, #-0x20]!
000000000279864c  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002798650  b53705b0  adrp     x21, #0xce8d000
0000000002798654  a84e7e39  ldrb     w8, [x21, #0xf93]
0000000002798658  f30302aa  mov      x19, x2
000000000279865c  f40301aa  mov      x20, x1
0000000002798660  c8000037  tbnz     w8, #0, #0x2798678
0000000002798664  00f60490  adrp     x0, #0xc658000
0000000002798668  00f443f9  ldr      x0, [x0, #0x7e8]
000000000279866c  bd96ef97  bl       #0x237e160
0000000002798670  28008052  mov      w8, #1
0000000002798674  a84e3e39  strb     w8, [x21, #0xf93]
0000000002798678  130200b4  cbz      x19, #0x27986b8
000000000279867c  f40100b4  cbz      x20, #0x27986b8
0000000002798680  08f60490  adrp     x8, #0xc658000
0000000002798684  08f543f9  ldr      x8, [x8, #0x7e8]
0000000002798688  940e40f9  ldr      x20, [x20, #0x18]
000000000279868c  73620091  add      x19, x19, #0x18
0000000002798690  000140f9  ldr      x0, [x8]
0000000002798694  08e040b9  ldr      w8, [x0, #0xe0]
0000000002798698  48000035  cbnz     w8, #0x27986a0
000000000279869c  f196ef97  bl       #0x237e260
00000000027986a0  e00313aa  mov      x0, x19
00000000027986a4  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000027986a8  e10314aa  mov      x1, x20
00000000027986ac  e2031faa  mov      x2, xzr
00000000027986b0  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000027986b4  47e0b515  b        #0x95107d0 ; Torappu.FP.CompareTo
00000000027986b8  f396ef97  bl       #0x237e284
