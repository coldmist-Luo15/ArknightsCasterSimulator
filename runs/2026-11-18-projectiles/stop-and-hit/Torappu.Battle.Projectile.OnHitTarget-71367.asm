; candidate: Torappu.Battle.Projectile.OnHitTarget
; image=Assembly-CSharp.dll metadata_id=71367 token=0x60116c8
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
000000000284ba38  ea0f1bfc  str      d10, [sp, #-0x50]!
000000000284ba3c  e923016d  stp      d9, d8, [sp, #0x10]
000000000284ba40  f75b02a9  stp      x23, x22, [sp, #0x20]
000000000284ba44  f55303a9  stp      x21, x20, [sp, #0x30]
000000000284ba48  f37b04a9  stp      x19, x30, [sp, #0x40]
000000000284ba4c  153205f0  adrp     x21, #0xce8e000
000000000284ba50  f6f20490  adrp     x22, #0xc6a7000
000000000284ba54  a8ce5939  ldrb     w8, [x21, #0x673]
000000000284ba58  d61a40f9  ldr      x22, [x22, #0x30]
000000000284ba5c  f40301aa  mov      x20, x1
000000000284ba60  f30300aa  mov      x19, x0
000000000284ba64  08030037  tbnz     w8, #0, #0x284bac4
000000000284ba68  c0f604f0  adrp     x0, #0xc726000
000000000284ba6c  003842f9  ldr      x0, [x0, #0x470]
000000000284ba70  bcc9ec97  bl       #0x237e160
000000000284ba74  c0f30490  adrp     x0, #0xc6c3000
000000000284ba78  00b047f9  ldr      x0, [x0, #0xf60]
000000000284ba7c  b9c9ec97  bl       #0x237e160
000000000284ba80  20f604f0  adrp     x0, #0xc712000
000000000284ba84  002c40f9  ldr      x0, [x0, #0x58]
000000000284ba88  b6c9ec97  bl       #0x237e160
000000000284ba8c  80f204f0  adrp     x0, #0xc69e000
000000000284ba90  00b042f9  ldr      x0, [x0, #0x560]
000000000284ba94  b3c9ec97  bl       #0x237e160
000000000284ba98  e0f404d0  adrp     x0, #0xc6e9000
000000000284ba9c  00c445f9  ldr      x0, [x0, #0xb88]
000000000284baa0  b0c9ec97  bl       #0x237e160
000000000284baa4  e0f20490  adrp     x0, #0xc6a7000
000000000284baa8  001840f9  ldr      x0, [x0, #0x30]
000000000284baac  adc9ec97  bl       #0x237e160
000000000284bab0  c0ed04b0  adrp     x0, #0xc604000
000000000284bab4  005446f9  ldr      x0, [x0, #0xca8]
000000000284bab8  aac9ec97  bl       #0x237e160
000000000284babc  28008052  mov      w8, #1
000000000284bac0  a8ce1939  strb     w8, [x21, #0x673]
000000000284bac4  c80240f9  ldr      x8, [x22]
000000000284bac8  085d40f9  ldr      x8, [x8, #0xb8]
000000000284bacc  001541f9  ldr      x0, [x8, #0x228]
000000000284bad0  400100b4  cbz      x0, #0x284baf8
000000000284bad4  e10313aa  mov      x1, x19
000000000284bad8  e20314aa  mov      x2, x20
000000000284badc  f37b44a9  ldp      x19, x30, [sp, #0x40]
000000000284bae0  f55343a9  ldp      x21, x20, [sp, #0x30]
000000000284bae4  f75b42a9  ldp      x23, x22, [sp, #0x20]
000000000284bae8  e923416d  ldp      d9, d8, [sp, #0x10]
000000000284baec  e3031faa  mov      x3, xzr
000000000284baf0  ea0745fc  ldr      d10, [sp], #0x50
000000000284baf4  40319814  b        #0x4e57ff4 ; XLua.DelegateBridge.__Gen_Delegate_Imp23
000000000284baf8  e00313aa  mov      x0, x19
000000000284bafc  e10314aa  mov      x1, x20
000000000284bb00  baf6ff97  bl       #0x28495e8 ; Torappu.Battle.Projectile.UpdateAlreadyHit
000000000284bb04  e00313aa  mov      x0, x19
000000000284bb08  e10314aa  mov      x1, x20
000000000284bb0c  1ff7ff97  bl       #0x2849788 ; Torappu.Battle.Projectile.OnBehavioursHitTarget
000000000284bb10  68d240b9  ldr      w8, [x19, #0xd0]
000000000284bb14  1f090071  cmp      w8, #2
000000000284bb18  e0020054  b.eq     #0x284bb74
000000000284bb1c  95f204f0  adrp     x21, #0xc69e000
000000000284bb20  b5b242f9  ldr      x21, [x21, #0x560]
000000000284bb24  e00313aa  mov      x0, x19
000000000284bb28  4af1ff97  bl       #0x2848050 ; Torappu.Battle.Projectile.get_source
000000000284bb2c  a80240f9  ldr      x8, [x21]
000000000284bb30  f50300aa  mov      x21, x0
000000000284bb34  09e140b9  ldr      w9, [x8, #0xe0]
000000000284bb38  69000035  cbnz     w9, #0x284bb44
000000000284bb3c  e00308aa  mov      x0, x8
000000000284bb40  c8c9ec97  bl       #0x237e260
000000000284bb44  e00315aa  mov      x0, x21
000000000284bb48  e1031faa  mov      x1, xzr
000000000284bb4c  e2031faa  mov      x2, xzr
000000000284bb50  6252bd95  bl       #0x97a04d8
000000000284bb54  00010036  tbz      w0, #0, #0x284bb74
000000000284bb58  e00313aa  mov      x0, x19
000000000284bb5c  3df1ff97  bl       #0x2848050 ; Torappu.Battle.Projectile.get_source
000000000284bb60  800b00b4  cbz      x0, #0x284bcd0
000000000284bb64  e10313aa  mov      x1, x19
000000000284bb68  e20314aa  mov      x2, x20
000000000284bb6c  e3031faa  mov      x3, xzr
000000000284bb70  d0c4f897  bl       #0x267ceb0 ; Torappu.Battle.Entity.OnProjectileHitTarget
000000000284bb74  603240f9  ldr      x0, [x19, #0x60]
000000000284bb78  c00a00b4  cbz      x0, #0x284bcd0
000000000284bb7c  36f604f0  adrp     x22, #0xc712000
000000000284bb80  d62e40f9  ldr      x22, [x22, #0x58]
000000000284bb84  e10314aa  mov      x1, x20
000000000284bb88  39f7ff97  bl       #0x284986c ; .ActionController.OnHitTarget
000000000284bb8c  68d240b9  ldr      w8, [x19, #0xd0]
000000000284bb90  1f090071  cmp      w8, #2
000000000284bb94  c0030054  b.eq     #0x284bc0c
000000000284bb98  d5f604f0  adrp     x21, #0xc726000
000000000284bb9c  d7ed04b0  adrp     x23, #0xc604000
000000000284bba0  b53a42f9  ldr      x21, [x21, #0x470]
000000000284bba4  f75646f9  ldr      x23, [x23, #0xca8]
000000000284bba8  e00313aa  mov      x0, x19
000000000284bbac  84f7ff97  bl       #0x28499bc ; Torappu.Battle.Projectile.get_audioSignalKey
000000000284bbb0  f40300aa  mov      x20, x0
000000000284bbb4  e00313aa  mov      x0, x19
000000000284bbb8  e1031faa  mov      x1, xzr
000000000284bbbc  c02f0894  bl       #0x2a57abc ; Torappu.Battle.VisualObject.get_worldPosition
000000000284bbc0  e00313aa  mov      x0, x19
000000000284bbc4  081ca04e  mov      v8.16b, v0.16b
000000000284bbc8  291ca14e  mov      v9.16b, v1.16b
000000000284bbcc  4a1ca24e  mov      v10.16b, v2.16b
000000000284bbd0  20f1ff97  bl       #0x2848050 ; Torappu.Battle.Projectile.get_source
000000000284bbd4  a80240f9  ldr      x8, [x21]
000000000284bbd8  f50300aa  mov      x21, x0
000000000284bbdc  09e140b9  ldr      w9, [x8, #0xe0]
000000000284bbe0  69000035  cbnz     w9, #0x284bbec
000000000284bbe4  e00308aa  mov      x0, x8
000000000284bbe8  9ec9ec97  bl       #0x237e260
000000000284bbec  e00240f9  ldr      x0, [x23]
000000000284bbf0  e10314aa  mov      x1, x20
000000000284bbf4  001da84e  mov      v0.16b, v8.16b
000000000284bbf8  211da94e  mov      v1.16b, v9.16b
000000000284bbfc  421daa4e  mov      v2.16b, v10.16b
000000000284bc00  e20315aa  mov      x2, x21
000000000284bc04  e3031faa  mov      x3, xzr
000000000284bc08  8487f597  bl       #0x25ada18 ; Torappu.Battle.BattleController.PlayAudioAtPos
000000000284bc0c  c10240f9  ldr      x1, [x22]
000000000284bc10  74e20291  add      x20, x19, #0xb8
000000000284bc14  e00314aa  mov      x0, x20
000000000284bc18  47a84a95  bl       #0x7af5d34
000000000284bc1c  e0030036  tbz      w0, #0, #0x284bc98
000000000284bc20  c8f30490  adrp     x8, #0xc6c3000
000000000284bc24  08b147f9  ldr      x8, [x8, #0xf60]
000000000284bc28  e00314aa  mov      x0, x20
000000000284bc2c  010140f9  ldr      x1, [x8]
000000000284bc30  c4a94a95  bl       #0x7af6340
000000000284bc34  200300b4  cbz      x0, #0x284bc98
000000000284bc38  e8f404d0  adrp     x8, #0xc6e9000
000000000284bc3c  69f10490  adrp     x9, #0xc677000
000000000284bc40  08c545f9  ldr      x8, [x8, #0xb88]
000000000284bc44  296943f9  ldr      x9, [x9, #0x6d0]
000000000284bc48  f40300aa  mov      x20, x0
000000000284bc4c  000040f9  ldr      x0, [x0]
000000000284bc50  010140f9  ldr      x1, [x8]
000000000284bc54  28014039  ldrb     w8, [x9]
000000000284bc58  e8000034  cbz      w8, #0x284bc74
000000000284bc5c  e3f7ed97  bl       #0x23c9be8
000000000284bc60  c0010036  tbz      w0, #0, #0x284bc98
000000000284bc64  e00314aa  mov      x0, x20
000000000284bc68  e1031faa  mov      x1, xzr
000000000284bc6c  b4782594  bl       #0x31a9f3c ; Torappu.Battle.Effects.ProjectileEffect.OnProjectileHit
000000000284bc70  0a000014  b        #0x284bc98
000000000284bc74  09c04439  ldrb     w9, [x0, #0x130]
000000000284bc78  28c04439  ldrb     w8, [x1, #0x130]
000000000284bc7c  3f01086b  cmp      w9, w8
000000000284bc80  c3000054  b.lo     #0x284bc98
000000000284bc84  096440f9  ldr      x9, [x0, #0xc8]
000000000284bc88  280d088b  add      x8, x9, x8, lsl #3
000000000284bc8c  08815ff8  ldur     x8, [x8, #-8]
000000000284bc90  1f0101eb  cmp      x8, x1
000000000284bc94  80feff54  b.eq     #0x284bc64
000000000284bc98  606640f9  ldr      x0, [x19, #0xc8]
000000000284bc9c  e00000b4  cbz      x0, #0x284bcb8
000000000284bca0  f37b44a9  ldp      x19, x30, [sp, #0x40]
000000000284bca4  f55343a9  ldp      x21, x20, [sp, #0x30]
000000000284bca8  f75b42a9  ldp      x23, x22, [sp, #0x20]
000000000284bcac  e923416d  ldp      d9, d8, [sp, #0x10]
000000000284bcb0  ea0745fc  ldr      d10, [sp], #0x50
000000000284bcb4  94360014  b        #0x2859704 ; .ExtraFollowEffectManager.ClearOnProjectileHit
000000000284bcb8  f37b44a9  ldp      x19, x30, [sp, #0x40]
000000000284bcbc  f55343a9  ldp      x21, x20, [sp, #0x30]
000000000284bcc0  f75b42a9  ldp      x23, x22, [sp, #0x20]
000000000284bcc4  e923416d  ldp      d9, d8, [sp, #0x10]
000000000284bcc8  ea0745fc  ldr      d10, [sp], #0x50
000000000284bccc  c0035fd6  ret      
000000000284bcd0  6dc9ec97  bl       #0x237e284
