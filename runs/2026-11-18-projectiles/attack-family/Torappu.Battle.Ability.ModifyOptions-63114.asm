; candidate: Torappu.Battle.Ability.ModifyOptions
; image=Assembly-CSharp.dll metadata_id=63114 token=0x600f68b
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002553478  ffc301d1  sub      sp, sp, #0x70
000000000255347c  f62300f9  str      x22, [sp, #0x40]
0000000002553480  f55305a9  stp      x21, x20, [sp, #0x50]
0000000002553484  f37b06a9  stp      x19, x30, [sp, #0x60]
0000000002553488  d54905b0  adrp     x21, #0xce8c000
000000000255348c  760c05d0  adrp     x22, #0xc6e1000
0000000002553490  a8c26d39  ldrb     w8, [x21, #0xb70]
0000000002553494  d63644f9  ldr      x22, [x22, #0x868]
0000000002553498  f40301aa  mov      x20, x1
000000000255349c  f30300aa  mov      x19, x0
00000000025534a0  c8000037  tbnz     w8, #0, #0x25534b8
00000000025534a4  600c05d0  adrp     x0, #0xc6e1000
00000000025534a8  003444f9  ldr      x0, [x0, #0x868]
00000000025534ac  2dabf897  bl       #0x237e160
00000000025534b0  28008052  mov      w8, #1
00000000025534b4  a8c22d39  strb     w8, [x21, #0xb70]
00000000025534b8  c80240f9  ldr      x8, [x22]
00000000025534bc  085d40f9  ldr      x8, [x8, #0xb8]
00000000025534c0  005541f9  ldr      x0, [x8, #0x2a8]
00000000025534c4  000100b4  cbz      x0, #0x25534e4
00000000025534c8  810240ad  ldp      q1, q0, [x20]
00000000025534cc  e2830091  add      x2, sp, #0x20
00000000025534d0  e10313aa  mov      x1, x19
00000000025534d4  e3031faa  mov      x3, xzr
00000000025534d8  e10301ad  stp      q1, q0, [sp, #0x20]
00000000025534dc  3b96a994  bl       #0x4fb8dc8 ; XLua.DelegateBridge.__Gen_Delegate_Imp2638
00000000025534e0  06000014  b        #0x25534f8
00000000025534e4  810240ad  ldp      q1, q0, [x20]
00000000025534e8  e1030091  mov      x1, sp
00000000025534ec  e00313aa  mov      x0, x19
00000000025534f0  e10300ad  stp      q1, q0, [sp]
00000000025534f4  a9f3ff97  bl       #0x2550398 ; Torappu.Battle.Ability.set_options
00000000025534f8  f37b46a9  ldp      x19, x30, [sp, #0x60]
00000000025534fc  f55345a9  ldp      x21, x20, [sp, #0x50]
0000000002553500  f62340f9  ldr      x22, [sp, #0x40]
0000000002553504  ffc30191  add      sp, sp, #0x70
0000000002553508  c0035fd6  ret      
