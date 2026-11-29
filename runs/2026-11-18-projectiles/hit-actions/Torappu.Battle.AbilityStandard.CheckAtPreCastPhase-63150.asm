; candidate: Torappu.Battle.AbilityStandard.CheckAtPreCastPhase
; image=Assembly-CSharp.dll metadata_id=63150 token=0x600f6af
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000025550fc  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002555100  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002555104  b44905f0  adrp     x20, #0xce8c000
0000000002555108  d50705f0  adrp     x21, #0xc650000
000000000255510c  88326e39  ldrb     w8, [x20, #0xb8c]
0000000002555110  b51246f9  ldr      x21, [x21, #0xc20]
0000000002555114  f30300aa  mov      x19, x0
0000000002555118  c8000037  tbnz     w8, #0, #0x2555130
000000000255511c  c00705f0  adrp     x0, #0xc650000
0000000002555120  001046f9  ldr      x0, [x0, #0xc20]
0000000002555124  0fa4f897  bl       #0x237e160
0000000002555128  28008052  mov      w8, #1
000000000255512c  88322e39  strb     w8, [x20, #0xb8c]
0000000002555130  a80240f9  ldr      x8, [x21]
0000000002555134  085d40f9  ldr      x8, [x8, #0xb8]
0000000002555138  005d40f9  ldr      x0, [x8, #0xb8]
000000000255513c  c00000b4  cbz      x0, #0x2555154
0000000002555140  e10313aa  mov      x1, x19
0000000002555144  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002555148  e2031faa  mov      x2, xzr
000000000255514c  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002555150  b10aa414  b        #0x4e57c14 ; XLua.DelegateBridge.__Gen_Delegate_Imp21
0000000002555154  e00313aa  mov      x0, x19
0000000002555158  d9fbff97  bl       #0x25540bc ; Torappu.Battle.AbilityStandard.get_spellCnt
000000000255515c  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002555160  1f000071  cmp      w0, #0
0000000002555164  e0179f1a  cset     w0, eq
0000000002555168  f553c2a8  ldp      x21, x20, [sp], #0x20
000000000255516c  c0035fd6  ret      
