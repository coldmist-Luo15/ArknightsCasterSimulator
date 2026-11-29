
; AdvancedMovement.Init metadata=86738 entry=0x2cf4120
; ---
02cf41d4  68ba40b9  ldr w8, [x19, #0xb8]
02cf41d8  69ca40b9  ldr w9, [x19, #0xc8]
02cf41dc  4ac70490  adrp x10, #0xc5dc000
02cf41e0  4a1547f9  ldr x10, [x10, #0xe28]
02cf41e4  7f420439  strb wzr, [x19, #0x110]
02cf41e8  685e01b9  str w8, [x19, #0x15c]
02cf41ec  69fe00b9  str w9, [x19, #0xfc]
02cf41f0  7fc20439  strb wzr, [x19, #0x130]
02cf41f4  400140f9  ldr x0, [x10]
02cf41f8  77e20491  add x23, x19, #0x138
02cf41fc  08e040b9  ldr w8, [x0, #0xe0]
02cf4200  48000035  cbnz w8, #0x2cf4208
02cf4204  1728da97  bl #0x237e260
02cf4208  e00317aa  mov x0, x23
02cf420c  e1031faa  mov x1, xzr

; AdvancedMovement.OnInit metadata=86746 entry=0x2cf5a58
; ---
02cf5c28  68ae40b9  ldr w8, [x19, #0xac]
02cf5c2c  608e00f9  str x0, [x19, #0x118]
02cf5c30  7fe20339  strb wzr, [x19, #0xf8]
02cf5c34  98ca04d0  adrp x24, #0xc647000
02cf5c38  180746f9  ldr x24, [x24, #0xc08]
02cf5c3c  08050051  sub w8, w8, #1
02cf5c40  1f210071  cmp w8, #8
02cf5c44  88110054  b.hi #0x2cf5e74
02cf5c48  696703d0  adrp x9, #0x99e3000
02cf5c4c  291d1791  add x9, x9, #0x5c7
02cf5c50  ca000010  adr x10, #0x2cf5c68
02cf5c54  2b696838  ldrb w11, [x9, x8]
02cf5c58  4a090b8b  add x10, x10, x11, lsl #2
02cf5c5c  08cc04d0  adrp x8, #0xc677000
02cf5c60  086943f9  ldr x8, [x8, #0x6d0]
02cf5c64  40011fd6  br x10
02cf5c68  29008052  mov w9, #1
02cf5c6c  69e20339  strb w9, [x19, #0xf8]
02cf5c70  08014039  ldrb w8, [x8]
02cf5c74  68000034  cbz w8, #0x2cf5c80
02cf5c78  600240f9  ldr x0, [x19]
02cf5c7c  d94fdb97  bl #0x23c9be0
02cf5c80  680240f9  ldr x8, [x19]
02cf5c84  e00313aa  mov x0, x19
02cf5c88  096141f9  ldr x9, [x8, #0x2c0]
02cf5c8c  016541f9  ldr x1, [x8, #0x2c8]
02cf5c90  20013fd6  blr x9
02cf5c94  68b24039  ldrb w8, [x19, #0x2c]
02cf5c98  60860b2d  stp s0, s1, [x19, #0x5c]
02cf5c9c  626600bd  str s2, [x19, #0x64]
02cf5ca0  a80e0035  cbnz w8, #0x2cf5e74

; AdvancedMovement.OnTick metadata=86739 entry=0x2cf4524
; ---
02cf45c8  e0a30191  add x0, sp, #0x68
02cf45cc  e1031faa  mov x1, xzr
02cf45d0  116ea095  bl #0x950fe14
02cf45d4  e00313aa  mov x0, x19
02cf45d8  081ca04e  mov v8.16b, v0.16b
02cf45dc  4c020094  bl #0x2cf4f0c
02cf45e0  00100036  tbz w0, #0, #0x2cf47e0
; ---
02cf460c  68ae40b9  ldr w8, [x19, #0xac]
02cf4610  16cc04f0  adrp x22, #0xc677000
02cf4614  d66a43f9  ldr x22, [x22, #0x6d0]
02cf4618  0f1ca04e  mov v15.16b, v0.16b
02cf461c  08050051  sub w8, w8, #1
02cf4620  2e1ca14e  mov v14.16b, v1.16b
02cf4624  4b1ca24e  mov v11.16b, v2.16b
02cf4628  1f210071  cmp w8, #8
02cf462c  28400054  b.hi #0x2cf4e30
02cf4630  696703f0  adrp x9, #0x99e3000
02cf4634  29f91691  add x9, x9, #0x5be
02cf4638  97ca04f0  adrp x23, #0xc647000
02cf463c  f4d104b0  adrp x20, #0xc731000
02cf4640  f70646f9  ldr x23, [x23, #0xc08]
02cf4644  0a010010  adr x10, #0x2cf4664
02cf4648  2b696838  ldrb w11, [x9, x8]
02cf464c  4a090b8b  add x10, x10, x11, lsl #2
02cf4650  946245f9  ldr x20, [x20, #0xac0]
02cf4654  da0c0590  adrp x26, #0xce8c000
02cf4658  396703f0  adrp x25, #0x99db000
02cf465c  d80c0590  adrp x24, #0xce8c000
02cf4660  40011fd6  br x10
; ---
02cf4874  c8024039  ldrb w8, [x22]
02cf4878  ef3b022d  stp s15, s14, [sp, #0x10]
02cf487c  68000034  cbz w8, #0x2cf4888
02cf4880  600240f9  ldr x0, [x19]
02cf4884  d754db97  bl #0x23c9be0
02cf4888  680240f9  ldr x8, [x19]
02cf488c  e00313aa  mov x0, x19
02cf4890  eb0f00bd  str s11, [sp, #0xc]
02cf4894  096141f9  ldr x9, [x8, #0x2c0]
02cf4898  016541f9  ldr x1, [x8, #0x2c8]
02cf489c  20013fd6  blr x9
02cf48a0  e00313aa  mov x0, x19
02cf48a4  e1031faa  mov x1, xzr
02cf48a8  0c1ca04e  mov v12.16b, v0.16b
02cf48ac  2d1ca14e  mov v13.16b, v1.16b
02cf48b0  4e1ca24e  mov v14.16b, v2.16b
02cf48b4  60860b2d  stp s0, s1, [x19, #0x5c]
02cf48b8  626600bd  str s2, [x19, #0x64]
02cf48bc  1e5eed97  bl #0x284c134
02cf48c0  48c75339  ldrb w8, [x26, #0x4f1]
02cf48c4  091ca04e  mov v9.16b, v0.16b
02cf48c8  2f1ca14e  mov v15.16b, v1.16b
02cf48cc  4a1ca24e  mov v10.16b, v2.16b
02cf48d0  c8000035  cbnz w8, #0x2cf48e8
02cf48d4  80ca04f0  adrp x0, #0xc647000
02cf48d8  000446f9  ldr x0, [x0, #0xc08]
02cf48dc  2126da97  bl #0x237e160
02cf48e0  28008052  mov w8, #1
02cf48e4  48c71339  strb w8, [x26, #0x4f1]
02cf48e8  e00240f9  ldr x0, [x23]
02cf48ec  8b39291e  fsub s11, s12, s9
02cf48f0  ac392f1e  fsub s12, s13, s15
02cf48f4  c9392a1e  fsub s9, s14, s10
02cf48f8  08e040b9  ldr w8, [x0, #0xe0]
02cf48fc  48000035  cbnz w8, #0x2cf4904
02cf4900  5826da97  bl #0x237e260
02cf4904  60092b1e  fmul s0, s11, s11
02cf4908  81092c1e  fmul s1, s12, s12
02cf490c  227f42bd  ldr s2, [x25, #0x27c]
02cf4910  0028211e  fadd s0, s0, s1
02cf4914  2109291e  fmul s1, s9, s9
02cf4918  ef1340bd  ldr s15, [sp, #0x10]
02cf491c  2028201e  fadd s0, s1, s0
02cf4920  0ac0211e  fsqrt s10, s0
02cf4924  4021221e  fcmp s10, s2
02cf4928  ed0b0054  b.le #0x2cf4aa4
02cf492c  60192a1e  fdiv s0, s11, s10
02cf4930  81192a1e  fdiv s1, s12, s10
02cf4934  22192a1e  fdiv s2, s9, s10
02cf4938  66000014  b #0x2cf4ad0
; ---
02cf4ad0  eb0f40bd  ldr s11, [sp, #0xc]
02cf4ad4  e00313aa  mov x0, x19
02cf4ad8  e1031faa  mov x1, xzr
02cf4adc  6f5ded97  bl #0x284c098
02cf4ae0  e00313aa  mov x0, x19
02cf4ae4  79faff97  bl #0x2cf34c8
02cf4ae8  e0030036  tbz w0, #0, #0x2cf4b64
; ---
02cf4b64  e00313aa  mov x0, x19
02cf4b68  91faff97  bl #0x2cf35ac
02cf4b6c  e0000036  tbz w0, #0, #0x2cf4b88
02cf4b70  605e41bd  ldr s0, [x19, #0x15c]
02cf4b74  610a5c2d  ldp s1, s2, [x19, #0xe0]
02cf4b78  e00313aa  mov x0, x19
02cf4b7c  031da84e  mov v3.16b, v8.16b
02cf4b80  43010094  bl #0x2cf508c
02cf4b84  605e01bd  str s0, [x19, #0x15c]
02cf4b88  604e40bd  ldr s0, [x19, #0x4c]
02cf4b8c  ee1740bd  ldr s14, [sp, #0x14]
02cf4b90  0820201e  fcmp s0, #0.0
02cf4b94  6d070054  b.le #0x2cf4c80
; ---
02cf4c80  e00313aa  mov x0, x19
02cf4c84  58fbff97  bl #0x2cf39e4
02cf4c88  e00313aa  mov x0, x19
02cf4c8c  091ca04e  mov v9.16b, v0.16b
02cf4c90  a7fbff97  bl #0x2cf3b2c
02cf4c94  011ca04e  mov v1.16b, v0.16b
02cf4c98  e00313aa  mov x0, x19
02cf4c9c  201da94e  mov v0.16b, v9.16b
02cf4ca0  55010094  bl #0x2cf51f4
; ---
02cf4cd8  00092c1e  fmul s0, s8, s12
02cf4cdc  4021201e  fcmp s10, s0
02cf4ce0  e9100054  b.ls #0x2cf4efc
02cf4ce4  e00313aa  mov x0, x19
02cf4ce8  e1031faa  mov x1, xzr
02cf4cec  125ded97  bl #0x284c134
02cf4cf0  e00313aa  mov x0, x19
02cf4cf4  e1031faa  mov x1, xzr
02cf4cf8  091ca04e  mov v9.16b, v0.16b
02cf4cfc  2a1ca14e  mov v10.16b, v1.16b
02cf4d00  4d1ca24e  mov v13.16b, v2.16b
02cf4d04  cb5ced97  bl #0x284c030
02cf4d08  0009201e  fmul s0, s8, s0
02cf4d0c  0109211e  fmul s1, s8, s1
02cf4d10  0209221e  fmul s2, s8, s2
02cf4d14  8009201e  fmul s0, s12, s0
02cf4d18  8109211e  fmul s1, s12, s1
02cf4d1c  8209221e  fmul s2, s12, s2
02cf4d20  2029201e  fadd s0, s9, s0
02cf4d24  4129211e  fadd s1, s10, s1
02cf4d28  a229221e  fadd s2, s13, s2
02cf4d2c  abfeff17  b #0x2cf47d8
; ---
02cf4efc  60864b2d  ldp s0, s1, [x19, #0x5c]
02cf4f00  626640bd  ldr s2, [x19, #0x64]
02cf4f04  35feff17  b #0x2cf47d8
; ---
02cf47d8  e00313aa  mov x0, x19
02cf47dc  23000014  b #0x2cf4868
; ---
02cf4868  e1031faa  mov x1, xzr
02cf486c  745eed97  bl #0x284c23c
02cf4870  70010014  b #0x2cf4e30
; ---
02cf4e60  e1031f2a  mov w1, wzr
02cf4e64  e2031faa  mov x2, xzr
02cf4e68  f467ed97  bl #0x284ee38
02cf4e6c  e00313aa  mov x0, x19
02cf4e70  e1031faa  mov x1, xzr
02cf4e74  895ced97  bl #0x284c098
02cf4e78  e00313aa  mov x0, x19
02cf4e7c  2d010094  bl #0x2cf5330
02cf4e80  a00240f9  ldr x0, [x21]
02cf4e84  08e040b9  ldr w8, [x0, #0xe0]
02cf4e88  48000035  cbnz w8, #0x2cf4e90
02cf4e8c  f524da97  bl #0x237e260
02cf4e90  001da84e  mov v0.16b, v8.16b
02cf4e94  e0031faa  mov x0, xzr
02cf4e98  546ca095  bl #0x950ffe8
02cf4e9c  e10300aa  mov x1, x0
02cf4ea0  e00313aa  mov x0, x19
02cf4ea4  e2031faa  mov x2, xzr
02cf4ea8  6764ed97  bl #0x284e044
02cf4eac  c8024039  ldrb w8, [x22]
02cf4eb0  68000034  cbz w8, #0x2cf4ebc
02cf4eb4  600240f9  ldr x0, [x19]
02cf4eb8  4a53db97  bl #0x23c9be0
02cf4ebc  680240f9  ldr x8, [x19]
02cf4ec0  e00313aa  mov x0, x19
02cf4ec4  094141f9  ldr x9, [x8, #0x280]
02cf4ec8  014541f9  ldr x1, [x8, #0x288]
02cf4ecc  20013fd6  blr x9

; AdvancedMovement.CheckStartTick metadata=86751 entry=0x2cf4f0c
; ---
02cf4f80  68a24139  ldrb w8, [x19, #0x68]
02cf4f84  c8000034  cbz w8, #0x2cf4f9c
02cf4f88  e0031f2a  mov w0, wzr
02cf4f8c  f37b42a9  ldp x19, x30, [sp, #0x20]
02cf4f90  f55341a9  ldp x21, x20, [sp, #0x10]
02cf4f94  e923c36c  ldp d9, d8, [sp], #0x30
02cf4f98  c0035fd6  ret
02cf4f9c  e00313aa  mov x0, x19
02cf4fa0  e1031faa  mov x1, xzr
02cf4fa4  8443ed97  bl #0x2845db4
02cf4fa8  200300b4  cbz x0, #0x2cf500c
02cf4fac  e1031faa  mov x1, xzr
02cf4fb0  6a6fed97  bl #0x2850d58
02cf4fb4  60000036  tbz w0, #0, #0x2cf4fc0
02cf4fb8  68de4339  ldrb w8, [x19, #0xf7]
02cf4fbc  68feff35  cbnz w8, #0x2cf4f88
02cf4fc0  48ca0490  adrp x8, #0xc63c000
02cf4fc4  088140f9  ldr x8, [x8, #0x100]
02cf4fc8  69fe40bd  ldr s9, [x19, #0xfc]
02cf4fcc  000140f9  ldr x0, [x8]
02cf4fd0  08e040b9  ldr w8, [x0, #0xe0]
02cf4fd4  48000035  cbnz w8, #0x2cf4fdc
02cf4fd8  a224da97  bl #0x237e260
02cf4fdc  e103271e  fmov s1, wzr
02cf4fe0  201da94e  mov v0.16b, v9.16b
02cf4fe4  e0031faa  mov x0, xzr
02cf4fe8  b862a095  bl #0x950dac8
02cf4fec  c0000036  tbz w0, #0, #0x2cf5004
02cf4ff0  60fe40bd  ldr s0, [x19, #0xfc]
02cf4ff4  e0031f2a  mov w0, wzr
02cf4ff8  0038281e  fsub s0, s0, s8
02cf4ffc  60fe00bd  str s0, [x19, #0xfc]
02cf5000  e3ffff17  b #0x2cf4f8c
02cf5004  20008052  mov w0, #1
02cf5008  e1ffff17  b #0x2cf4f8c

; AdvancedMovement.get_speed metadata=86731 entry=0x2cf3b2c
; ---
02cf3b84  605e41bd  ldr s0, [x19, #0x15c]
02cf3b88  f37b41a9  ldp x19, x30, [sp, #0x10]
02cf3b8c  f553c2a8  ldp x21, x20, [sp], #0x20
02cf3b90  c0035fd6  ret

; AdvancedMovement.GetSpeed metadata=86749 entry=0x2cf51f4
; ---
02cf5264  f37b42a9  ldp x19, x30, [sp, #0x20]
02cf5268  f55341a9  ldp x21, x20, [sp, #0x10]
02cf526c  001da84e  mov v0.16b, v8.16b
02cf5270  e923c36c  ldp d9, d8, [sp], #0x30
02cf5274  c0035fd6  ret

; BasicMovement.GetTraceTargetMapPosition metadata=71228 entry=0x284ead0
; ---
0284eb30  68e64039  ldrb w8, [x19, #0x39]
0284eb34  48010034  cbz w8, #0x284eb5c
0284eb38  e8f204d0  adrp x8, #0xc6ac000
0284eb3c  08a943f9  ldr x8, [x8, #0x750]
0284eb40  000140f9  ldr x0, [x8]
0284eb44  32185b95  bl #0x7f14c0c
0284eb48  800200b4  cbz x0, #0x284eb98
0284eb4c  613e40b9  ldr w1, [x19, #0x3c]
0284eb50  e2031faa  mov x2, xzr
0284eb54  2c49f597  bl #0x25a1004
0284eb58  0d000014  b #0x284eb8c
0284eb5c  603a40f9  ldr x0, [x19, #0x70]
0284eb60  c00100b4  cbz x0, #0x284eb98
0284eb64  e1031faa  mov x1, xzr
0284eb68  ffc8ff97  bl #0x2840f64
0284eb6c  c0000036  tbz w0, #0, #0x284eb84
0284eb70  603a40f9  ldr x0, [x19, #0x70]
0284eb74  200100b4  cbz x0, #0x284eb98
0284eb78  e1031faa  mov x1, xzr
0284eb7c  44c9ff97  bl #0x284108c
0284eb80  03000014  b #0x284eb8c
0284eb84  60864b2d  ldp s0, s1, [x19, #0x5c]
0284eb88  626640bd  ldr s2, [x19, #0x64]
0284eb8c  f37b41a9  ldp x19, x30, [sp, #0x10]
0284eb90  f553c2a8  ldp x21, x20, [sp], #0x20
0284eb94  c0035fd6  ret

; MountPoint.get_mapPositionV3 metadata=71045 entry=0x284108c
; ---
028410c0  600a40f9  ldr x0, [x19, #0x10]
028410c4  a00200b4  cbz x0, #0x2841118
028410c8  f3ee04b0  adrp x19, #0xc61e000
028410cc  739a40f9  ldr x19, [x19, #0x130]
028410d0  e1031faa  mov x1, xzr
028410d4  55b2bd95  bl #0x97ada28
028410d8  600240f9  ldr x0, [x19]
028410dc  081ca04e  mov v8.16b, v0.16b
028410e0  291ca14e  mov v9.16b, v1.16b
028410e4  4a1ca24e  mov v10.16b, v2.16b
028410e8  08e040b9  ldr w8, [x0, #0xe0]
028410ec  48000035  cbnz w8, #0x28410f4
028410f0  5cf4ec97  bl #0x237e260
028410f4  001da84e  mov v0.16b, v8.16b
028410f8  211da94e  mov v1.16b, v9.16b
028410fc  f37b42a9  ldp x19, x30, [sp, #0x20]
02841100  f40f40f9  ldr x20, [sp, #0x18]
02841104  e9a3406d  ldp d9, d8, [sp, #8]
02841108  421daa4e  mov v2.16b, v10.16b
0284110c  e0031faa  mov x0, xzr
02841110  ea0743fc  ldr d10, [sp], #0x30
02841114  fafc0814  b #0x2a804fc

; BasicMovement.set_direction metadata=71207 entry=0x284c098
; ---
0284c118  6a26142d  stp s10, s9, [x19, #0xa0]
0284c11c  68aa00bd  str s8, [x19, #0xa8]
0284c120  f37b43a9  ldp x19, x30, [sp, #0x30]
0284c124  f55342a9  ldp x21, x20, [sp, #0x20]
0284c128  e923416d  ldp d9, d8, [sp, #0x10]
0284c12c  ea0744fc  ldr d10, [sp], #0x40
0284c130  c0035fd6  ret

; BasicMovement.get_useWorldPosition metadata=71210 entry=0x284c1d4
; ---
0284c22c  60e64039  ldrb w0, [x19, #0x39]
0284c230  f37b41a9  ldp x19, x30, [sp, #0x10]
0284c234  f553c2a8  ldp x21, x20, [sp], #0x20
0284c238  c0035fd6  ret

; BasicMovement.get_position metadata=71208 entry=0x284c134
; ---
0284c18c  e00313aa  mov x0, x19
0284c190  11000094  bl #0x284c1d4
0284c194  f403002a  mov w20, w0
0284c198  e00313aa  mov x0, x19
0284c19c  06e7ff97  bl #0x2845db4
0284c1a0  800100b4  cbz x0, #0x284c1d0
0284c1a4  e1031faa  mov x1, xzr
0284c1a8  f4000036  tbz w20, #0, #0x284c1c4
0284c1ac  454bbd95  bl #0x979eec0
0284c1b0  000100b4  cbz x0, #0x284c1d0
0284c1b4  f37b41a9  ldp x19, x30, [sp, #0x10]
0284c1b8  e1031faa  mov x1, xzr
0284c1bc  f553c2a8  ldp x21, x20, [sp], #0x20
0284c1c0  1a86bd15  b #0x97ada28
0284c1c4  f37b41a9  ldp x19, x30, [sp, #0x10]
0284c1c8  f553c2a8  ldp x21, x20, [sp], #0x20
0284c1cc  823f0814  b #0x2a5bfd4

; BasicMovement.set_position metadata=71209 entry=0x284c23c
; ---
0284c2bc  e00313aa  mov x0, x19
0284c2c0  c5ffff97  bl #0x284c1d4
0284c2c4  f403002a  mov w20, w0
0284c2c8  e00313aa  mov x0, x19
0284c2cc  bae6ff97  bl #0x2845db4
0284c2d0  e00200b4  cbz x0, #0x284c32c
0284c2d4  b4010036  tbz w20, #0, #0x284c308
0284c2d8  e1031faa  mov x1, xzr
0284c2dc  f94abd95  bl #0x979eec0
0284c2e0  600200b4  cbz x0, #0x284c32c
0284c2e4  211da94e  mov v1.16b, v9.16b
0284c2e8  021da84e  mov v2.16b, v8.16b
0284c2ec  f37b43a9  ldp x19, x30, [sp, #0x30]
0284c2f0  f55342a9  ldp x21, x20, [sp, #0x20]
0284c2f4  e923416d  ldp d9, d8, [sp, #0x10]
0284c2f8  401daa4e  mov v0.16b, v10.16b
0284c2fc  e1031faa  mov x1, xzr
0284c300  ea0744fc  ldr d10, [sp], #0x40
0284c304  f185bd15  b #0x97adac8
0284c308  211da94e  mov v1.16b, v9.16b
0284c30c  021da84e  mov v2.16b, v8.16b
0284c310  f37b43a9  ldp x19, x30, [sp, #0x30]
0284c314  f55342a9  ldp x21, x20, [sp, #0x20]
0284c318  e923416d  ldp d9, d8, [sp, #0x10]
0284c31c  401daa4e  mov v0.16b, v10.16b
0284c320  e1031faa  mov x1, xzr
0284c324  ea0744fc  ldr d10, [sp], #0x40
0284c328  b93f0814  b #0x2a5c20c

; VisualObject.get_mapPositionV3 metadata=77872 entry=0x2a5bfd4
; ---
02a5bfd4  fe0f1ff8  str x30, [sp, #-0x10]!
02a5bfd8  e1031faa  mov x1, xzr
02a5bfdc  b90bb595  bl #0x979eec0
02a5bfe0  800000b4  cbz x0, #0x2a5bff0
02a5bfe4  e1031faa  mov x1, xzr
02a5bfe8  fe0741f8  ldr x30, [sp], #0x10
02a5bfec  da42b515  b #0x97acb54

; VisualObject.SetPositionV3 metadata=77886 entry=0x2a5c20c
; ---
02a5c240  680240f9  ldr x8, [x19]
02a5c244  e00313aa  mov x0, x19
02a5c248  211da94e  mov v1.16b, v9.16b
02a5c24c  021da84e  mov v2.16b, v8.16b
02a5c250  020941f9  ldr x2, [x8, #0x210]
02a5c254  010d41f9  ldr x1, [x8, #0x218]
02a5c258  f37b42a9  ldp x19, x30, [sp, #0x20]
02a5c25c  e923416d  ldp d9, d8, [sp, #0x10]
02a5c260  401daa4e  mov v0.16b, v10.16b
02a5c264  ea0743fc  ldr d10, [sp], #0x30
02a5c268  40001fd6  br x2

; BObject._AssignLocalPosInternal metadata=65049 entry=0x25d8f74
; ---
025d8fd8  e00313aa  mov x0, x19
025d8fdc  201da94e  mov v0.16b, v9.16b
025d8fe0  011da84e  mov v1.16b, v8.16b
025d8fe4  421daa4e  mov v2.16b, v10.16b
025d8fe8  e1031faa  mov x1, xzr
025d8fec  f50c1294  bl #0x2a5c3c0

; VisualObject._AssignLocalPosInternal metadata=77890 entry=0x2a5c3c0
; ---
02a5c3c0  ff8300d1  sub sp, sp, #0x20
02a5c3c4  f37b01a9  stp x19, x30, [sp, #0x10]
02a5c3c8  f30300aa  mov x19, x0
02a5c3cc  e0030091  mov x0, sp
02a5c3d0  e1031faa  mov x1, xzr
02a5c3d4  e007002d  stp s0, s1, [sp]
02a5c3d8  e20b00bd  str s2, [sp, #8]
02a5c3dc  de860094  bl #0x2a7df54
02a5c3e0  e00313aa  mov x0, x19
02a5c3e4  e1031faa  mov x1, xzr
02a5c3e8  b60ab595  bl #0x979eec0
02a5c3ec  000100b4  cbz x0, #0x2a5c40c
02a5c3f0  e18b402d  ldp s1, s2, [sp, #4]
02a5c3f4  e00340bd  ldr s0, [sp]
02a5c3f8  e1031faa  mov x1, xzr
02a5c3fc  f941b595  bl #0x97acbe0

; DeterministicUtil.ProcessVectorByDeterministic metadata=78286 entry=0x2a7df54
; ---
02a7df98  e0031faa  mov x0, xzr
02a7df9c  e04bec97  bl #0x2590f1c
02a7dfa0  c0000036  tbz w0, #0, #0x2a7dfb8
02a7dfa4  6006402d  ldp s0, s1, [x19]
02a7dfa8  620a40bd  ldr s2, [x19, #8]
02a7dfac  d4ffff97  bl #0x2a7defc
02a7dfb0  6006002d  stp s0, s1, [x19]
02a7dfb4  620a00bd  str s2, [x19, #8]
02a7dfb8  f37b41a9  ldp x19, x30, [sp, #0x10]
02a7dfbc  f553c2a8  ldp x21, x20, [sp], #0x20
02a7dfc0  c0035fd6  ret

; DeterministicUtil.TruncateLocalPos metadata=78285 entry=0x2a7defc
; ---
02a7defc  ea0f1efc  str d10, [sp, #-0x20]!
02a7df00  e9a3006d  stp d9, d8, [sp, #8]
02a7df04  fe0f00f9  str x30, [sp, #0x18]
02a7df08  80008052  mov w0, #4
02a7df0c  481ca24e  mov v8.16b, v2.16b
02a7df10  291ca14e  mov v9.16b, v1.16b
02a7df14  d0ffff97  bl #0x2a7de54
02a7df18  0a1ca04e  mov v10.16b, v0.16b
02a7df1c  80008052  mov w0, #4
02a7df20  201da94e  mov v0.16b, v9.16b
02a7df24  ccffff97  bl #0x2a7de54
02a7df28  091ca04e  mov v9.16b, v0.16b
02a7df2c  80008052  mov w0, #4
02a7df30  001da84e  mov v0.16b, v8.16b
02a7df34  c8ffff97  bl #0x2a7de54
02a7df38  211da94e  mov v1.16b, v9.16b
02a7df3c  fe0f40f9  ldr x30, [sp, #0x18]
02a7df40  e9a3406d  ldp d9, d8, [sp, #8]
02a7df44  021ca04e  mov v2.16b, v0.16b
02a7df48  401daa4e  mov v0.16b, v10.16b
02a7df4c  ea0742fc  ldr d10, [sp], #0x20
02a7df50  c0035fd6  ret

; DeterministicUtil._TruncateInternal metadata=78288 entry=0x2a7de54
; ---
02a7dec0  800240f9  ldr x0, [x20]
02a7dec4  08c1221e  fcvt d8, s8
02a7dec8  08e040b9  ldr w8, [x0, #0xe0]
02a7decc  48000035  cbnz w8, #0x2a7ded4
02a7ded0  e400e497  bl #0x237e260
02a7ded4  001da84e  mov v0.16b, v8.16b
02a7ded8  e003132a  mov w0, w19
02a7dedc  e1031f2a  mov w1, wzr
02a7dee0  e2031faa  mov x2, xzr
02a7dee4  fd548b95  bl #0x8d532d8
02a7dee8  f37b42a9  ldp x19, x30, [sp, #0x20]
02a7deec  f55341a9  ldp x21, x20, [sp, #0x10]
02a7def0  0040621e  fcvt s0, d0
02a7def4  e80743fc  ldr d8, [sp], #0x30
02a7def8  c0035fd6  ret

; Math.Round metadata=240696 entry=0x8d532d8
; ---
08d53344  085c40f9  ldr x8, [x0, #0xb8]
08d53348  01c1601e  fabs d1, d8
08d5334c  000140fd  ldr d0, [x8]
08d53350  2020601e  fcmp d1, d0
08d53354  65080054  b.pl #0x8d53460
08d53358  09e040b9  ldr w9, [x0, #0xe0]
08d5335c  89000035  cbnz w9, #0x8d5336c
08d53360  c0ab5896  bl #0x237e260
08d53364  a00240f9  ldr x0, [x21]
08d53368  085c40f9  ldr x8, [x0, #0xb8]
08d5336c  080540f9  ldr x8, [x8, #8]
08d53370  681000b4  cbz x8, #0x8d5357c
08d53374  091940b9  ldr w9, [x8, #0x18]
08d53378  3f01146b  cmp w9, w20
08d5337c  29100054  b.ls #0x8d53580
08d53380  08cd348b  add x8, x8, w20, sxtw #3
08d53384  091140fd  ldr d9, [x8, #0x20]
08d53388  2809681e  fmul d8, d9, d8
08d5338c  e80700fd  str d8, [sp, #8]
08d53390  08e040b9  ldr w8, [x0, #0xe0]
08d53394  48000035  cbnz w8, #0x8d5339c
08d53398  b2ab5896  bl #0x237e260
08d5339c  7f060071  cmp w19, #1
08d533a0  61020054  b.ne #0x8d533ec
; ---
08d533ec  e0630091  add x0, sp, #0x18
08d533f0  001da84e  mov v0.16b, v8.16b
08d533f4  dfe53f96  bl #0x1d4cb70
08d533f8  0821601e  fcmp d8, #0.0
08d533fc  ea000054  b.ge #0x8d53418
08d53400  01107c1e  fmov d1, #-0.50000000
08d53404  0020611e  fcmp d0, d1
08d53408  c1010054  b.ne #0x8d53440
08d5340c  e00f40fd  ldr d0, [sp, #0x18]
08d53410  01107e1e  fmov d1, #-1.00000000
08d53414  06000014  b #0x8d5342c
08d53418  01106c1e  fmov d1, #0.50000000
08d5341c  0020611e  fcmp d0, d1
08d53420  61010054  b.ne #0x8d5344c
08d53424  e00f40fd  ldr d0, [sp, #0x18]
08d53428  01106e1e  fmov d1, #1.00000000
08d5342c  0800789e  fcvtzs x8, d0
08d53430  0128611e  fadd d1, d0, d1
08d53434  1f0140f2  tst x8, #1
08d53438  0a0c611e  fcsel d10, d0, d1, eq
08d5343c  06000014  b #0x8d53454
08d53440  0029611e  fadd d0, d8, d1
08d53444  0ac0641e  frintp d10, d0
08d53448  03000014  b #0x8d53454
08d5344c  0029611e  fadd d0, d8, d1
08d53450  0a40651e  frintm d10, d0
08d53454  ea0700fd  str d10, [sp, #8]
08d53458  4819691e  fdiv d8, d10, d9
08d5345c  e80700fd  str d8, [sp, #8]
08d53460  001da84e  mov v0.16b, v8.16b

; Math..cctor metadata=240720 entry=0x8d536e8
; ---
08d536f4  560b0290  adrp x22, #0xcebb000
08d536f8  b4c70190  adrp x20, #0xc647000
08d536fc  55cc01b0  adrp x21, #0xc6dc000
08d53700  93cd01d0  adrp x19, #0xc705000
08d53704  c8b66139  ldrb w8, [x22, #0x86d]
08d53708  940646f9  ldr x20, [x20, #0xc08]
08d5370c  b50647f9  ldr x21, [x21, #0xe08]
08d53710  735e46f9  ldr x19, [x19, #0xcb8]
; ---
08d53744  880240f9  ldr x8, [x20]
08d53748  090090d2  mov x9, #0x8000
08d5374c  09fca6f2  movk x9, #0x37e0, lsl #16
08d53750  296fd8f2  movk x9, #0xc379, lsl #32
08d53754  085d40f9  ldr x8, [x8, #0xb8]
08d53758  2968e8f2  movk x9, #0x4341, lsl #48
08d5375c  01028052  mov w1, #0x10
08d53760  090100f9  str x9, [x8]
08d53764  a00240f9  ldr x0, [x21]
08d53768  99aa5896  bl #0x237e1cc
08d5376c  610240f9  ldr x1, [x19]
08d53770  e2031faa  mov x2, xzr
08d53774  f30300aa  mov x19, x0
08d53778  8536fc97  bl #0x8c6118c
08d5377c  880240f9  ldr x8, [x20]
08d53780  e10313aa  mov x1, x19
08d53784  005d40f9  ldr x0, [x8, #0xb8]
08d53788  138c00f8  str x19, [x0, #8]!

; AdvancedMovement.DoCheckReached metadata=86740 entry=0x2cf55a0
; ---
02cf5610  e00313aa  mov x0, x19
02cf5614  e1031faa  mov x1, xzr
02cf5618  7b64ed97  bl #0x284e804
02cf561c  e0050036  tbz w0, #0, #0x2cf56d8

; BasicMovement.CheckReached metadata=71226 entry=0x284e804
; ---
0284e85c  68a24139  ldrb w8, [x19, #0x68]
0284e860  68000034  cbz w8, #0x284e86c
0284e864  20008052  mov w0, #1
0284e868  12000014  b #0x284e8b0
0284e86c  e00313aa  mov x0, x19
0284e870  13000094  bl #0x284e8bc
0284e874  c0010036  tbz w0, #0, #0x284e8ac
0284e878  48f104b0  adrp x8, #0xc677000
0284e87c  086943f9  ldr x8, [x8, #0x6d0]
0284e880  08014039  ldrb w8, [x8]
0284e884  68000034  cbz w8, #0x284e890
0284e888  600240f9  ldr x0, [x19]
0284e88c  d5eced97  bl #0x23c9be0
0284e890  680240f9  ldr x8, [x19]
0284e894  e00313aa  mov x0, x19
0284e898  f37b41a9  ldp x19, x30, [sp, #0x10]
0284e89c  025941f9  ldr x2, [x8, #0x2b0]
0284e8a0  015d41f9  ldr x1, [x8, #0x2b8]
0284e8a4  f553c2a8  ldp x21, x20, [sp], #0x20
0284e8a8  40001fd6  br x2

; AdvancedMovement.DoCheckReachedInternal metadata=86747 entry=0x2cf62c4
; ---
02cf6340  68e24339  ldrb w8, [x19, #0xf8]
02cf6344  c8070034  cbz w8, #0x2cf643c
02cf6348  68ae40b9  ldr w8, [x19, #0xac]
02cf634c  35ca04d0  adrp x21, #0xc63c000
02cf6350  b58240f9  ldr x21, [x21, #0x100]
02cf6354  346703b0  adrp x20, #0x99db000
02cf6358  1f250071  cmp w8, #9
02cf635c  a1020054  b.ne #0x2cf63b0
; ---
02cf63b0  68a64b2d  ldp s8, s9, [x19, #0x5c]
02cf63b4  6a6640bd  ldr s10, [x19, #0x64]
02cf63b8  e00313aa  mov x0, x19
02cf63bc  e1031faa  mov x1, xzr
02cf63c0  5d57ed97  bl #0x284c134
02cf63c4  a00240f9  ldr x0, [x21]
02cf63c8  0b1ca04e  mov v11.16b, v0.16b
02cf63cc  2c1ca14e  mov v12.16b, v1.16b
02cf63d0  4d1ca24e  mov v13.16b, v2.16b
02cf63d4  08e040b9  ldr w8, [x0, #0xe0]
02cf63d8  48000035  cbnz w8, #0x2cf63e0
02cf63dc  a11fda97  bl #0x237e260
02cf63e0  869e44bd  ldr s6, [x20, #0x49c]
02cf63e4  001da84e  mov v0.16b, v8.16b
02cf63e8  211da94e  mov v1.16b, v9.16b
02cf63ec  421daa4e  mov v2.16b, v10.16b
02cf63f0  631dab4e  mov v3.16b, v11.16b
02cf63f4  841dac4e  mov v4.16b, v12.16b
02cf63f8  a51dad4e  mov v5.16b, v13.16b
02cf63fc  e0031faa  mov x0, xzr
02cf6400  8863a095  bl #0x950f220
02cf6404  c0010036  tbz w0, #0, #0x2cf643c
02cf6408  08cc04b0  adrp x8, #0xc677000
02cf640c  086943f9  ldr x8, [x8, #0x6d0]
02cf6410  08014039  ldrb w8, [x8]
02cf6414  68000034  cbz w8, #0x2cf6420
02cf6418  600240f9  ldr x0, [x19]
02cf641c  f14ddb97  bl #0x23c9be0
02cf6420  680240f9  ldr x8, [x19]
02cf6424  e00313aa  mov x0, x19
02cf6428  095141f9  ldr x9, [x8, #0x2a0]
02cf642c  015541f9  ldr x1, [x8, #0x2a8]
02cf6430  20013fd6  blr x9
02cf6434  20008052  mov w0, #1
02cf6438  02000014  b #0x2cf6440
02cf643c  e0031f2a  mov w0, wzr

; MathUtil.CheckDistance metadata=220445 entry=0x950f220
; ---
0950f220  0038231e  fsub s0, s0, s3
0950f224  2138241e  fsub s1, s1, s4
0950f228  4238251e  fsub s2, s2, s5
0950f22c  0008201e  fmul s0, s0, s0
0950f230  2108211e  fmul s1, s1, s1
0950f234  4208221e  fmul s2, s2, s2
0950f238  0028211e  fadd s0, s0, s1
0950f23c  4028201e  fadd s0, s2, s0
0950f240  c108261e  fmul s1, s6, s6
0950f244  0020211e  fcmp s0, s1
0950f248  e0879f1a  cset w0, ls
0950f24c  c0035fd6  ret

; BasicMovement.DealReached metadata=71225 entry=0x284e474
; ---
0284e4e0  68a24139  ldrb w8, [x19, #0x68]
0284e4e4  a8000034  cbz w8, #0x284e4f8
0284e4e8  f37b42a9  ldp x19, x30, [sp, #0x20]
0284e4ec  f55341a9  ldp x21, x20, [sp, #0x10]
0284e4f0  e923c36c  ldp d9, d8, [sp], #0x30
0284e4f4  c0035fd6  ret
0284e4f8  28008052  mov w8, #1
0284e4fc  e00313aa  mov x0, x19
0284e500  68a20139  strb w8, [x19, #0x68]
0284e504  53000094  bl #0x284e650

; FP.AsFloat metadata=220528 entry=0x950fe14
; ---
0950fe5c  6002229e  scvtf s0, x19
0950fe60  f37b41a9  ldp x19, x30, [sp, #0x10]
0950fe64  08f0a552  mov w8, #0x2f800000
0950fe68  0101271e  fmov s1, w8
0950fe6c  0008211e  fmul s0, s0, s1
0950fe70  f553c2a8  ldp x21, x20, [sp], #0x20
0950fe74  c0035fd6  ret

; Projectile.OnTick metadata=71349 entry=0x284b3b0
; ---
0284b5cc  157979f8  ldr x21, [x8, x25, lsl #3]
0284b5d0  150500b4  cbz x21, #0x284b670
0284b5d4  08034039  ldrb w8, [x24]
0284b5d8  68000034  cbz w8, #0x284b5e4
0284b5dc  a00240f9  ldr x0, [x21]
0284b5e0  80f9ed97  bl #0x23c9be0
0284b5e4  a80240f9  ldr x8, [x21]
0284b5e8  e00315aa  mov x0, x21
0284b5ec  091141f9  ldr x9, [x8, #0x220]
0284b5f0  011541f9  ldr x1, [x8, #0x228]
0284b5f4  20013fd6  blr x9
0284b5f8  e80240f9  ldr x8, [x23]
; ---
0284b610  e00315aa  mov x0, x21
0284b614  e10313aa  mov x1, x19
0284b618  e2031faa  mov x2, xzr
0284b61c  1113b395  bl #0x9510260
; ---
0284b650  c80240f9  ldr x8, [x22]
0284b654  e00316aa  mov x0, x22
0284b658  e10315aa  mov x1, x21
0284b65c  090959a9  ldp x9, x2, [x8, #0x190]
0284b660  20013fd6  blr x9

; BasicMovement.GetTimeScale metadata=71219 entry=0x284dfdc
; ---
0284e034  e00313aa  mov x0, x19
0284e038  f37b41a9  ldp x19, x30, [sp, #0x10]
0284e03c  f553c2a8  ldp x21, x20, [sp], #0x20
0284e040  90f7ff17  b #0x284be80

; AdvancedMovement.get_addInertia metadata=86718 entry=0x2cf34c8
; ---
02cf3520  605e4339  ldrb w0, [x19, #0xd7]
02cf3524  f37b41a9  ldp x19, x30, [sp, #0x10]
02cf3528  f553c2a8  ldp x21, x20, [sp], #0x20
02cf352c  c0035fd6  ret

; AdvancedMovement.get_useDynamicSpeed metadata=86720 entry=0x2cf35ac
; ---
02cf3604  60724339  ldrb w0, [x19, #0xdc]
02cf3608  f37b41a9  ldp x19, x30, [sp, #0x10]
02cf360c  f553c2a8  ldp x21, x20, [sp], #0x20
02cf3610  c0035fd6  ret
