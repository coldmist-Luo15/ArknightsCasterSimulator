; candidate: Torappu.Battle.Character.PlayBornAnimationAndEffect
; image=Assembly-CSharp.dll metadata_id=75933 token=0x601289e
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000029b6c04  ff8301d1  sub      sp, sp, #0x60
00000000029b6c08  e923016d  stp      d9, d8, [sp, #0x10]
00000000029b6c0c  f96302a9  stp      x25, x24, [sp, #0x20]
00000000029b6c10  f75b03a9  stp      x23, x22, [sp, #0x30]
00000000029b6c14  f55304a9  stp      x21, x20, [sp, #0x40]
00000000029b6c18  f37b05a9  stp      x19, x30, [sp, #0x50]
00000000029b6c1c  d82605b0  adrp     x24, #0xce8f000
00000000029b6c20  77ec04d0  adrp     x23, #0xc744000
00000000029b6c24  08cb5039  ldrb     w8, [x24, #0x432]
00000000029b6c28  f7de46f9  ldr      x23, [x23, #0xdb8]
00000000029b6c2c  f403032a  mov      w20, w3
00000000029b6c30  f60302aa  mov      x22, x2
00000000029b6c34  f50301aa  mov      x21, x1
00000000029b6c38  f30300aa  mov      x19, x0
00000000029b6c3c  08030037  tbnz     w8, #0, #0x29b6c9c
00000000029b6c40  60ec04d0  adrp     x0, #0xc744000
00000000029b6c44  00dc46f9  ldr      x0, [x0, #0xdb8]
00000000029b6c48  461de797  bl       #0x237e160
00000000029b6c4c  00e504d0  adrp     x0, #0xc658000
00000000029b6c50  00f443f9  ldr      x0, [x0, #0x7e8]
00000000029b6c54  431de797  bl       #0x237e160
00000000029b6c58  60e804b0  adrp     x0, #0xc6c3000
00000000029b6c5c  00b047f9  ldr      x0, [x0, #0xf60]
00000000029b6c60  401de797  bl       #0x237e160
00000000029b6c64  e0ea0490  adrp     x0, #0xc712000
00000000029b6c68  002c40f9  ldr      x0, [x0, #0x58]
00000000029b6c6c  3d1de797  bl       #0x237e160
00000000029b6c70  c0e204f0  adrp     x0, #0xc611000
00000000029b6c74  007047f9  ldr      x0, [x0, #0xee0]
00000000029b6c78  3a1de797  bl       #0x237e160
00000000029b6c7c  a0e704d0  adrp     x0, #0xc6ac000
00000000029b6c80  00a843f9  ldr      x0, [x0, #0x750]
00000000029b6c84  371de797  bl       #0x237e160
00000000029b6c88  40ea04d0  adrp     x0, #0xc700000
00000000029b6c8c  00ec44f9  ldr      x0, [x0, #0x9d8]
00000000029b6c90  341de797  bl       #0x237e160
00000000029b6c94  28008052  mov      w8, #1
00000000029b6c98  08cb1039  strb     w8, [x24, #0x432]
00000000029b6c9c  e00240f9  ldr      x0, [x23]
00000000029b6ca0  ff0f00b9  str      wzr, [sp, #0xc]
00000000029b6ca4  08e040b9  ldr      w8, [x0, #0xe0]
00000000029b6ca8  68000035  cbnz     w8, #0x29b6cb4
00000000029b6cac  6d1de797  bl       #0x237e260
00000000029b6cb0  e00240f9  ldr      x0, [x23]
00000000029b6cb4  085c40f9  ldr      x8, [x0, #0xb8]
00000000029b6cb8  00c141f9  ldr      x0, [x8, #0x380]
00000000029b6cbc  000100b4  cbz      x0, #0x29b6cdc
00000000029b6cc0  84020012  and      w4, w20, #1
00000000029b6cc4  e10313aa  mov      x1, x19
00000000029b6cc8  e20315aa  mov      x2, x21
00000000029b6ccc  e30316aa  mov      x3, x22
00000000029b6cd0  e5031faa  mov      x5, xzr
00000000029b6cd4  d4499a94  bl       #0x5049424 ; XLua.DelegateBridge.__Gen_Delegate_Imp3664
00000000029b6cd8  67000014  b        #0x29b6e74
00000000029b6cdc  58ea04d0  adrp     x24, #0xc700000
00000000029b6ce0  19e604b0  adrp     x25, #0xc677000
00000000029b6ce4  18ef44f9  ldr      x24, [x24, #0x9d8]
00000000029b6ce8  396b43f9  ldr      x25, [x25, #0x6d0]
00000000029b6cec  170340f9  ldr      x23, [x24]
00000000029b6cf0  28034039  ldrb     w8, [x25]
00000000029b6cf4  68000034  cbz      w8, #0x29b6d00
00000000029b6cf8  600240f9  ldr      x0, [x19]
00000000029b6cfc  b94be897  bl       #0x23c9be0
00000000029b6d00  680240f9  ldr      x8, [x19]
00000000029b6d04  e2330091  add      x2, sp, #0xc
00000000029b6d08  e00313aa  mov      x0, x19
00000000029b6d0c  e10317aa  mov      x1, x23
00000000029b6d10  09e943f9  ldr      x9, [x8, #0x7d0]
00000000029b6d14  03ed43f9  ldr      x3, [x8, #0x7d8]
00000000029b6d18  20013fd6  blr      x9
00000000029b6d1c  20040036  tbz      w0, #0, #0x29b6da0
00000000029b6d20  17e504d0  adrp     x23, #0xc658000
00000000029b6d24  f7f643f9  ldr      x23, [x23, #0x7e8]
00000000029b6d28  684e4b39  ldrb     w8, [x19, #0x2d3]
00000000029b6d2c  e00f40bd  ldr      s0, [sp, #0xc]
00000000029b6d30  29034039  ldrb     w9, [x25]
00000000029b6d34  160340f9  ldr      x22, [x24]
00000000029b6d38  1f010071  cmp      w8, #0
00000000029b6d3c  01102e1e  fmov     s1, #1.00000000
00000000029b6d40  080c211e  fcsel    s8, s0, s1, eq
00000000029b6d44  69000034  cbz      w9, #0x29b6d50
00000000029b6d48  600240f9  ldr      x0, [x19]
00000000029b6d4c  a54be897  bl       #0x23c9be0
00000000029b6d50  680240f9  ldr      x8, [x19]
00000000029b6d54  22008052  mov      w2, #1
00000000029b6d58  e00313aa  mov      x0, x19
00000000029b6d5c  e10316aa  mov      x1, x22
00000000029b6d60  09d943f9  ldr      x9, [x8, #0x7b0]
00000000029b6d64  04dd43f9  ldr      x4, [x8, #0x7b8]
00000000029b6d68  001da84e  mov      v0.16b, v8.16b
00000000029b6d6c  e3031f2a  mov      w3, wzr
00000000029b6d70  20013fd6  blr      x9
00000000029b6d74  e00240f9  ldr      x0, [x23]
00000000029b6d78  091ca04e  mov      v9.16b, v0.16b
00000000029b6d7c  08e040b9  ldr      w8, [x0, #0xe0]
00000000029b6d80  48000035  cbnz     w8, #0x29b6d88
00000000029b6d84  371de797  bl       #0x237e260
00000000029b6d88  201da94e  mov      v0.16b, v9.16b
00000000029b6d8c  e0031faa  mov      x0, xzr
00000000029b6d90  9664ad95  bl       #0x950ffe8 ; Torappu.FP.op_Implicit
00000000029b6d94  a00200f9  str      x0, [x21]
00000000029b6d98  f4000036  tbz      w20, #0, #0x29b6db4
00000000029b6d9c  33000014  b        #0x29b6e68
00000000029b6da0  e00316aa  mov      x0, x22
00000000029b6da4  e1031faa  mov      x1, xzr
00000000029b6da8  5512ad95  bl       #0x94fb6fc ; Torappu.CallbackExtensions.NullableInvoke
00000000029b6dac  08102e1e  fmov     s8, #1.00000000
00000000029b6db0  d4050037  tbnz     w20, #0, #0x29b6e68
00000000029b6db4  e00313aa  mov      x0, x19
00000000029b6db8  37000094  bl       #0x29b6e94 ; Torappu.Battle.Character.GetStartEffect
00000000029b6dbc  e1031faa  mov      x1, xzr
00000000029b6dc0  f40300aa  mov      x20, x0
00000000029b6dc4  05698795  bl       #0x8b911d8
00000000029b6dc8  00050037  tbnz     w0, #0, #0x29b6e68
00000000029b6dcc  688e4d39  ldrb     w8, [x19, #0x363]
00000000029b6dd0  28020034  cbz      w8, #0x29b6e14
00000000029b6dd4  e8ea0490  adrp     x8, #0xc712000
00000000029b6dd8  082d40f9  ldr      x8, [x8, #0x58]
00000000029b6ddc  75621091  add      x21, x19, #0x418
00000000029b6de0  e00315aa  mov      x0, x21
00000000029b6de4  010140f9  ldr      x1, [x8]
00000000029b6de8  d3fb4495  bl       #0x7af5d34
00000000029b6dec  40010036  tbz      w0, #0, #0x29b6e14
00000000029b6df0  68e804b0  adrp     x8, #0xc6c3000
00000000029b6df4  08b147f9  ldr      x8, [x8, #0xf60]
00000000029b6df8  e00315aa  mov      x0, x21
00000000029b6dfc  010140f9  ldr      x1, [x8]
00000000029b6e00  50fd4495  bl       #0x7af6340
00000000029b6e04  600400b4  cbz      x0, #0x29b6e90
00000000029b6e08  21008052  mov      w1, #1
00000000029b6e0c  e2031faa  mov      x2, xzr
00000000029b6e10  d6f11e94  bl       #0x3173568 ; Torappu.Battle.Effects.Effect.FinishMe
00000000029b6e14  a8e704d0  adrp     x8, #0xc6ac000
00000000029b6e18  08a943f9  ldr      x8, [x8, #0x750]
00000000029b6e1c  000140f9  ldr      x0, [x8]
00000000029b6e20  7b775595  bl       #0x7f14c0c
00000000029b6e24  600300b4  cbz      x0, #0x29b6e90
00000000029b6e28  d5e204f0  adrp     x21, #0xc611000
00000000029b6e2c  b57247f9  ldr      x21, [x21, #0xee0]
00000000029b6e30  e10314aa  mov      x1, x20
00000000029b6e34  e20313aa  mov      x2, x19
00000000029b6e38  e30313aa  mov      x3, x19
00000000029b6e3c  001da84e  mov      v0.16b, v8.16b
00000000029b6e40  e4031faa  mov      x4, xzr
00000000029b6e44  bbd4ef97  bl       #0x25ac130 ; Torappu.Battle.BattleController.CreateEffect
00000000029b6e48  a10240f9  ldr      x1, [x21]
00000000029b6e4c  d0fd4495  bl       #0x7af658c
00000000029b6e50  68621091  add      x8, x19, #0x418
00000000029b6e54  600e02f9  str      x0, [x19, #0x418]
00000000029b6e58  611202f9  str      x1, [x19, #0x420]
00000000029b6e5c  e00308aa  mov      x0, x8
00000000029b6e60  e1031faa  mov      x1, xzr
00000000029b6e64  ac1ce797  bl       #0x237e114
00000000029b6e68  e00313aa  mov      x0, x19
00000000029b6e6c  001da84e  mov      v0.16b, v8.16b
00000000029b6e70  ab000094  bl       #0x29b711c ; Torappu.Battle.Character._PlayUniEquipEffect
00000000029b6e74  f37b45a9  ldp      x19, x30, [sp, #0x50]
00000000029b6e78  f55344a9  ldp      x21, x20, [sp, #0x40]
00000000029b6e7c  f75b43a9  ldp      x23, x22, [sp, #0x30]
00000000029b6e80  f96342a9  ldp      x25, x24, [sp, #0x20]
00000000029b6e84  e923416d  ldp      d9, d8, [sp, #0x10]
00000000029b6e88  ff830191  add      sp, sp, #0x60
00000000029b6e8c  c0035fd6  ret      
00000000029b6e90  fd1ce797  bl       #0x237e284
