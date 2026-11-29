; candidate: Torappu.Battle.Abilities.WangVisualStoneCtrlAbility.RemoveBuildRequest
; image=Assembly-CSharp.dll metadata_id=93944 token=0x6016ef9
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002f1d680  f60f1df8  str      x22, [sp, #-0x30]!
0000000002f1d684  f55301a9  stp      x21, x20, [sp, #0x10]
0000000002f1d688  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000002f1d68c  b5fb04b0  adrp     x21, #0xce92000
0000000002f1d690  d6bc04d0  adrp     x22, #0xc6b7000
0000000002f1d694  a8ba6a39  ldrb     w8, [x21, #0xaae]
0000000002f1d698  d6d240f9  ldr      x22, [x22, #0x1a0]
0000000002f1d69c  f40301aa  mov      x20, x1
0000000002f1d6a0  f30300aa  mov      x19, x0
0000000002f1d6a4  28010037  tbnz     w8, #0, #0x2f1d6c8
0000000002f1d6a8  e0b804f0  adrp     x0, #0xc63c000
0000000002f1d6ac  008040f9  ldr      x0, [x0, #0x100]
0000000002f1d6b0  ac82d197  bl       #0x237e160
0000000002f1d6b4  c0bc04d0  adrp     x0, #0xc6b7000
0000000002f1d6b8  00d040f9  ldr      x0, [x0, #0x1a0]
0000000002f1d6bc  a982d197  bl       #0x237e160
0000000002f1d6c0  28008052  mov      w8, #1
0000000002f1d6c4  a8ba2a39  strb     w8, [x21, #0xaae]
0000000002f1d6c8  c80240f9  ldr      x8, [x22]
0000000002f1d6cc  085d40f9  ldr      x8, [x8, #0xb8]
0000000002f1d6d0  002540f9  ldr      x0, [x8, #0x48]
0000000002f1d6d4  000100b4  cbz      x0, #0x2f1d6f4
0000000002f1d6d8  e10313aa  mov      x1, x19
0000000002f1d6dc  e20314aa  mov      x2, x20
0000000002f1d6e0  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002f1d6e4  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002f1d6e8  e3031faa  mov      x3, xzr
0000000002f1d6ec  f60743f8  ldr      x22, [sp], #0x30
0000000002f1d6f0  41ea7c14  b        #0x4e57ff4 ; XLua.DelegateBridge.__Gen_Delegate_Imp23
0000000002f1d6f4  940200b4  cbz      x20, #0x2f1d744
0000000002f1d6f8  e8b804f0  adrp     x8, #0xc63c000
0000000002f1d6fc  088140f9  ldr      x8, [x8, #0x100]
0000000002f1d700  95d24039  ldrb     w21, [x20, #0x34]
0000000002f1d704  763642b9  ldr      w22, [x19, #0x234]
0000000002f1d708  943240b9  ldr      w20, [x20, #0x30]
0000000002f1d70c  000140f9  ldr      x0, [x8]
0000000002f1d710  08e040b9  ldr      w8, [x0, #0xe0]
0000000002f1d714  48000035  cbnz     w8, #0x2f1d71c
0000000002f1d718  d282d197  bl       #0x237e260
0000000002f1d71c  c802154b  sub      w8, w22, w21
0000000002f1d720  0101144b  sub      w1, w8, w20
0000000002f1d724  e0031f2a  mov      w0, wzr
0000000002f1d728  e2031faa  mov      x2, xzr
0000000002f1d72c  b8c39795  bl       #0x950e60c ; Torappu.MathUtil.Max
0000000002f1d730  603602b9  str      w0, [x19, #0x234]
0000000002f1d734  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002f1d738  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002f1d73c  f60743f8  ldr      x22, [sp], #0x30
0000000002f1d740  c0035fd6  ret      
0000000002f1d744  d082d197  bl       #0x237e284
