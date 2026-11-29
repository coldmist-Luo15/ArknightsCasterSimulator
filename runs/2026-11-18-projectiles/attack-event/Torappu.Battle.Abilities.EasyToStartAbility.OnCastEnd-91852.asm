; candidate: Torappu.Battle.Abilities.EasyToStartAbility.OnCastEnd
; image=Assembly-CSharp.dll metadata_id=91852 token=0x60166cd
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002ea7758  f60f1df8  str      x22, [sp, #-0x30]!
0000000002ea775c  f55301a9  stp      x21, x20, [sp, #0x10]
0000000002ea7760  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000002ea7764  55ff04f0  adrp     x21, #0xce92000
0000000002ea7768  16c004f0  adrp     x22, #0xc6aa000
0000000002ea776c  a8625539  ldrb     w8, [x21, #0x558]
0000000002ea7770  d62647f9  ldr      x22, [x22, #0xe48]
0000000002ea7774  f403012a  mov      w20, w1
0000000002ea7778  f30300aa  mov      x19, x0
0000000002ea777c  c8000037  tbnz     w8, #0, #0x2ea7794
0000000002ea7780  00c004f0  adrp     x0, #0xc6aa000
0000000002ea7784  002447f9  ldr      x0, [x0, #0xe48]
0000000002ea7788  765ad397  bl       #0x237e160
0000000002ea778c  28008052  mov      w8, #1
0000000002ea7790  a8621539  strb     w8, [x21, #0x558]
0000000002ea7794  c80240f9  ldr      x8, [x22]
0000000002ea7798  085d40f9  ldr      x8, [x8, #0xb8]
0000000002ea779c  000d40f9  ldr      x0, [x8, #0x18]
0000000002ea77a0  000100b4  cbz      x0, #0x2ea77c0
0000000002ea77a4  e10313aa  mov      x1, x19
0000000002ea77a8  e203142a  mov      w2, w20
0000000002ea77ac  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002ea77b0  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002ea77b4  e3031faa  mov      x3, xzr
0000000002ea77b8  f60743f8  ldr      x22, [sp], #0x30
0000000002ea77bc  62468414  b        #0x4fb9144 ; XLua.DelegateBridge.__Gen_Delegate_Imp2640
0000000002ea77c0  e00313aa  mov      x0, x19
0000000002ea77c4  e103142a  mov      w1, w20
0000000002ea77c8  e2031faa  mov      x2, xzr
0000000002ea77cc  58c6da97  bl       #0x255912c ; Torappu.Battle.AbilityStandard.OnCastEnd
0000000002ea77d0  e00313aa  mov      x0, x19
0000000002ea77d4  fb070094  bl       #0x2ea97c0 ; Torappu.Battle.Abilities.EasyToStartAbility._CheckNeedResetCooldown
0000000002ea77d8  20010036  tbz      w0, #0, #0x2ea77fc
0000000002ea77dc  603a40f9  ldr      x0, [x19, #0x70]
0000000002ea77e0  600100b4  cbz      x0, #0x2ea780c
0000000002ea77e4  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002ea77e8  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002ea77ec  e1031f2a  mov      w1, wzr
0000000002ea77f0  e2031faa  mov      x2, xzr
0000000002ea77f4  f60743f8  ldr      x22, [sp], #0x30
0000000002ea77f8  eff13914  b        #0x3d23fb4 ; Torappu.PeriodicTimer.Reset
0000000002ea77fc  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002ea7800  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002ea7804  f60743f8  ldr      x22, [sp], #0x30
0000000002ea7808  c0035fd6  ret      
0000000002ea780c  9e5ad397  bl       #0x237e284
