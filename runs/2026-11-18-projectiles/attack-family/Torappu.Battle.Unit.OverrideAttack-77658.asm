; candidate: Torappu.Battle.Unit.OverrideAttack
; image=Assembly-CSharp.dll metadata_id=77658 token=0x6012f5b
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002a4d90c  f80f1cf8  str      x24, [sp, #-0x40]!
0000000002a4d910  f75b01a9  stp      x23, x22, [sp, #0x10]
0000000002a4d914  f55302a9  stp      x21, x20, [sp, #0x20]
0000000002a4d918  f37b03a9  stp      x19, x30, [sp, #0x30]
0000000002a4d91c  162205d0  adrp     x22, #0xce8f000
0000000002a4d920  78e20490  adrp     x24, #0xc699000
0000000002a4d924  c8de6839  ldrb     w8, [x22, #0xa37]
0000000002a4d928  18bb40f9  ldr      x24, [x24, #0x170]
0000000002a4d92c  f703032a  mov      w23, w3
0000000002a4d930  f50302aa  mov      x21, x2
0000000002a4d934  f40301aa  mov      x20, x1
0000000002a4d938  f30300aa  mov      x19, x0
0000000002a4d93c  28010037  tbnz     w8, #0, #0x2a4d960
0000000002a4d940  80e204b0  adrp     x0, #0xc69e000
0000000002a4d944  00b042f9  ldr      x0, [x0, #0x560]
0000000002a4d948  06c2e497  bl       #0x237e160
0000000002a4d94c  60e20490  adrp     x0, #0xc699000
0000000002a4d950  00b840f9  ldr      x0, [x0, #0x170]
0000000002a4d954  03c2e497  bl       #0x237e160
0000000002a4d958  28008052  mov      w8, #1
0000000002a4d95c  c8de2839  strb     w8, [x22, #0xa37]
0000000002a4d960  080340f9  ldr      x8, [x24]
0000000002a4d964  085d40f9  ldr      x8, [x8, #0xb8]
0000000002a4d968  007541f9  ldr      x0, [x8, #0x2e8]
0000000002a4d96c  600100b4  cbz      x0, #0x2a4d998
0000000002a4d970  e4020012  and      w4, w23, #1
0000000002a4d974  e10313aa  mov      x1, x19
0000000002a4d978  e20314aa  mov      x2, x20
0000000002a4d97c  e30315aa  mov      x3, x21
0000000002a4d980  f37b43a9  ldp      x19, x30, [sp, #0x30]
0000000002a4d984  f55342a9  ldp      x21, x20, [sp, #0x20]
0000000002a4d988  f75b41a9  ldp      x23, x22, [sp, #0x10]
0000000002a4d98c  e5031faa  mov      x5, xzr
0000000002a4d990  f80744f8  ldr      x24, [sp], #0x40
0000000002a4d994  5f2c9114  b        #0x4e98b10 ; XLua.DelegateBridge.__Gen_Delegate_Imp539
0000000002a4d998  76220891  add      x22, x19, #0x208
0000000002a4d99c  b7020036  tbz      w23, #0, #0x2a4d9f0
0000000002a4d9a0  88e204b0  adrp     x8, #0xc69e000
0000000002a4d9a4  08b142f9  ldr      x8, [x8, #0x560]
0000000002a4d9a8  d50240f9  ldr      x21, [x22]
0000000002a4d9ac  000140f9  ldr      x0, [x8]
0000000002a4d9b0  08e040b9  ldr      w8, [x0, #0xe0]
0000000002a4d9b4  48000035  cbnz     w8, #0x2a4d9bc
0000000002a4d9b8  2ac2e497  bl       #0x237e260
0000000002a4d9bc  e00315aa  mov      x0, x21
0000000002a4d9c0  e10314aa  mov      x1, x20
0000000002a4d9c4  e2031faa  mov      x2, xzr
0000000002a4d9c8  d05ab595  bl       #0x97a4508
0000000002a4d9cc  a0020036  tbz      w0, #0, #0x2a4da20
0000000002a4d9d0  e00316aa  mov      x0, x22
0000000002a4d9d4  e1031faa  mov      x1, xzr
0000000002a4d9d8  7f0601f9  str      xzr, [x19, #0x208]
0000000002a4d9dc  cec1e497  bl       #0x237e114
0000000002a4d9e0  60420891  add      x0, x19, #0x210
0000000002a4d9e4  7f0a01f9  str      xzr, [x19, #0x210]
0000000002a4d9e8  e1031faa  mov      x1, xzr
0000000002a4d9ec  08000014  b        #0x2a4da0c
0000000002a4d9f0  e00316aa  mov      x0, x22
0000000002a4d9f4  e10314aa  mov      x1, x20
0000000002a4d9f8  740601f9  str      x20, [x19, #0x208]
0000000002a4d9fc  c6c1e497  bl       #0x237e114
0000000002a4da00  60420891  add      x0, x19, #0x210
0000000002a4da04  e10315aa  mov      x1, x21
0000000002a4da08  750a01f9  str      x21, [x19, #0x210]
0000000002a4da0c  f37b43a9  ldp      x19, x30, [sp, #0x30]
0000000002a4da10  f55342a9  ldp      x21, x20, [sp, #0x20]
0000000002a4da14  f75b41a9  ldp      x23, x22, [sp, #0x10]
0000000002a4da18  f80744f8  ldr      x24, [sp], #0x40
0000000002a4da1c  bec1e417  b        #0x237e114
0000000002a4da20  f37b43a9  ldp      x19, x30, [sp, #0x30]
0000000002a4da24  f55342a9  ldp      x21, x20, [sp, #0x20]
0000000002a4da28  f75b41a9  ldp      x23, x22, [sp, #0x10]
0000000002a4da2c  f80744f8  ldr      x24, [sp], #0x40
0000000002a4da30  c0035fd6  ret      
