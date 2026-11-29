; candidate: Torappu.Battle.Projectile.OnProjectileStop
; image=Assembly-CSharp.dll metadata_id=71366 token=0x60116c7
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002847db4  ea0f1bfc  str      d10, [sp, #-0x50]!
0000000002847db8  e9a3006d  stp      d9, d8, [sp, #8]
0000000002847dbc  f80f00f9  str      x24, [sp, #0x18]
0000000002847dc0  f75b02a9  stp      x23, x22, [sp, #0x20]
0000000002847dc4  f55303a9  stp      x21, x20, [sp, #0x30]
0000000002847dc8  f37b04a9  stp      x19, x30, [sp, #0x40]
0000000002847dcc  343205f0  adrp     x20, #0xce8e000
0000000002847dd0  15f30490  adrp     x21, #0xc6a7000
0000000002847dd4  88ca5939  ldrb     w8, [x20, #0x672]
0000000002847dd8  b51a40f9  ldr      x21, [x21, #0x30]
0000000002847ddc  f30300aa  mov      x19, x0
0000000002847de0  88010037  tbnz     w8, #0, #0x2847e10
0000000002847de4  e0f604f0  adrp     x0, #0xc726000
0000000002847de8  003842f9  ldr      x0, [x0, #0x470]
0000000002847dec  ddd8ec97  bl       #0x237e160
0000000002847df0  00f30490  adrp     x0, #0xc6a7000
0000000002847df4  001840f9  ldr      x0, [x0, #0x30]
0000000002847df8  dad8ec97  bl       #0x237e160
0000000002847dfc  a0f504b0  adrp     x0, #0xc6fc000
0000000002847e00  006441f9  ldr      x0, [x0, #0x2c8]
0000000002847e04  d7d8ec97  bl       #0x237e160
0000000002847e08  28008052  mov      w8, #1
0000000002847e0c  88ca1939  strb     w8, [x20, #0x672]
0000000002847e10  a80240f9  ldr      x8, [x21]
0000000002847e14  085d40f9  ldr      x8, [x8, #0xb8]
0000000002847e18  001141f9  ldr      x0, [x8, #0x220]
0000000002847e1c  400100b4  cbz      x0, #0x2847e44
0000000002847e20  e10313aa  mov      x1, x19
0000000002847e24  f37b44a9  ldp      x19, x30, [sp, #0x40]
0000000002847e28  f55343a9  ldp      x21, x20, [sp, #0x30]
0000000002847e2c  f75b42a9  ldp      x23, x22, [sp, #0x20]
0000000002847e30  f80f40f9  ldr      x24, [sp, #0x18]
0000000002847e34  e9a3406d  ldp      d9, d8, [sp, #8]
0000000002847e38  e2031faa  mov      x2, xzr
0000000002847e3c  ea0745fc  ldr      d10, [sp], #0x50
0000000002847e40  0b429814  b        #0x4e5866c ; XLua.DelegateBridge.__Gen_Delegate_Imp27
0000000002847e44  95f10490  adrp     x21, #0xc677000
0000000002847e48  68964239  ldrb     w8, [x19, #0xa5]
0000000002847e4c  b56a43f9  ldr      x21, [x21, #0x6d0]
0000000002847e50  28030035  cbnz     w8, #0x2847eb4
0000000002847e54  a8024039  ldrb     w8, [x21]
0000000002847e58  68000034  cbz      w8, #0x2847e64
0000000002847e5c  600240f9  ldr      x0, [x19]
0000000002847e60  6007ee97  bl       #0x23c9be0
0000000002847e64  680240f9  ldr      x8, [x19]
0000000002847e68  e00313aa  mov      x0, x19
0000000002847e6c  09f941f9  ldr      x9, [x8, #0x3f0]
0000000002847e70  01fd41f9  ldr      x1, [x8, #0x3f8]
0000000002847e74  20013fd6  blr      x9
0000000002847e78  60000036  tbz      w0, #0, #0x2847e84
0000000002847e7c  e00313aa  mov      x0, x19
0000000002847e80  5f440094  bl       #0x2858ffc ; Torappu.Battle.Projectile._DealHitTraceTarget
0000000002847e84  a8024039  ldrb     w8, [x21]
0000000002847e88  68000034  cbz      w8, #0x2847e94
0000000002847e8c  600240f9  ldr      x0, [x19]
0000000002847e90  5407ee97  bl       #0x23c9be0
0000000002847e94  680240f9  ldr      x8, [x19]
0000000002847e98  e00313aa  mov      x0, x19
0000000002847e9c  090942f9  ldr      x9, [x8, #0x410]
0000000002847ea0  010d42f9  ldr      x1, [x8, #0x418]
0000000002847ea4  20013fd6  blr      x9
0000000002847ea8  60000036  tbz      w0, #0, #0x2847eb4
0000000002847eac  e00313aa  mov      x0, x19
0000000002847eb0  81440094  bl       #0x28590b4 ; Torappu.Battle.Projectile.OnProjectileReached
0000000002847eb4  603240f9  ldr      x0, [x19, #0x60]
0000000002847eb8  800300b4  cbz      x0, #0x2847f28
0000000002847ebc  c5440094  bl       #0x28591d0 ; .ActionController.OnProjectileStop
0000000002847ec0  68a640f9  ldr      x8, [x19, #0x148]
0000000002847ec4  280300b4  cbz      x8, #0x2847f28
0000000002847ec8  f7f604f0  adrp     x23, #0xc726000
0000000002847ecc  b6f504b0  adrp     x22, #0xc6fc000
0000000002847ed0  f73a42f9  ldr      x23, [x23, #0x470]
0000000002847ed4  d66641f9  ldr      x22, [x22, #0x2c8]
0000000002847ed8  f8031faa  mov      x24, xzr
0000000002847edc  091940b9  ldr      w9, [x8, #0x18]
0000000002847ee0  1f03096b  cmp      w24, w9
0000000002847ee4  4a020054  b.ge     #0x2847f2c
0000000002847ee8  1f03096b  cmp      w24, w9
0000000002847eec  c2070054  b.hs     #0x2847fe4
0000000002847ef0  080d188b  add      x8, x8, x24, lsl #3
0000000002847ef4  141140f9  ldr      x20, [x8, #0x20]
0000000002847ef8  940100b4  cbz      x20, #0x2847f28
0000000002847efc  a8024039  ldrb     w8, [x21]
0000000002847f00  68000034  cbz      w8, #0x2847f0c
0000000002847f04  800240f9  ldr      x0, [x20]
0000000002847f08  3607ee97  bl       #0x23c9be0
0000000002847f0c  880240f9  ldr      x8, [x20]
0000000002847f10  e00314aa  mov      x0, x20
0000000002847f14  09055ba9  ldp      x9, x1, [x8, #0x1b0]
0000000002847f18  20013fd6  blr      x9
0000000002847f1c  68a640f9  ldr      x8, [x19, #0x148]
0000000002847f20  18070091  add      x24, x24, #1
0000000002847f24  c8fdffb5  cbnz     x8, #0x2847edc
0000000002847f28  d7d8ec97  bl       #0x237e284
0000000002847f2c  606640f9  ldr      x0, [x19, #0xc8]
0000000002847f30  400000b4  cbz      x0, #0x2847f38
0000000002847f34  77450094  bl       #0x2859510 ; .ExtraFollowEffectManager.ClearOnProjectileStop
0000000002847f38  e00313aa  mov      x0, x19
0000000002847f3c  9d450094  bl       #0x28595b0 ; Torappu.Battle.Projectile.ClearMainEffectIfNot
0000000002847f40  68d240b9  ldr      w8, [x19, #0xd0]
0000000002847f44  1f090071  cmp      w8, #2
0000000002847f48  01010054  b.ne     #0x2847f68
0000000002847f4c  f37b44a9  ldp      x19, x30, [sp, #0x40]
0000000002847f50  f55343a9  ldp      x21, x20, [sp, #0x30]
0000000002847f54  f75b42a9  ldp      x23, x22, [sp, #0x20]
0000000002847f58  f80f40f9  ldr      x24, [sp, #0x18]
0000000002847f5c  e9a3406d  ldp      d9, d8, [sp, #8]
0000000002847f60  ea0745fc  ldr      d10, [sp], #0x50
0000000002847f64  c0035fd6  ret      
0000000002847f68  e00313aa  mov      x0, x19
0000000002847f6c  94060094  bl       #0x28499bc ; Torappu.Battle.Projectile.get_audioSignalKey
0000000002847f70  f40300aa  mov      x20, x0
0000000002847f74  e00313aa  mov      x0, x19
0000000002847f78  e1031faa  mov      x1, xzr
0000000002847f7c  d03e0894  bl       #0x2a57abc ; Torappu.Battle.VisualObject.get_worldPosition
0000000002847f80  e00313aa  mov      x0, x19
0000000002847f84  081ca04e  mov      v8.16b, v0.16b
0000000002847f88  291ca14e  mov      v9.16b, v1.16b
0000000002847f8c  4a1ca24e  mov      v10.16b, v2.16b
0000000002847f90  30000094  bl       #0x2848050 ; Torappu.Battle.Projectile.get_source
0000000002847f94  e80240f9  ldr      x8, [x23]
0000000002847f98  f30300aa  mov      x19, x0
0000000002847f9c  09e140b9  ldr      w9, [x8, #0xe0]
0000000002847fa0  69000035  cbnz     w9, #0x2847fac
0000000002847fa4  e00308aa  mov      x0, x8
0000000002847fa8  aed8ec97  bl       #0x237e260
0000000002847fac  c00240f9  ldr      x0, [x22]
0000000002847fb0  e10314aa  mov      x1, x20
0000000002847fb4  001da84e  mov      v0.16b, v8.16b
0000000002847fb8  211da94e  mov      v1.16b, v9.16b
0000000002847fbc  e20313aa  mov      x2, x19
0000000002847fc0  f37b44a9  ldp      x19, x30, [sp, #0x40]
0000000002847fc4  f55343a9  ldp      x21, x20, [sp, #0x30]
0000000002847fc8  f75b42a9  ldp      x23, x22, [sp, #0x20]
0000000002847fcc  f80f40f9  ldr      x24, [sp, #0x18]
0000000002847fd0  e9a3406d  ldp      d9, d8, [sp, #8]
0000000002847fd4  421daa4e  mov      v2.16b, v10.16b
0000000002847fd8  e3031faa  mov      x3, xzr
0000000002847fdc  ea0745fc  ldr      d10, [sp], #0x50
0000000002847fe0  8e96f517  b        #0x25ada18 ; Torappu.Battle.BattleController.PlayAudioAtPos
0000000002847fe4  aad8ec97  bl       #0x237e28c
