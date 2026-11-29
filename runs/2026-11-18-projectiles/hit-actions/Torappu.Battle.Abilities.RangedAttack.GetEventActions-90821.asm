; candidate: Torappu.Battle.Abilities.RangedAttack.GetEventActions
; image=Assembly-CSharp.dll metadata_id=90821 token=0x60162c6
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002e56e3c  f60f1df8  str      x22, [sp, #-0x30]!
0000000002e56e40  f55301a9  stp      x21, x20, [sp, #0x10]
0000000002e56e44  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000002e56e48  f5010590  adrp     x21, #0xce92000
0000000002e56e4c  76c104f0  adrp     x22, #0xc685000
0000000002e56e50  a83e4939  ldrb     w8, [x21, #0x24f]
0000000002e56e54  d68641f9  ldr      x22, [x22, #0x308]
0000000002e56e58  f303012a  mov      w19, w1
0000000002e56e5c  f40300aa  mov      x20, x0
0000000002e56e60  c8000037  tbnz     w8, #0, #0x2e56e78
0000000002e56e64  60c104f0  adrp     x0, #0xc685000
0000000002e56e68  008441f9  ldr      x0, [x0, #0x308]
0000000002e56e6c  bd9cd497  bl       #0x237e160
0000000002e56e70  28008052  mov      w8, #1
0000000002e56e74  a83e0939  strb     w8, [x21, #0x24f]
0000000002e56e78  c80240f9  ldr      x8, [x22]
0000000002e56e7c  085d40f9  ldr      x8, [x8, #0xb8]
0000000002e56e80  003d40f9  ldr      x0, [x8, #0x78]
0000000002e56e84  000100b4  cbz      x0, #0x2e56ea4
0000000002e56e88  e10314aa  mov      x1, x20
0000000002e56e8c  e203132a  mov      w2, w19
0000000002e56e90  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002e56e94  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002e56e98  e3031faa  mov      x3, xzr
0000000002e56e9c  f60743f8  ldr      x22, [sp], #0x30
0000000002e56ea0  e97f8514  b        #0x4fb6e44 ; XLua.DelegateBridge.__Gen_Delegate_Imp2623
0000000002e56ea4  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002e56ea8  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002e56eac  f60743f8  ldr      x22, [sp], #0x30
0000000002e56eb0  c0035fd6  ret      
