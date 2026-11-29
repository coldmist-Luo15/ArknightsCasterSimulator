; candidate: Torappu.Battle.Projectile._DealHitTraceTarget
; image=Assembly-CSharp.dll metadata_id=71380 token=0x60116d5
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002858ffc  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002859000  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002859004  b43105b0  adrp     x20, #0xce8e000
0000000002859008  75f204d0  adrp     x21, #0xc6a7000
000000000285900c  88025a39  ldrb     w8, [x20, #0x680]
0000000002859010  b51a40f9  ldr      x21, [x21, #0x30]
0000000002859014  f30300aa  mov      x19, x0
0000000002859018  28010037  tbnz     w8, #0, #0x285903c
000000000285901c  a0f20490  adrp     x0, #0xc6ad000
0000000002859020  006442f9  ldr      x0, [x0, #0x4c8]
0000000002859024  4f94ec97  bl       #0x237e160
0000000002859028  60f204d0  adrp     x0, #0xc6a7000
000000000285902c  001840f9  ldr      x0, [x0, #0x30]
0000000002859030  4c94ec97  bl       #0x237e160
0000000002859034  28008052  mov      w8, #1
0000000002859038  88021a39  strb     w8, [x20, #0x680]
000000000285903c  a80240f9  ldr      x8, [x21]
0000000002859040  085d40f9  ldr      x8, [x8, #0xb8]
0000000002859044  004941f9  ldr      x0, [x8, #0x290]
0000000002859048  c00000b4  cbz      x0, #0x2859060
000000000285904c  e10313aa  mov      x1, x19
0000000002859050  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002859054  e2031faa  mov      x2, xzr
0000000002859058  f553c2a8  ldp      x21, x20, [sp], #0x20
000000000285905c  84fd9714  b        #0x4e5866c ; XLua.DelegateBridge.__Gen_Delegate_Imp27
0000000002859060  689e4239  ldrb     w8, [x19, #0xa7]
0000000002859064  28020035  cbnz     w8, #0x28590a8
0000000002859068  a8f20490  adrp     x8, #0xc6ad000
000000000285906c  086542f9  ldr      x8, [x8, #0x4c8]
0000000002859070  608651a9  ldp      x0, x1, [x19, #0x118]
0000000002859074  020140f9  ldr      x2, [x8]
0000000002859078  13a2ec94  bl       #0x63818c4
000000000285907c  60010036  tbz      w0, #0, #0x28590a8
0000000002859080  28008052  mov      w8, #1
0000000002859084  e00313aa  mov      x0, x19
0000000002859088  689e0239  strb     w8, [x19, #0xa7]
000000000285908c  4bcaff97  bl       #0x284b9b8 ; Torappu.Battle.Projectile.get_traceTarget
0000000002859090  e10300aa  mov      x1, x0
0000000002859094  e00313aa  mov      x0, x19
0000000002859098  f37b41a9  ldp      x19, x30, [sp, #0x10]
000000000285909c  22008052  mov      w2, #1
00000000028590a0  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000028590a4  c8bfff17  b        #0x2848fc4 ; Torappu.Battle.Projectile.DealHitTarget
00000000028590a8  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000028590ac  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000028590b0  c0035fd6  ret      
