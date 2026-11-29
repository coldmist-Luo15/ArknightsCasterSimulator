; candidate: Torappu.Battle.Deck.SpawnCharacterOrToken
; image=Assembly-CSharp.dll metadata_id=65765 token=0x60100e6
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002644cc0  ff4302d1  sub      sp, sp, #0x90
0000000002644cc4  fc1b00f9  str      x28, [sp, #0x30]
0000000002644cc8  fb6b04a9  stp      x27, x26, [sp, #0x40]
0000000002644ccc  f96305a9  stp      x25, x24, [sp, #0x50]
0000000002644cd0  f75b06a9  stp      x23, x22, [sp, #0x60]
0000000002644cd4  f55307a9  stp      x21, x20, [sp, #0x70]
0000000002644cd8  f37b08a9  stp      x19, x30, [sp, #0x80]
0000000002644cdc  5c4205b0  adrp     x28, #0xce8d000
0000000002644ce0  bb0505d0  adrp     x27, #0xc6fa000
0000000002644ce4  88335139  ldrb     w8, [x28, #0x44c]
0000000002644ce8  7b8743f9  ldr      x27, [x27, #0x708]
0000000002644cec  f903072a  mov      w25, w7
0000000002644cf0  f603062a  mov      w22, w6
0000000002644cf4  f703052a  mov      w23, w5
0000000002644cf8  f803042a  mov      w24, w4
0000000002644cfc  f30303aa  mov      x19, x3
0000000002644d00  f403022a  mov      w20, w2
0000000002644d04  fa03012a  mov      w26, w1
0000000002644d08  f50300aa  mov      x21, x0
0000000002644d0c  c8000037  tbnz     w8, #0, #0x2644d24
0000000002644d10  a00505d0  adrp     x0, #0xc6fa000
0000000002644d14  008443f9  ldr      x0, [x0, #0x708]
0000000002644d18  12e5f497  bl       #0x237e160
0000000002644d1c  28008052  mov      w8, #1
0000000002644d20  88331139  strb     w8, [x28, #0x44c]
0000000002644d24  680340f9  ldr      x8, [x27]
0000000002644d28  ff1f00f9  str      xzr, [sp, #0x38]
0000000002644d2c  085d40f9  ldr      x8, [x8, #0xb8]
0000000002644d30  007d40f9  ldr      x0, [x8, #0xf8]
0000000002644d34  a00100b4  cbz      x0, #0x2644d68
0000000002644d38  28030012  and      w8, w25, #1
0000000002644d3c  05030012  and      w5, w24, #1
0000000002644d40  e6020012  and      w6, w23, #1
0000000002644d44  c7020012  and      w7, w22, #1
0000000002644d48  e10315aa  mov      x1, x21
0000000002644d4c  e2031a2a  mov      w2, w26
0000000002644d50  e303142a  mov      w3, w20
0000000002644d54  e40313aa  mov      x4, x19
0000000002644d58  ff0700f9  str      xzr, [sp, #8]
0000000002644d5c  e8030039  strb     w8, [sp]
0000000002644d60  6192a694  bl       #0x4fe96e4 ; XLua.DelegateBridge.__Gen_Delegate_Imp2982
0000000002644d64  14000014  b        #0x2644db4
0000000002644d68  e00315aa  mov      x0, x21
0000000002644d6c  e1031a2a  mov      w1, w26
0000000002644d70  1a000094  bl       #0x2644dd8 ; Torappu.Battle.Deck.FindCard
0000000002644d74  e10300aa  mov      x1, x0
0000000002644d78  28030012  and      w8, w25, #1
0000000002644d7c  04030012  and      w4, w24, #1
0000000002644d80  e5020012  and      w5, w23, #1
0000000002644d84  c6020012  and      w6, w22, #1
0000000002644d88  e7e30091  add      x7, sp, #0x38
0000000002644d8c  e00315aa  mov      x0, x21
0000000002644d90  e203142a  mov      w2, w20
0000000002644d94  e30313aa  mov      x3, x19
0000000002644d98  ff1f00f9  str      xzr, [sp, #0x38]
0000000002644d9c  ff830039  strb     wzr, [sp, #0x20]
0000000002644da0  ff630039  strb     wzr, [sp, #0x18]
0000000002644da4  ff430039  strb     wzr, [sp, #0x10]
0000000002644da8  e8030039  strb     w8, [sp]
0000000002644dac  ff230039  strb     wzr, [sp, #8]
0000000002644db0  36000094  bl       #0x2644e88 ; Torappu.Battle.Deck.SpawnCharacterOrToken
0000000002644db4  f37b48a9  ldp      x19, x30, [sp, #0x80]
0000000002644db8  f55347a9  ldp      x21, x20, [sp, #0x70]
0000000002644dbc  f75b46a9  ldp      x23, x22, [sp, #0x60]
0000000002644dc0  f96345a9  ldp      x25, x24, [sp, #0x50]
0000000002644dc4  fb6b44a9  ldp      x27, x26, [sp, #0x40]
0000000002644dc8  fc1b40f9  ldr      x28, [sp, #0x30]
0000000002644dcc  00000012  and      w0, w0, #1
0000000002644dd0  ff430291  add      sp, sp, #0x90
0000000002644dd4  c0035fd6  ret      
