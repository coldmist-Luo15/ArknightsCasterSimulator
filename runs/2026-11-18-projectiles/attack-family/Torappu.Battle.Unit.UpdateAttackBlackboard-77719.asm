; candidate: Torappu.Battle.Unit.UpdateAttackBlackboard
; image=Assembly-CSharp.dll metadata_id=77719 token=0x6012f98
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002a55164  f75bbda9  stp      x23, x22, [sp, #-0x30]!
0000000002a55168  f55301a9  stp      x21, x20, [sp, #0x10]
0000000002a5516c  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000002a55170  d62105d0  adrp     x22, #0xce8f000
0000000002a55174  37e20490  adrp     x23, #0xc699000
0000000002a55178  c8d26939  ldrb     w8, [x22, #0xa74]
0000000002a5517c  f7ba40f9  ldr      x23, [x23, #0x170]
0000000002a55180  f503022a  mov      w21, w2
0000000002a55184  f30301aa  mov      x19, x1
0000000002a55188  f40300aa  mov      x20, x0
0000000002a5518c  28010037  tbnz     w8, #0, #0x2a551b0
0000000002a55190  80de04f0  adrp     x0, #0xc628000
0000000002a55194  008c43f9  ldr      x0, [x0, #0x718]
0000000002a55198  f2a3e497  bl       #0x237e160
0000000002a5519c  20e20490  adrp     x0, #0xc699000
0000000002a551a0  00b840f9  ldr      x0, [x0, #0x170]
0000000002a551a4  efa3e497  bl       #0x237e160
0000000002a551a8  28008052  mov      w8, #1
0000000002a551ac  c8d22939  strb     w8, [x22, #0xa74]
0000000002a551b0  e80240f9  ldr      x8, [x23]
0000000002a551b4  085d40f9  ldr      x8, [x8, #0xb8]
0000000002a551b8  006942f9  ldr      x0, [x8, #0x4d0]
0000000002a551bc  200100b4  cbz      x0, #0x2a551e0
0000000002a551c0  e10314aa  mov      x1, x20
0000000002a551c4  e20313aa  mov      x2, x19
0000000002a551c8  e303152a  mov      w3, w21
0000000002a551cc  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002a551d0  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002a551d4  e4031faa  mov      x4, xzr
0000000002a551d8  f75bc3a8  ldp      x23, x22, [sp], #0x30
0000000002a551dc  0b5d9014  b        #0x4e6c608 ; XLua.DelegateBridge.__Gen_Delegate_Imp192
0000000002a551e0  b502f837  tbnz     w21, #0x1f, #0x2a55234
0000000002a551e4  88de04f0  adrp     x8, #0xc628000
0000000002a551e8  088d43f9  ldr      x8, [x8, #0x718]
0000000002a551ec  80d240f9  ldr      x0, [x20, #0x1a0]
0000000002a551f0  e103152a  mov      w1, w21
0000000002a551f4  020140f9  ldr      x2, [x8]
0000000002a551f8  52ebe494  bl       #0x638ff40
0000000002a551fc  00040036  tbz      w0, #0, #0x2a5527c
0000000002a55200  88d240f9  ldr      x8, [x20, #0x1a0]
0000000002a55204  680400b4  cbz      x8, #0x2a55290
0000000002a55208  091940b9  ldr      w9, [x8, #0x18]
0000000002a5520c  3f01156b  cmp      w9, w21
0000000002a55210  e9030054  b.ls     #0x2a5528c
0000000002a55214  08cd358b  add      x8, x8, w21, sxtw #3
0000000002a55218  011140f9  ldr      x1, [x8, #0x20]
0000000002a5521c  e00314aa  mov      x0, x20
0000000002a55220  e20313aa  mov      x2, x19
0000000002a55224  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002a55228  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002a5522c  f75bc3a8  ldp      x23, x22, [sp], #0x30
0000000002a55230  19000014  b        #0x2a55294 ; Torappu.Battle.Unit._UpdateModeAttackBlackboard
0000000002a55234  95d240f9  ldr      x21, [x20, #0x1a0]
0000000002a55238  d50200b4  cbz      x21, #0x2a55290
0000000002a5523c  a80e40f9  ldr      x8, [x21, #0x18]
0000000002a55240  1f050071  cmp      w8, #1
0000000002a55244  cb010054  b.lt     #0x2a5527c
0000000002a55248  f6031faa  mov      x22, xzr
0000000002a5524c  087d4092  and      x8, x8, #0xffffffff
0000000002a55250  b7820091  add      x23, x21, #0x20
0000000002a55254  df4228eb  cmp      x22, w8, uxtw
0000000002a55258  a2010054  b.hs     #0x2a5528c
0000000002a5525c  e17a76f8  ldr      x1, [x23, x22, lsl #3]
0000000002a55260  e00314aa  mov      x0, x20
0000000002a55264  e20313aa  mov      x2, x19
0000000002a55268  0b000094  bl       #0x2a55294 ; Torappu.Battle.Unit._UpdateModeAttackBlackboard
0000000002a5526c  a81a40b9  ldr      w8, [x21, #0x18]
0000000002a55270  d6060091  add      x22, x22, #1
0000000002a55274  dfc228eb  cmp      x22, w8, sxtw
0000000002a55278  ebfeff54  b.lt     #0x2a55254
0000000002a5527c  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002a55280  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002a55284  f75bc3a8  ldp      x23, x22, [sp], #0x30
0000000002a55288  c0035fd6  ret      
0000000002a5528c  00a4e497  bl       #0x237e28c
0000000002a55290  fda3e497  bl       #0x237e284
