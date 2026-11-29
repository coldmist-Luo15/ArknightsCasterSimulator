; candidate: Torappu.Battle.WangS3CastSkillWithLimitTimes..ctor
; image=Assembly-CSharp.dll metadata_id=73248 token=0x6011e21
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002905e58  f75bbda9  stp      x23, x22, [sp, #-0x30]!
0000000002905e5c  f55301a9  stp      x21, x20, [sp, #0x10]
0000000002905e60  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000002905e64  562c05b0  adrp     x22, #0xce8e000
0000000002905e68  77ed04f0  adrp     x23, #0xc6b4000
0000000002905e6c  95f10490  adrp     x21, #0xc735000
0000000002905e70  14ee04d0  adrp     x20, #0xc6c7000
0000000002905e74  c84e7139  ldrb     w8, [x22, #0xc53]
0000000002905e78  f72e43f9  ldr      x23, [x23, #0x658]
0000000002905e7c  b51e42f9  ldr      x21, [x21, #0x438]
0000000002905e80  94d643f9  ldr      x20, [x20, #0x7a8]
0000000002905e84  f30300aa  mov      x19, x0
0000000002905e88  88010037  tbnz     w8, #0, #0x2905eb8
0000000002905e8c  60ed04f0  adrp     x0, #0xc6b4000
0000000002905e90  002c43f9  ldr      x0, [x0, #0x658]
0000000002905e94  b3e0e997  bl       #0x237e160
0000000002905e98  00ee04d0  adrp     x0, #0xc6c7000
0000000002905e9c  00d443f9  ldr      x0, [x0, #0x7a8]
0000000002905ea0  b0e0e997  bl       #0x237e160
0000000002905ea4  80f10490  adrp     x0, #0xc735000
0000000002905ea8  001c42f9  ldr      x0, [x0, #0x438]
0000000002905eac  ade0e997  bl       #0x237e160
0000000002905eb0  28008052  mov      w8, #1
0000000002905eb4  c84e3139  strb     w8, [x22, #0xc53]
0000000002905eb8  e00240f9  ldr      x0, [x23]
0000000002905ebc  e1031f2a  mov      w1, wzr
0000000002905ec0  c3e0e997  bl       #0x237e1cc
0000000002905ec4  e10300aa  mov      x1, x0
0000000002905ec8  60620691  add      x0, x19, #0x198
0000000002905ecc  61ce00f9  str      x1, [x19, #0x198]
0000000002905ed0  91e0e997  bl       #0x237e114
0000000002905ed4  a10240f9  ldr      x1, [x21]
0000000002905ed8  60820691  add      x0, x19, #0x1a0
0000000002905edc  61d200f9  str      x1, [x19, #0x1a0]
0000000002905ee0  8de0e997  bl       #0x237e114
0000000002905ee4  e00313aa  mov      x0, x19
0000000002905ee8  e1031faa  mov      x1, xzr
0000000002905eec  c2b5ff97  bl       #0x28f35f4 ; Torappu.Battle.CastSkillWithLimitTimes..ctor
0000000002905ef0  880240f9  ldr      x8, [x20]
0000000002905ef4  085d40f9  ldr      x8, [x8, #0xb8]
0000000002905ef8  001d40f9  ldr      x0, [x8, #0x38]
0000000002905efc  e00000b4  cbz      x0, #0x2905f18
0000000002905f00  e10313aa  mov      x1, x19
0000000002905f04  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002905f08  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002905f0c  e2031faa  mov      x2, xzr
0000000002905f10  f75bc3a8  ldp      x23, x22, [sp], #0x30
0000000002905f14  d6499514  b        #0x4e5866c ; XLua.DelegateBridge.__Gen_Delegate_Imp27
0000000002905f18  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002905f1c  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002905f20  f75bc3a8  ldp      x23, x22, [sp], #0x30
0000000002905f24  c0035fd6  ret      
